// Run: node --test extension/test/
import { test } from "node:test";
import assert from "node:assert/strict";
import { Downsampler } from "../downsampler.js";

function sine(freq, rate, seconds, amp = 0.5) {
  const n = Math.round(rate * seconds);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = amp * Math.sin((2 * Math.PI * freq * i) / rate);
  return out;
}

test("48 kHz: one second becomes ten 100 ms chunks of 1600 samples", () => {
  const ds = new Downsampler(48000, 100);
  const chunks = ds.push(sine(440, 48000, 1));
  assert.equal(chunks.length, 10);
  for (const c of chunks) assert.equal(c.length, 1600);
});

test("works when fed in small 128-sample blocks like an AudioWorklet", () => {
  const ds = new Downsampler(48000, 100);
  const input = sine(440, 48000, 1);
  let chunks = [];
  for (let i = 0; i < input.length; i += 128) chunks = chunks.concat(ds.push(input.subarray(i, i + 128)));
  assert.equal(chunks.length, 10);
});

test("44.1 kHz (fractional ratio) keeps the right duration", () => {
  const ds = new Downsampler(44100, 100);
  let n = 0;
  const input = sine(300, 44100, 2);
  for (let i = 0; i < input.length; i += 128) for (const c of ds.push(input.subarray(i, i + 128))) n += c.length;
  assert.ok(Math.abs(n - 32000) <= 1600, `got ${n} samples for 2 s`); // within one chunk
});

test("a 440 Hz tone survives: same frequency at 16 kHz (count zero crossings)", () => {
  const ds = new Downsampler(48000, 100);
  const out = ds.push(sine(440, 48000, 1)).reduce((acc, c) => acc.concat(Array.from(c)), []);
  let crossings = 0;
  for (let i = 1; i < out.length; i++) if ((out[i - 1] < 0) !== (out[i] < 0)) crossings++;
  assert.ok(Math.abs(crossings - 880) <= 4, `crossings=${crossings}`); // 2 per cycle
});

test("PCM16 scaling and clipping", () => {
  const ds = new Downsampler(48000, 100);
  const loud = new Float32Array(4800).fill(2.0);  // over full scale -> clipped
  const [chunk] = ds.push(loud);
  assert.equal(chunk[0], 32767);
  const ds2 = new Downsampler(48000, 100);
  const [neg] = ds2.push(new Float32Array(4800).fill(-1.0));
  assert.equal(neg[0], -32768);
});

test("rejects upsampling", () => {
  assert.throws(() => new Downsampler(8000));
});
