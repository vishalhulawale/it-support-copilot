// Converts browser audio (Float32, usually 48 kHz) into 16 kHz PCM16 mono chunks.
// Pure module with no browser APIs, so it runs inside the AudioWorklet AND in Node tests.

export const TARGET_RATE = 16000;

export class Downsampler {
  /**
   * @param {number} inputRate  e.g. 48000 or 44100
   * @param {number} chunkMs    size of the chunks we emit (100 ms -> 1600 samples)
   */
  constructor(inputRate, chunkMs = 100, outputRate = TARGET_RATE) {
    if (inputRate < outputRate) throw new Error(`input rate ${inputRate} < ${outputRate}`);
    this.ratio = inputRate / outputRate;        // 3 for 48 kHz, 2.75625 for 44.1 kHz
    this.chunkSamples = Math.round((outputRate * chunkMs) / 1000);
    this.pending = new Float32Array(0);         // input samples not yet consumed
    this.pos = 0;                               // fractional read position inside `pending`
    this.out = new Int16Array(this.chunkSamples);
    this.outLen = 0;
  }

  /**
   * Feed input samples; returns an array of complete Int16Array chunks (possibly empty).
   * Each output sample is the average of the input samples it covers (a simple
   * anti-aliasing "box" filter), which is good enough for speech recognition.
   */
  push(input) {
    const buf = new Float32Array(this.pending.length + input.length);
    buf.set(this.pending, 0);
    buf.set(input, this.pending.length);

    const chunks = [];
    let pos = this.pos;
    while (pos + this.ratio <= buf.length) {
      const start = Math.floor(pos);
      const end = Math.floor(pos + this.ratio);
      let sum = 0;
      for (let i = start; i < end; i++) sum += buf[i];
      const v = Math.max(-1, Math.min(1, sum / (end - start)));
      this.out[this.outLen++] = v < 0 ? Math.round(v * 0x8000) : Math.round(v * 0x7fff);
      if (this.outLen === this.chunkSamples) {
        chunks.push(this.out);
        this.out = new Int16Array(this.chunkSamples);
        this.outLen = 0;
      }
      pos += this.ratio;
    }
    const consumed = Math.floor(pos);
    this.pending = buf.slice(consumed);
    this.pos = pos - consumed;
    return chunks;
  }
}
