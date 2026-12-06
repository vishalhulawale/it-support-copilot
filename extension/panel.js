// Side panel UI: Start/Stop, Replay toggle, live transcript, customer context, fix cards.
// Audio capture lives in the offscreen document; this page only sends commands and renders events.
// Everything from the network is rendered with textContent / DOM nodes, never innerHTML.

import { highlight } from "./highlight.js";
import { parseBlocks, parseInline } from "./richtext.js";
import { fromFormValues, gmailComposeUrl, httpBase, toFormValues } from "./ticket.js";
import { alertMessage, moodLabel, nextAlert, smoothMood } from "./mood.js";
import { accountRows, shortDate } from "./account.js";

const $ = (id) => document.getElementById(id);
const els = {
  start: $("start"), stop: $("stop"), replay: $("replay"), status: $("status"),
  gateway: $("gateway"), transcript: $("transcript"), live: $("live"), grantMic: $("grantMic"),
  context: $("context"), needle: $("needle"), moodText: $("moodText"), chips: $("chips"), moodAlert: $("moodAlert"), account: $("account"), acctTop: $("acctTop"),
  latency: $("latency"), cards: $("cards"), showOriginal: $("showOriginal"),
  createTicket: $("createTicket"), actionStatus: $("actionStatus"), sheet: $("ticketSheet"),
  form: $("ticketForm"), approve: $("approveTicket"), discard: $("discardTicket"), copySummary: $("copySummary"), gmailSummary: $("gmailSummary"),
  accessKey: $("accessKey"), popout: $("popout"), latencyTop: $("latencyTop"), costSlot: $("costSlot"),
  similar: $("similar"), similarList: $("similarList"),
};

// Same page, two layouts: the narrow side panel, and ?view=wide = three columns in its own window.
const WIDE = new URLSearchParams(location.search).get("view") === "wide";
document.body.classList.toggle("wide", WIDE);
let callId = null;        // set by the gateway's "ready" event; used for post-call actions
const LABEL = { customer: "Customer", engineer: "You" };

let interimEl = {};      // speaker -> element showing that speaker's current interim text
let segBySeq = new Map(); // customer transcript seq -> element (so insights can update it)
let entities = { errorCodes: [], accountIds: [], products: [] };
let cardEls = new Map();  // fix-card key -> element
let lat = { transcript: [], fix: null };
let similar = new Map();  // ticket title -> uri, newest first

// ---------- theme: light by default, toggle in the header, shared by side panel and pop-out ----------
const themeBtn = $("theme");
function applyTheme(theme) {
  const dark = theme === "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  themeBtn.textContent = dark ? "☀" : "☾";
  const label = dark ? "Switch to light mode" : "Switch to dark mode";
  themeBtn.title = label;
  themeBtn.setAttribute("aria-label", label);
}
applyTheme("light");
chrome.storage.local.get("theme").then((s) => applyTheme(s.theme));
themeBtn.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  applyTheme(next);
  chrome.storage.local.set({ theme: next });
});
// The other window (side panel <-> pop-out) follows when the theme changes.
chrome.storage.onChanged.addListener((changes) => { if (changes.theme) applyTheme(changes.theme.newValue); });

// ---------- settings ----------
chrome.storage.local.get(["gateway", "accessKey", "replay", "showOriginal"]).then((s) => {
  if (s.gateway) els.gateway.value = s.gateway;
  els.accessKey.value = s.accessKey || "";
  els.replay.checked = !!s.replay;
  els.showOriginal.checked = !!s.showOriginal;
  document.body.classList.toggle("show-original", els.showOriginal.checked);
});
els.gateway.addEventListener("change", () => chrome.storage.local.set({ gateway: els.gateway.value }));
els.accessKey.addEventListener("change", () => chrome.storage.local.set({ accessKey: els.accessKey.value.trim() }));
els.replay.addEventListener("change", () => chrome.storage.local.set({ replay: els.replay.checked }));
els.showOriginal.addEventListener("change", () => {
  chrome.storage.local.set({ showOriginal: els.showOriginal.checked });
  document.body.classList.toggle("show-original", els.showOriginal.checked);
});

