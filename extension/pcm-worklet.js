// AudioWorklet processor: runs on the browser's audio thread, receives 128-sample Float32
// blocks at the AudioContext's rate, and posts 100 ms PCM16 16 kHz chunks to the main thread.
import { Downsampler } from "./downsampler.js";

class PcmProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    // `sampleRate` is a global inside AudioWorkletGlobalScope (the context's rate).
    this.ds = new Downsampler(sampleRate, 100);
  }

  process(inputs) {
    const channel = inputs[0]?.[0]; // first input, first channel (mono is enough for STT)
    if (channel) {
      for (const chunk of this.ds.push(channel)) {
        // Transfer the buffer (zero-copy) to the offscreen document.
        this.port.postMessage(chunk.buffer, [chunk.buffer]);
      }
    }
    return true; // keep the processor alive
  }
}

registerProcessor("pcm-processor", PcmProcessor);
