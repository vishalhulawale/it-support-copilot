import { test } from "node:test";
import assert from "node:assert/strict";
import { highlight } from "../highlight.js";

const ents = { errorCodes: ["ERR_PAY_502"], accountIds: ["ACR-10156"] };

test("spoken error code and account id are highlighted", () => {
  const out = highlight("Screen par ERR pay 502 aa raha hai, account ACR 10156.", ents);
  assert.deepEqual(out, [
    "Screen par ", { kind: "code", text: "ERR pay 502" }, " aa raha hai, account ",
    { kind: "acct", text: "ACR 10156" }, ".",
  ]);
});

test("canonical form matches too", () => {
  const out = highlight("got ERR_PAY_502", ents);
  assert.deepEqual(out[1], { kind: "code", text: "ERR_PAY_502" });
});

test("no entities: text unchanged", () => {
  assert.deepEqual(highlight("hello", { errorCodes: [], accountIds: [] }), ["hello"]);
});

test("regex characters in codes are escaped", () => {
  const out = highlight("code A+B 1 here", { errorCodes: ["A+B_1"], accountIds: [] });
  assert.deepEqual(out[1], { kind: "code", text: "A+B 1" });
});
