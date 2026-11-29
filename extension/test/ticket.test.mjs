import { test } from "node:test";
import assert from "node:assert/strict";
import { fromFormValues, httpBase, toFormValues } from "../ticket.js";

const ticket = {
  title: "Checkout failing", customer: "Metro Gadgets", severity: "Sev 1",
  accountIds: ["ACR-10156"], errorCodes: ["ERR_PAY_502", "RATE_429"], runbooks: [],
  stepsTried: [], commitments: ["Call back in 30 min", "RCA in 3 days"], nextActions: ["Upload bundle"],
  summary: "s", resolution: "", customerSummary: "msg",
};

test("round trip keeps the ticket", () => {
  assert.deepEqual(fromFormValues(toFormValues(ticket)), ticket);
});

test("engineer edits: commas, bullets, blank lines", () => {
  const t = fromFormValues({ ...toFormValues(ticket), errorCodes: " ERR_PAY_502 ,, ", commitments: "- Call back\n\n• RCA\n" });
  assert.deepEqual(t.errorCodes, ["ERR_PAY_502"]);
  assert.deepEqual(t.commitments, ["Call back", "RCA"]);
});

test("http base from the gateway websocket url", () => {
  assert.equal(httpBase("ws://localhost:8080/ws/call"), "http://localhost:8080");
  assert.equal(httpBase("wss://gw-abc.a.run.app/ws/call"), "https://gw-abc.a.run.app");
});
