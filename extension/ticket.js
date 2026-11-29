// Ticket form <-> JSON helpers (pure, unit-tested with node --test).

export const LIST_FIELDS = ["accountIds", "errorCodes", "runbooks"];        // comma-separated inputs
export const LINE_FIELDS = ["stepsTried", "commitments", "nextActions"];   // one item per line

export function toFormValues(ticket) {
  const v = { ...ticket };
  for (const f of LIST_FIELDS) v[f] = (ticket[f] || []).join(", ");
  for (const f of LINE_FIELDS) v[f] = (ticket[f] || []).join("\n");
  return v;
}

export function fromFormValues(values) {
  const t = { ...values };
  for (const f of LIST_FIELDS) t[f] = splitBy(values[f], ",");
  for (const f of LINE_FIELDS) t[f] = splitBy(values[f], "\n").map((s) => s.replace(/^[-•*]\s*/, ""));
  for (const k of ["title", "customer", "summary", "resolution", "customerSummary"]) t[k] = (values[k] || "").trim();
  return t;
}

function splitBy(text, sep) {
  return (text || "").split(sep).map((s) => s.trim()).filter(Boolean);
}

// ws://localhost:8080/ws/call -> http://localhost:8080 ; wss://x.run.app/ws/call -> https://x.run.app
export function httpBase(wsUrl) {
  const u = new URL(wsUrl);
  u.protocol = u.protocol === "wss:" ? "https:" : "http:";
  return u.origin;
}