// ---------- small helpers ----------
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
function setStatus(text, level = "info") {
  els.status.textContent = text;
  els.status.className = `status ${level}`;
}
let liveTimer = null;
function setLive(on) {
  els.start.disabled = on;
  els.stop.disabled = !on;
  els.live.hidden = !on;
  clearInterval(liveTimer);
  if (on) {   // call timer in the top bar (mm:ss)
    const t0 = Date.now(), out = $("liveTime");
    const tick = () => {
      const s = Math.floor((Date.now() - t0) / 1000);
      out.textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
    };
    tick(); liveTimer = setInterval(tick, 1000);
  }
}
const secs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${ms} ms`);
const median = (a) => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };

// gs://bucket/path -> Cloud Storage browser link (opens with the engineer's Google login)
function sourceLink(uri) {
  return uri?.startsWith("gs://") ? `https://storage.cloud.google.com/${uri.slice(5)}` : uri || "#";
}

function reset() {
  callId = null;
  els.createTicket.disabled = true;
  els.sheet.hidden = true;
  els.transcript.replaceChildren();
  els.cards.replaceChildren();
  els.chips.replaceChildren();
  els.latency.textContent = "";
  els.latencyTop.textContent = "";
  els.costSlot.replaceChildren();
  similar = new Map(); renderSimilar();
  interimEl = {}; segBySeq = new Map(); cardEls = new Map();
  entities = { errorCodes: [], accountIds: [], products: [] };
  lat = { transcript: [], fix: null };
  resetMood();
  els.account.replaceChildren(); els.account.hidden = true; delete els.account.dataset.id;
  els.acctTop.textContent = ""; els.acctTop.hidden = true;
  els.context.hidden = true;
}

// ---------- transcript ----------
function renderTranscript(ev) {
  let seg = interimEl[ev.speaker];
  if (!seg) {
    seg = el("div");
    const meta = el("div", "meta");
    meta.append(el("span", "who"), el("span", "lang"), el("span", "lag"));
    seg.append(meta, el("div", "text"), el("div", "orig"));
    els.transcript.appendChild(seg);
  }
  seg.className = `seg ${ev.speaker} ${ev.isFinal ? "final" : "interim"}`;
  seg.querySelector(".who").textContent = LABEL[ev.speaker] ?? ev.speaker;
  seg.querySelector(".lang").textContent = ev.lang || "";
  seg.querySelector(".lag").textContent = ev.lagMs != null ? `${ev.lagMs} ms` : "";
  setText(seg.querySelector(".text"), ev.text);
  seg.querySelector(".orig").textContent = "";
  segBySeq.set(ev.seq, seg);
  interimEl[ev.speaker] = ev.isFinal ? null : seg; // finals are frozen; next result starts a new line
  if (ev.isFinal && ev.lagMs != null) { lat.transcript.push(ev.lagMs); renderLatency(); }
  els.transcript.scrollTop = els.transcript.scrollHeight;
}

function setText(node, text) {
  node.replaceChildren(...highlight(text, entities, (t, kind) => el("mark", kind, t)));
}

// ---------- insights (normalized text, entities, mood) ----------
function renderInsight(ev) {
  els.context.hidden = false;
  entities = ev.entities;
  const seg = segBySeq.get(ev.sourceSeq);
  if (seg && ev.normalizedText) {
    const textEl = seg.querySelector(".text");
    const original = textEl.textContent;
    setText(textEl, ev.normalizedText);
    if (original !== ev.normalizedText) seg.querySelector(".orig").textContent = original;
  }
  renderChips();
  if (ev.isFinal) setMood(ev.sentiment);
}

function renderChips() {
  els.chips.replaceChildren(
    ...entities.errorCodes.map((c) => el("span", "chip code", c)),
    ...entities.accountIds.map((a) => el("span", "chip acct", a)),
    ...entities.products.slice(0, 4).map((p) => el("span", "chip prod", p)),
  );
}

let mood = 0;
let moodAlertOn = false;
function resetMood() { mood = 0; moodAlertOn = false; renderMood(); }
function setMood(sentiment) { mood = smoothMood(mood, sentiment); renderMood(); }
function renderMood() {
  els.needle.style.left = `${((mood + 1) / 2) * 100}%`;
  els.moodText.textContent = moodLabel(mood);
  els.moodText.style.color = mood <= -0.2 ? "var(--code)" : mood >= 0.3 ? "var(--ok)" : "";
  // Escalation alert: shown while the customer stays frustrated, hidden again once they calm down.
  moodAlertOn = nextAlert(moodAlertOn, mood);
  els.moodAlert.hidden = !moodAlertOn;
  if (moodAlertOn) els.moodAlert.querySelector(".msg").textContent = alertMessage(cardEls.size > 0);
}

