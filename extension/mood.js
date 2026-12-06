// Customer mood: smoothing, label and the frustration (escalation) alert.
// Pure functions so they can be unit-tested in node (extension/test/mood.test.mjs).

// Alert turns on at or below ALERT_ON and only turns off again above ALERT_OFF.
// The gap (hysteresis) stops the banner flickering when the mood hovers around one value.
export const ALERT_ON = -0.5;
export const ALERT_OFF = -0.2;

// Blend each new sentence's sentiment (-1..1) into the running mood so one sentence doesn't swing the needle.
export function smoothMood(prev, sentiment) {
  const s = Math.max(-1, Math.min(1, Number(sentiment) || 0));
  return prev * 0.4 + s * 0.6;
}

export function moodLabel(mood) {
  return mood <= -0.6 ? "Frustrated" : mood <= -0.2 ? "Unhappy" : mood < 0.3 ? "Neutral" : "Happy";
}

// Returns the new alert state given the current one.
export function nextAlert(alertOn, mood) {
  return alertOn ? mood <= ALERT_OFF : mood <= ALERT_ON;
}

// What the banner should tell the engineer. With a fix on screen, give the customer an ETA;
// without one, buy time or hand over to L2.
export function alertMessage(hasFix) {
  return hasFix
    ? "Frustration rising. Share the fix and an ETA now, or offer escalation to L2."
    : "Frustration rising. Acknowledge the impact and give a time frame, or offer escalation to L2.";
}
