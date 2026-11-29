// Side panel UI: Start/Stop, Replay toggle, live transcript.
// Audio capture lives in the offscreen document; this page only sends commands and renders events.

const $ = (id) => document.getElementById(id);
const els = {
  start: $("start"), stop: $("stop"), replay: $("replay"), status: $("status"),
  gateway: $("gateway"), transcript: $("transcript"), live: $("live"), grantMic: $("grantMic"),
};
const LABEL = { customer: "Customer", engineer: "You" };
const interimEl = {}; // speaker -> element showing that speaker's current interim text

// Remember settings between sessions (chrome.storage ~ a small key-value store per extension).
chrome.storage.local.get(["gateway", "replay"]).then((s) => {
  if (s.gateway) els.gateway.value = s.gateway;
  els.replay.checked = !!s.replay;
});
els.gateway.addEventListener("change", () => chrome.storage.local.set({ gateway: els.gateway.value }));
els.replay.addEventListener("change", () => chrome.storage.local.set({ replay: els.replay.checked }));

function setStatus(text, level = "info") {
  els.status.textContent = text;
  els.status.className = `status ${level}`;
}

function setLive(on) {
  els.start.disabled = on;
  els.stop.disabled = !on;
  els.live.hidden = !on;
}

function render(ev) {
  if (ev.type === "ready") return setStatus(`Connected (call ${ev.callId}).`);
  if (ev.type === "error") return setStatus(ev.message, "error");
  if (ev.type !== "transcript" || !ev.text) return;

  let el = interimEl[ev.speaker];
  if (!el) {
    el = document.createElement("div");
    el.innerHTML = `<div class="meta"><span class="who"></span><span class="lang"></span><span class="lag"></span></div><div class="text"></div>`;
    els.transcript.appendChild(el);
  }
  el.className = `seg ${ev.speaker} ${ev.isFinal ? "final" : "interim"}`;
  el.querySelector(".who").textContent = LABEL[ev.speaker] ?? ev.speaker;
  el.querySelector(".lang").textContent = ev.lang || "";
  el.querySelector(".lag").textContent = ev.lagMs != null ? `${ev.lagMs} ms` : "";
  el.querySelector(".text").textContent = ev.text; // textContent: never inject HTML from the network
  interimEl[ev.speaker] = ev.isFinal ? null : el;  // finals are frozen; the next result starts a new line
  el.scrollIntoView({ block: "end" });
}

els.start.addEventListener("click", async () => {
  els.transcript.replaceChildren();
  for (const k of Object.keys(interimEl)) delete interimEl[k];
  setStatus("Starting…");
  await chrome.runtime.sendMessage({ target: "sw", type: "ensureOffscreen" });
  await chrome.runtime.sendMessage({
    target: "offscreen", type: "start", gatewayUrl: els.gateway.value, replay: els.replay.checked,
  });
  setLive(true);
});

els.stop.addEventListener("click", async () => {
  await chrome.runtime.sendMessage({ target: "offscreen", type: "stop" });
  setLive(false);
});

// The offscreen document can't show a permission prompt, so ask from a normal tab once.
els.grantMic.addEventListener("click", () => chrome.tabs.create({ url: "permission.html" }));

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.target !== "panel") return;
  if (msg.type === "status") {
    setStatus(msg.text, msg.level);
    if (msg.level === "error") setLive(false);
  } else if (msg.type === "event") render(msg.event);
  else if (msg.type === "closed") setLive(false);
  else if (msg.type === "micDenied") els.grantMic.parentElement.open = true;
});