// Targets: transcript under 1 s, fix card under 3 s from the words that triggered it (green dot), else amber.
const TARGET_MS = { Transcript: 1000, Fix: 3000 };
function renderLatency() {
  const parts = [];
  if (lat.transcript.length) parts.push(["Transcript", median(lat.transcript)]);
  if (lat.fix != null) parts.push(["Fix", lat.fix]);
  // Built twice because a DOM node can only live in one place (top bar + customer column).
  const build = () => parts.map(([k, ms]) => {
    const pill = el("span", ms <= TARGET_MS[k] ? "stat" : "stat slow");
    pill.title = `${k} target: under ${secs(TARGET_MS[k])}`;
    pill.append(el("i"), document.createTextNode(k), el("b", null, secs(ms)));
    return pill;
  });
  els.latency.replaceChildren(...build());
  els.latencyTop.replaceChildren(...build());
}

// "SUP-2240-urbanthreads-err-pay-502" -> ["SUP-2240", "urbanthreads err pay 502"]
function ticketLabel(title) {
  const m = title.match(/^(SUP-\d+(?:-\d{6})?)-?(.*)$/i);
  return m ? [m[1].toUpperCase(), m[2].replace(/-/g, " ")] : [title, ""];
}

function renderSimilar() {
  const items = [...similar].slice(0, 4).map(([title, uri]) => {
    const [id, rest] = ticketLabel(title);
    const a = el("a");
    a.href = sourceLink(uri); a.target = "_blank"; a.rel = "noopener";
    a.append(el("span", "tid", id), document.createTextNode(rest));
    const li = el("li"); li.append(a); return li;
  });
  els.similarList.replaceChildren(...items);
  els.similar.hidden = items.length === 0;
}

// ---------- account (read-only lookup in the gateway's account records) ----------
function renderAccount(ev) {
  const a = ev.account;
  if (els.account.dataset.id && els.account.dataset.id !== a.accountId) return; // keep the first account of the call
  els.context.hidden = false;
  els.account.dataset.id = a.accountId;
  const head = el("div", "acct-head");
  head.append(el("strong", "name", a.name), el("span", "chip acct", a.accountId));
  const dl = el("dl", "kv");
  for (const [k, v] of accountRows(a)) dl.append(el("dt", null, k), el("dd", null, v));
  const parts = [head, dl];
  if (a.recentTickets?.length) {
    const ul = el("ul", "acct-tickets");
    for (const t of a.recentTickets) {
      const li = el("li");
      li.append(el("span", "tid", t.id), el("span", "ttl", t.title),
        el("span", "tmeta", [t.severity, t.status, shortDate(t.date)].filter(Boolean).join(" · ")));
      ul.append(li);
    }
    parts.push(el("h4", null, "Recent tickets"), ul);
  }
  const ms = ev.timing?.lookupMs;
  parts.push(el("p", "src", `From account records${ms != null ? ` · ${ms} ms` : ""}`));
  els.account.replaceChildren(...parts);
  els.account.hidden = false;
  els.acctTop.textContent = `${a.name} · ${a.accountId}`;
  els.acctTop.hidden = false;
}

function renderUnknownAccount(ev) {
  if (els.account.dataset.id) return; // an account is already shown
  els.context.hidden = false;
  els.account.replaceChildren(el("p", "src", `${ev.accountId} isn't in the account records. Check the ID with the customer.`));
  els.account.hidden = false;
}

// ---------- fix cards ----------
function cardFor(key) {
  let card = cardEls.get(key);
  if (!card) {
    card = el("article", "card");
    for (const other of cardEls.values()) other.classList.add("old");
    els.cards.prepend(card); // newest on top
    cardEls.set(key, card);
  }
  return card;
}

function renderPending(ev) {
  const card = cardFor(ev.key);
  if (card.querySelector("h2")) {
    // Keep showing the earlier card while a more specific one is being built.
    card.querySelector(".cardmeta").textContent = `Refining: “${ev.query}”…`;
    return;
  }
  card.className = "card pending";
  card.replaceChildren(el("div", "progress"), document.createTextNode(`Searching the knowledge base for “${ev.query}”`));
}

