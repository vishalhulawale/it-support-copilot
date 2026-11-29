// Offscreen document: owns the AudioContext, the two capture paths and the WebSocket.
//
//   Meet tab (tabCapture) --+--> speakers (so the engineer still hears the customer)
//                           +--> pcm-worklet --> [tag 0 + PCM16] --+
//   Microphone -------------> pcm-worklet --> [tag 1 + PCM16] -----+--> WebSocket --> gateway
//   Replay MP3 (dev) --------+--> speakers + pcm-worklet as tag 0 --+
//
// Gateway events are forwarded to the side panel with chrome.runtime.sendMessage.

const SPEAKER = { customer: 0, engineer: 1 };

let ctx = null;          // AudioContext (one for everything)
let tabStream = null;    // MediaStream from tabCapture (armed by the toolbar click)
let tabMonitor = null;   // source -> speakers, so the tab isn't silent while captured
let micStream = null;
let ws = null;
let nodes = [];          // audio nodes to disconnect on stop
let replaySource = null;

function toPanel(msg) {
  chrome.runtime.sendMessage({ target: "panel", ...msg }).catch(() => {}); // panel may be closed
}
const status = (text, level = "info") => toPanel({ type: "status", text, level });

async function audioContext() {
  if (!ctx) {
    ctx = new AudioContext(); // browser default rate (usually 48 kHz); the worklet downsamples
    await ctx.audioWorklet.addModule("pcm-worklet.js");
  }
  if (ctx.state === "suspended") await ctx.resume();
  return ctx;
}

// Connect any source node to a worklet that streams PCM chunks for one speaker.
async function pipeToGateway(sourceNode, speaker) {
  const c = await audioContext();
  const worklet = new AudioWorkletNode(c, "pcm-processor");
  worklet.port.onmessage = (e) => {
    if (ws?.readyState !== WebSocket.OPEN) return;
    const pcm = new Uint8Array(e.data);
    const frame = new Uint8Array(pcm.length + 1);
    frame[0] = SPEAKER[speaker];
    frame.set(pcm, 1);
    ws.send(frame);
  };
  // A worklet only runs if it's pulled by the destination, so connect it through a muted gain.
  const mute = c.createGain();
  mute.gain.value = 0;
  sourceNode.connect(worklet).connect(mute).connect(c.destination);
  nodes.push(worklet, mute);
}

async function arm(streamId, tabTitle) {
  disarm();
  tabStream = await navigator.mediaDevices.getUserMedia({
    audio: { mandatory: { chromeMediaSource: "tab", chromeMediaSourceId: streamId } },
  });
  const c = await audioContext();
  // Capturing a tab mutes it for the user, so play it back through the speakers.
  tabMonitor = c.createMediaStreamSource(tabStream);
  tabMonitor.connect(c.destination);
  status(`Armed: "${tabTitle}". Press Start.`);
  toPanel({ type: "armed", tabTitle });
}

function disarm() {
  tabMonitor?.disconnect();
  tabStream?.getTracks().forEach((t) => t.stop());
  tabStream = tabMonitor = null;
}

function openSocket(url, replay, key) {
  return new Promise((resolve, reject) => {
    ws = new WebSocket(url);
    ws.binaryType = "arraybuffer";
    ws.onopen = () => {
      // The access key goes in the first message, not the URL, so it never lands in request logs.
      ws.send(JSON.stringify({ type: "start", replay, key }));
      resolve();
    };
    ws.onerror = () => reject(new Error(`Cannot connect to ${url}. Is the gateway running?`));
    ws.onclose = () => toPanel({ type: "closed" });
    ws.onmessage = (e) => toPanel({ type: "event", event: JSON.parse(e.data) });
  });
}

async function start({ gatewayUrl, replay, key }) {
  const c = await audioContext();
  await openSocket(gatewayUrl, replay, key);

  // Customer: the Meet tab, or the bundled recording in Replay mode.
  if (replay) {
    const bytes = await (await fetch("replay/cust_err_pay_502_take_a.mp3")).arrayBuffer();
    const buffer = await c.decodeAudioData(bytes);
    replaySource = c.createBufferSource();
    replaySource.buffer = buffer;
    replaySource.connect(c.destination);           // you hear it, like a real customer
    await pipeToGateway(replaySource, "customer");
    replaySource.onended = () => status("Replay finished. Waiting for the last transcripts…");
    replaySource.start();
  } else if (tabStream) {
    await pipeToGateway(c.createMediaStreamSource(tabStream), "customer");
  } else {
    throw new Error("The Meet tab isn't captured yet. Click the toolbar icon while on the Meet tab, or turn on Replay recording.");
  }

  // Engineer: the microphone. Echo cancellation keeps the Meet audio out of the mic stream.
  try {
    micStream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
    });
    await pipeToGateway(c.createMediaStreamSource(micStream), "engineer");
  } catch (e) {
    toPanel({ type: "micDenied", error: e.name });
    status("Microphone not available: only the customer is transcribed. Use “Grant mic”.", "warn");
  }
  status(replay ? "Live (replay)." : "Live.");
}

function stop() {
  try { replaySource?.stop(); } catch { /* already ended */ }
  replaySource = null;
  nodes.forEach((n) => n.disconnect());
  nodes = [];
  micStream?.getTracks().forEach((t) => t.stop());
  micStream = null;
  if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "stop" }));
  disarm(); // tab capture ends with the call; click the toolbar icon again for the next call
  status("Stopped.");
}

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.target !== "offscreen") return;
  const run = {
    arm: () => arm(msg.streamId, msg.tabTitle),
    start: () => start(msg),
    stop: async () => stop(),
  }[msg.type];
  run?.().catch((e) => status(e.message, "error"));
});
