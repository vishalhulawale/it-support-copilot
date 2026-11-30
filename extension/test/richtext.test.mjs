import { test } from "node:test";
import assert from "node:assert/strict";
import { parseBlocks, parseInline } from "../richtext.js";

test("headings, rules, paragraphs", () => {
  assert.deepEqual(parseBlocks("The cause.\n\n---\n\n### 1. Root Cause\nMore text"), [
    { type: "p", text: "The cause." },
    { type: "hr" },
    { type: "h", text: "1. Root Cause" },
    { type: "p", text: "More text" },
  ]);
});

test("bullet and numbered lists with nesting", () => {
  const b = parseBlocks("* top\n1. **Mitigate:**\n   * In Acme dashboard\n2) next\n- dash");
  assert.deepEqual(b, [
    { type: "li", depth: 0, text: "top" },
    { type: "li", depth: 0, n: 1, text: "**Mitigate:**" },
    { type: "li", depth: 1, text: "In Acme dashboard" },
    { type: "li", depth: 0, n: 2, text: "next" },
    { type: "li", depth: 0, text: "dash" },
  ]);
});

test("a half-streamed answer still parses", () => {
  assert.deepEqual(parseBlocks("### Fix\n1. Enable **Fallb"), [
    { type: "h", text: "Fix" },
    { type: "li", depth: 0, n: 1, text: "Enable **Fallb" },
  ]);
});

test("inline bold and code; unmatched markers stay text", () => {
  assert.deepEqual(parseInline("Go to **Settings** and see `ERR_PAY_502` now"), [
    { kind: "text", text: "Go to " }, { kind: "b", text: "Settings" },
    { kind: "text", text: " and see " }, { kind: "code", text: "ERR_PAY_502" }, { kind: "text", text: " now" },
  ]);
  assert.deepEqual(parseInline("Enable **Fallb"), [{ kind: "text", text: "Enable **Fallb" }]);
});

test("HTML in model output is only ever text", () => {
  assert.deepEqual(parseInline("<img src=x onerror=alert(1)>"), [{ kind: "text", text: "<img src=x onerror=alert(1)>" }]);
});