// An intent-only card is replaced by an error-code card: reuse the same element so it doesn't flicker.
function supersede(ev) {
  const card = cardEls.get(ev.key);
  cardEls.delete(ev.key);
  if (card && !cardEls.has(ev.by)) cardEls.set(ev.by, card);
  else card?.remove();
}

function renderCardError(ev) {
  const card = cardFor(ev.key);
  card.className = "card failed";
  card.replaceChildren(document.createTextNode(`No fix card for this one: ${ev.message}. Keep talking; the next sentence retries.`));
}

function renderCard(ev) {
  const card = cardFor(ev.key);
  card.className = "card";
  const steps = el("ol");
  ev.steps.forEach((s) => steps.append(el("li", null, s)));

  const reply = el("div", "reply");
  const head = el("div", "head");
  const copy = el("button", "btn sm", "Copy");
  copy.addEventListener("click", async () => {
    await navigator.clipboard.writeText(ev.reply);
    copy.textContent = "Copied";
    setTimeout(() => (copy.textContent = "Copy"), 1200);
  });
  head.append(el("span", null, "Suggested reply"), copy);
  reply.append(head, el("div", null, ev.reply));

  const cites = el("div", "cites");
  for (const c of ev.citations) {
    const a = el("a", null, c.title);
    a.href = sourceLink(c.uri);
    a.target = "_blank";
    a.rel = "noopener";
    cites.append(a);
  }
  const t = ev.timing;
  const meta = el("div", "cardmeta");
  meta.append(el("span", t.sinceAudioMs <= TARGET_MS.Fix ? "fast" : null, `Ready ${secs(t.sinceAudioMs)} after it was said`),
              el("span", null, `Search ${secs(t.searchMs)}`), el("span", null, `Written in ${secs(t.cardMs)}`));
  if (ev.fromInterim) meta.append(el("span", null, "Started before the sentence ended"));

  const more = el("div", "cardactions");
  const deepBtn = el("button", "btn sm", "Deep answer");
  deepBtn.title = "Ask the Gemini Enterprise assistant for root cause, checks and the full fix (about 30 s). Read-only.";
  deepBtn.addEventListener("click", () => runDeepAnswer(card, ev.title, deepBtn));
  more.append(deepBtn, el("span", null, "Root cause, checks and full fix from all runbooks and past tickets. About 30 s."));

  card.replaceChildren(el("h2", null, ev.title), steps, reply, cites, meta, more);
  if (card._deep) card.append(card._deep);   // keep an open deep answer when the card is refined
  // newest card's similar tickets go first
  similar = new Map([...(ev.related || []).map((t) => [t.title, t.uri]), ...similar]);
  renderSimilar();
  if (lat.fix == null) { lat.fix = t.sinceAudioMs; renderLatency(); }
}

// ---------- deep answer (streamAssist, on demand; read-only, nothing is saved) ----------
function renderRich(node, text) {
  const nodes = [];
  let list = null;   // consecutive list items share one <ul>/<ol>
  for (const b of parseBlocks(text)) {
    if (b.type !== "li") list = null;
    if (b.type === "hr") { nodes.push(el("hr")); continue; }
    const tag = b.type === "h" ? "h3" : b.type === "li" ? "li" : "p";
    const item = el(tag);
    for (const seg of parseInline(b.text)) item.append(seg.kind === "text" ? document.createTextNode(seg.text) : el(seg.kind === "b" ? "strong" : "code", null, seg.text));
    if (b.type === "li") {
      if (!list || list.ordered !== (b.n != null)) {
        list = { el: el(b.n != null ? "ol" : "ul"), ordered: b.n != null };
        nodes.push(list.el);
      }
      if (b.n != null) item.value = b.n;
      item.style.marginLeft = `${b.depth * 16}px`;
      list.el.append(item);
    } else nodes.push(item);
  }
  node.replaceChildren(...nodes);
}

