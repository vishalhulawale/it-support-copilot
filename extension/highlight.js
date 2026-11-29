// Finds spoken forms of error codes / account IDs in transcript text so the panel can highlight them.
// "ERR_PAY_502" also matches "ERR pay 502", "err-pay-502"; "ACR-10156" matches "ACR 10156".
// Pure module (no DOM), unit-tested with node --test.

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

export function codePattern(code) {
  const parts = code.split(/[\s_-]+/).filter(Boolean).map(escape);
  return parts.length ? parts.join("[\\s_-]*") : null;
}

/**
 * Split `text` into plain strings and highlighted pieces.
 * @param makeMark (text, kind) => node, kind is "code" or "acct"
 * @returns array of strings / nodes, ready for element.replaceChildren(...)
 */
export function highlight(text, entities, makeMark = (t, kind) => ({ kind, text: t })) {
  const rules = [
    ...(entities?.errorCodes || []).map((c) => [codePattern(c), "code"]),
    ...(entities?.accountIds || []).map((a) => [codePattern(a), "acct"]),
  ].filter(([p]) => p);
  if (!rules.length || !text) return [text ?? ""];

  const re = new RegExp(rules.map(([p]) => `(${p})`).join("|"), "gi");
  const out = [];
  let last = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const group = m.slice(1).findIndex((g) => g !== undefined); // which rule matched
    out.push(makeMark(m[0], rules[group][1]));
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}
