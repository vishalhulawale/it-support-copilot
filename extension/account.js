// Formatting helpers for the account card (pure, tested in extension/test/account.test.mjs).

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const pad = (n) => String(n).padStart(2, "0");

// "Today, 10:15" / "Yesterday, 18:00" / "3 Dec, 10:15" (local time). Empty string if unparseable.
export function formatWhen(iso, now = new Date()) {
  const d = new Date(iso);
  if (!iso || Number.isNaN(d.getTime())) return "";
  const time = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diffDays = Math.round((day(now) - day(d)) / 86_400_000);
  if (diffDays === 0) return `Today, ${time}`;
  if (diffDays === 1) return `Yesterday, ${time}`;
  return `${d.getDate()} ${MONTHS[d.getMonth()]}, ${time}`;
}

// "2026-11-14" -> "14 Nov" (no time zone shift: the date is split as text).
export function shortDate(ymd) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(ymd || "");
  return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]}` : "";
}

// Rows for the key/value list, skipping empty fields.
export function accountRows(a) {
  return [
    ["Plan", a.plan],
    ["Region", a.region],
    ["Payments", a.processor],
    ["Contact", a.contact],
    ["Last deploy", formatWhen(a.lastDeploy)],
    ["Open tickets", a.openTickets == null ? "" : String(a.openTickets)],
  ].filter(([, v]) => v);
}