async function runDeepAnswer(card, cardTitle, btn) {
  if (!callId) return;
  btn.disabled = true;
  const box = el("section", "deep");
  const head = el("div", "deephead");
  const status = el("span", "deepstatus", "Asking the Gemini Enterprise assistant…");
  head.append(el("strong", null, "Deep answer"), status);
  const body = el("div", "deepbody");
  box.append(el("div", "progress"), head, body);
  card._deep?.remove();
  card._deep = box;
  card.append(box);

  const t0 = performance.now();
  const tick = setInterval(() => { if (!body.textContent) status.textContent = `Searching runbooks and past tickets… ${Math.round((performance.now() - t0) / 1000)} s`; }, 1000);
  let text = "";
  const finish = (msg) => { clearInterval(tick); box.querySelector(".progress")?.remove(); btn.disabled = false; if (msg) status.textContent = msg; };
  try {
    const res = await fetch(httpBase(els.gateway.value) + `/calls/${callId}/deep-answer`, {
      method: "POST", headers: { "content-type": "application/json", "x-copilot-key": els.accessKey.value.trim() },
      body: JSON.stringify({ cardTitle }),
    });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`);
    // NDJSON: one JSON event per line, arriving while the assistant writes.
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += value;
      let nl;
      while ((nl = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, nl); buf = buf.slice(nl + 1);
        if (!line.trim()) continue;
        const ev = JSON.parse(line);
        if (ev.type === "text") {
          text += ev.text;
          renderRich(body, text);
          status.textContent = "Writing…";
        } else if (ev.type === "done") {
          const cites = el("div", "cites");
          for (const c of ev.citations || []) {
            const a = el("a", null, c.title);
            a.href = sourceLink(c.uri); a.target = "_blank"; a.rel = "noopener";
            cites.append(a);
          }
          if (cites.childElementCount) box.append(el("div", "deeplabel", "Sources"), cites);
          finish(`Ready in ${secs(ev.totalMs)}` + (ev.firstTextMs != null ? `, first words after ${secs(ev.firstTextMs)}` : ""));
          if (!text) body.textContent = "The assistant found no answer for this one.";
        } else if (ev.type === "error") {
          finish();
          status.textContent = `No deep answer: ${ev.message}`;
          box.classList.add("failed");
        }
      }
    }
    finish();
  } catch (e) {
    finish(`No deep answer: ${e.message}`);
    box.classList.add("failed");
  }
}

// ---------- cost of this call (sent by the gateway when the call ends) ----------
function money(usd, inr) {
  if (usd == null) return "–";
  const u = usd < 0.01 ? `$${usd.toFixed(4)}` : `$${usd.toFixed(3)}`;
  return inr != null ? `₹${inr.toFixed(2)} / ${u}` : u;
}

function renderCost(ev) {
  const card = el("article", "costcard");
  const total = el("div", "total");
  total.append(el("strong", null, ev.totalInr != null ? `₹${ev.totalInr.toFixed(2)}` : money(ev.totalUsd)),
               el("span", null, ev.totalInr != null ? money(ev.totalUsd) : ""));
  card.append(el("div", "label", ev.complete ? "This call cost" : "This call cost at least"), total);
  const list = el("ul", "costlist");
  const rate = ev.totalInr != null && ev.totalUsd ? ev.totalInr / ev.totalUsd : null;
  for (const i of ev.items) {
    const qty = i.unit === "tokens" ? `${Math.round(i.qty).toLocaleString()} tokens`
      : i.unit === "min" ? `${i.qty.toFixed(2)} min` : `${i.qty} ${i.unit}`;
    const li = el("li");
    li.append(el("span", null, `${i.name}, ${qty}`),
              el("span", "amt", i.usd == null ? "price missing" : money(i.usd, rate != null ? i.usd * rate : null)));
    list.append(li);
  }
  card.append(list);
  if (ev.missingPrices.length) {
    card.append(el("div", "note", "Some items have no price yet. Add them to gateway/pricing.yaml."));
  } else if (ev.pricesCheckedOn) {
    card.append(el("div", "note", `Unit prices checked ${ev.pricesCheckedOn}.`));
  }
  els.costSlot.replaceChildren(card);
}

// ---------- events from the gateway ----------
function render(ev) {
  switch (ev.type) {
    case "ready":
      callId = ev.callId;
      els.createTicket.disabled = false;
      els.actionStatus.textContent = "";
      return setStatus(`Connected (call ${ev.callId}).`);
    case "error": return setStatus(ev.message, "error");
    case "transcript": return ev.text && renderTranscript(ev);
    case "insight": return renderInsight(ev);
    case "fixcard_pending": return renderPending(ev);
    case "fixcard_error": return renderCardError(ev);
    case "fixcard": return renderCard(ev);
    case "fixcard_superseded": return supersede(ev);
    case "cost": return renderCost(ev);
    case "account": return renderAccount(ev);
    case "account_unknown": return renderUnknownAccount(ev);
  }
}

// ---------- buttons ----------
els.start.addEventListener("click", async () => {
  reset();
  setStatus("Starting…");
  await chrome.runtime.sendMessage({ target: "sw", type: "ensureOffscreen" });
  await chrome.runtime.sendMessage({
    target: "offscreen", type: "start", gatewayUrl: els.gateway.value, replay: els.replay.checked, key: els.accessKey.value.trim(),
  });
  setLive(true);
});

els.stop.addEventListener("click", async () => {
  await chrome.runtime.sendMessage({ target: "offscreen", type: "stop" });
  setLive(false);
});

// ---------- ticket: draft -> engineer edits -> approve (only then is anything saved) ----------
async function api(path, body) {
  const res = await fetch(httpBase(els.gateway.value) + path, {
    method: "POST", headers: { "content-type": "application/json", "x-copilot-key": els.accessKey.value.trim() },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail ? JSON.stringify(data.detail) : `HTTP ${res.status}`);
  return data;
}

function fillForm(ticket) {
  const v = toFormValues(ticket);
  for (const field of els.form.elements) if (field.name in v) field.value = v[field.name];
}

function readForm() {
  const values = {};
  for (const field of els.form.elements) if (field.name) values[field.name] = field.value;
  return fromFormValues(values);
}

function openSheet(open) {
  els.sheet.hidden = !open;
  const badge = els.sheet.querySelector(".badge");
  badge.textContent = "Not saved yet";
  badge.className = "badge";
  els.approve.disabled = false;
}

els.createTicket.addEventListener("click", async () => {
  if (!callId) return;
  els.createTicket.disabled = true;
  els.actionStatus.textContent = "Drafting ticket…";
  try {
    const { draft, llmMs } = await api(`/calls/${callId}/ticket/draft`);
    fillForm(draft);
    openSheet(true);
    els.actionStatus.textContent = `Draft ready in ${secs(llmMs)}. Review, then approve.`;
  } catch (e) {
    els.actionStatus.textContent = `Draft failed: ${e.message}`;
  } finally {
    els.createTicket.disabled = false;
  }
});

els.discard.addEventListener("click", () => {
  openSheet(false);
  els.actionStatus.textContent = "Draft discarded. Nothing was saved.";
});

els.copySummary.addEventListener("click", async () => {
  await navigator.clipboard.writeText(els.form.elements.customerSummary.value);
  els.copySummary.textContent = "Copied";
  setTimeout(() => (els.copySummary.textContent = "Copy message"), 1200);
});

// Opens a Gmail draft in a new tab; the engineer reviews it and presses Send there. Nothing is sent from here.
els.gmailSummary.addEventListener("click", () => {
  const f = els.form.elements;
  if (!f.customerSummary.value.trim()) return f.customerSummary.focus();
  chrome.tabs.create({ url: gmailComposeUrl({ title: f.title.value, message: f.customerSummary.value }) });
  els.actionStatus.textContent = "Gmail draft opened. Review it and press Send there.";
});

els.approve.addEventListener("click", async () => {
  const ticket = readForm();
  if (!ticket.title) return els.form.elements.title.focus();
  els.approve.disabled = true;
  try {
    const saved = await api(`/calls/${callId}/ticket/approve`, ticket);
    const badge = els.sheet.querySelector(".badge");
    badge.textContent = `Saved as ${saved.ticketId}`;
    badge.className = "badge saved";
    els.actionStatus.textContent = `Ticket ${saved.ticketId} saved · call note added to the knowledge base.`;
    setTimeout(() => openSheet(false), 1500);
  } catch (e) {
    els.approve.disabled = false;
    els.actionStatus.textContent = `Save failed: ${e.message}`;
  }
});

// Pop out: open this page as a wide three-column window (start the call from there for the video).
els.popout.addEventListener("click", () => chrome.windows.create({
  url: chrome.runtime.getURL("panel.html?view=wide"), type: "popup", width: 1280, height: 800,
}));

// The offscreen document can't show a permission prompt, so ask from a normal tab once.
els.grantMic.addEventListener("click", () => chrome.tabs.create({ url: "permission.html" }));

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.target !== "panel") return;
  if (msg.type === "status") {
    setStatus(msg.text, msg.level);
    if (msg.level === "error") setLive(false);
  } else if (msg.type === "event") render(msg.event);
  else if (msg.type === "closed") setLive(false);
  else if (msg.type === "micDenied") els.grantMic.parentElement.open = true;
});
