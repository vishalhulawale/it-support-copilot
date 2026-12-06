import { test } from "node:test";
import assert from "node:assert/strict";
import { ALERT_OFF, ALERT_ON, alertMessage, moodLabel, nextAlert, smoothMood } from "../mood.js";

test("smoothing blends 60 % new, 40 % old and clamps input", () => {
  assert.equal(smoothMood(0, -1), -0.6);
  assert.ok(Math.abs(smoothMood(-0.6, 0) - -0.24) < 1e-9); // a neutral sentence keeps some of the history
  assert.equal(smoothMood(0, -5), -0.6);
  assert.equal(smoothMood(0, "junk"), 0);
});

test("labels", () => {
  assert.equal(moodLabel(-0.7), "Frustrated");
  assert.equal(moodLabel(-0.3), "Unhappy");
  assert.equal(moodLabel(0), "Neutral");
  assert.equal(moodLabel(0.5), "Happy");
});

test("alert has hysteresis", () => {
  assert.equal(nextAlert(false, -0.4), false);       // unhappy, not yet alarming
  assert.equal(nextAlert(false, ALERT_ON), true);    // turns on
  assert.equal(nextAlert(true, -0.3), true);         // stays on between the thresholds
  assert.equal(nextAlert(true, ALERT_OFF + 0.01), false); // recovers
});

test("two angry sentences in a row trigger the alert", () => {
  let mood = 0, on = false;
  for (const s of [-0.7, -0.8]) { mood = smoothMood(mood, s); on = nextAlert(on, mood); }
  assert.equal(on, true);
});

test("message depends on whether a fix is on screen", () => {
  assert.match(alertMessage(true), /ETA/);
  assert.match(alertMessage(false), /escalation to L2/);
});
