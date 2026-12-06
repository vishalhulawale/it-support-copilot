import { test } from "node:test";
import assert from "node:assert/strict";
import { accountRows, formatWhen, shortDate } from "../account.js";

const now = new Date(2026, 11, 6, 15, 0); // 6 Dec 2026, 15:00 local

test("formatWhen: today, yesterday, older, bad input", () => {
  assert.equal(formatWhen(new Date(2026, 11, 6, 9, 5).toISOString(), now), "Today, 09:05");
  assert.equal(formatWhen(new Date(2026, 11, 5, 23, 40).toISOString(), now), "Yesterday, 23:40");
  assert.equal(formatWhen(new Date(2026, 11, 3, 10, 15).toISOString(), now), "3 Dec, 10:15");
  assert.equal(formatWhen("", now), "");
  assert.equal(formatWhen("not a date", now), "");
});

test("shortDate", () => {
  assert.equal(shortDate("2026-11-14"), "14 Nov");
  assert.equal(shortDate("2026-01-03"), "3 Jan");
  assert.equal(shortDate(undefined), "");
});

test("accountRows skips empty fields but keeps 0 open tickets", () => {
  const rows = accountRows({ plan: "Enterprise", region: "", processor: null, openTickets: 0 });
  assert.deepEqual(rows, [["Plan", "Enterprise"], ["Open tickets", "0"]]);
});
