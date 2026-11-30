// Minimal markdown for "Deep answer" text (pure, unit-tested with node --test).
// Only what the Gemini Enterprise assistant actually sends: headings, "---" rules, bullet and
// numbered lists (nested by indentation), paragraphs, **bold** and `code`. The panel turns the
// result into DOM nodes with textContent, so model output is never parsed as HTML.

// "### Root cause" / "* item" / "  1. step" / "---" / text  ->  [{type, text, depth?, n?}]
export function parseBlocks(text) {
  const blocks = [];
  for (const raw of (text || "").replace(/\r/g, "").split("\n")) {
    const line = raw.trimEnd();
    if (!line.trim()) continue;
    let m;
    if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) blocks.push({ type: "hr" });
    else if ((m = line.match(/^\s*#{1,6}\s+(.*)$/))) blocks.push({ type: "h", text: m[1] });
    else if ((m = line.match(/^(\s*)[*\-•+]\s+(.*)$/))) blocks.push({ type: "li", depth: depth(m[1]), text: m[2] });
    else if ((m = line.match(/^(\s*)(\d+)[.)]\s+(.*)$/)))
      blocks.push({ type: "li", depth: depth(m[1]), n: Number(m[2]), text: m[3] });
    else blocks.push({ type: "p", text: line.trim() });
  }
  return blocks;
}

const depth = (indent) => Math.min(3, Math.floor(indent.replace(/\t/g, "    ").length / 2));

// "Check **Settings** then run `openssl`"  ->  [{kind:"text"},{kind:"b"},{kind:"text"},{kind:"code"}]
export function parseInline(text) {
  const out = [];
  const re = /\*\*(.+?)\*\*|`([^`]+)`/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push({ kind: "text", text: text.slice(last, m.index) });
    out.push(m[1] != null ? { kind: "b", text: m[1] } : { kind: "code", text: m[2] });
    last = re.lastIndex;
  }
  if (last < text.length) out.push({ kind: "text", text: text.slice(last) });
  return out;
}
