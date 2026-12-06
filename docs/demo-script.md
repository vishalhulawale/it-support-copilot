# Demo script – Support Voice Copilot (EchoOps)

Target: a **≤ 2 min video** built around a **~90 s Hinglish support call** (ERR_PAY_502 after a certificate
rotation). Every number on screen comes from the live run or `docs/metrics.md`. Nothing is mocked.

Reviewer asks this video must answer, and where:
1. Sub-second latency with both streams live: the latency badge in the header + transcript `ms` tags + the metrics slide.
2. Hindi–English code-switching: the transcript (Hindi heard → Latin Hinglish shown, codes highlighted) + the metrics slide.
3. Measured cost per call: the "This call cost ₹… / $…" card at the end + the metrics slide.

## Cast and setup
- **Customer** ("Rohit", Metro Gadgets, account ACR-10156): a teammate on a Google Meet call, on another
  laptop or phone. Backup: Replay mode with the bundled clip (see "Plan B").
- **Engineer** (you): Chrome with the Meet tab and the copilot pop-out window side by side.
- Gateway on Cloud Run, warmed (`bash gateway/deploy.sh warm` 15 min before; `cool` after).
- Extension Settings: Cloud Run URL + access key (`bash gateway/deploy.sh url` / `key`).
- Screen: 1920×1080, Meet tab on the left third, pop-out window (1280×800) on the right. Browser zoom 110 %
  for the pop-out so text is readable in the video.
- Before recording: one throw-away call to warm everything up (first Gemini call is slower).
- Second Chrome profile (or window) signed in to the Gemini Enterprise web app as **admin@itsupportcopilot.xyz**
  (your Gmail account isn't a user of the org's app): https://vertexaisearch.cloud.google.com/home/cid/952500e3-02b8-4070-ad83-4eb735d927b3
  The agent takes **30–40 s** to answer, so ask "What did we promise Metro Gadgets?" once before the take
  (warms it up and confirms the answer), then ask again on camera and cut the wait.

## The call (~90 s)

Speak naturally; small changes are fine (the copilot doesn't need exact words). Pauses (⏸) give the
fix card time to appear on camera.

| # | Who | Line (read in Hinglish) | What should appear |
|---|---|---|---|
| 1 | Engineer | "Hi, Acme Retail Cloud support, main &lt;your name&gt; bol raha hoon. Kaise help kar sakta hoon?" | "You" line, `en-IN`/`hi-IN` tag, ms lag |
| 2 | Customer | "Hello, haan, main Metro Gadgets se bol raha hoon. Dekhiye, hamara checkout subah se fail ho raha hai." | Customer line; mood needle moves left |
| 3 | Customer | "Screen par error aa raha hai… ERR pay five zero two." | `ERR_PAY_502` highlighted red, chip appears; "Searching knowledge base…" card |
| 4 | Customer | "Kal raat humne SSL certificate rotate kiya tha, uske baad se hi payments nahi ho rahe." ⏸ | **Fix card appears while the customer is still talking**: "NovaPay mTLS certificate…", steps, citation RB-001, similar ticket SUP-2240 |
| 5 | Customer | "Hamara account ID hai A C R one zero one five six. Please jaldi check kijiye, customers bahut complaint kar rahe hain." | `ACR-10156` highlighted green; **Customer column fills in: Metro Gadgets Hub · Enterprise · Mumbai · NovaPay (bring your own credentials) · last deploy · recent ticket SUP-2321**; mood → Frustrated; **yellow alert under the meter: "Frustration rising. Share the fix and an ETA now, or offer escalation to L2."** |
| 5b | Engineer | (no line) Click **Deep answer** on the fix card while the customer is still talking | "Searching runbooks and past tickets… N s" counter; the answer streams in ~20–30 s later, during lines 6–9 |
| 6 | Engineer | Read the card's **Suggested reply** (Hinglish), e.g. "Samajh gaya. Lagta hai naya certificate NovaPay ke side update nahi hua. Aap Settings → Payments → Processor credentials mein full-chain PEM upload kar dijiye…" | Your line transcribed live |
| 7 | Customer | "Okay, upload kar raha hoon… haan, Test connection 200 OK aa gaya." | Mood needle moves right |
| 8 | Engineer | "Perfect. Main ticket bana deta hoon aur aapko summary email kar dunga. Aur kuch?" | |
| 9 | Customer | "Nahi bas, thank you!" | Mood → Happy |
| 10 | Engineer | Click **Stop** (only after the Deep answer says "Ready in …") | **Cost card**: "This call cost ₹… / $…", per-item breakdown incl. one "streamAssist (Deep answer)" line |

## Shot list (≤ 2:00)

| Time | Shot | Voice-over / caption |
|---|---|---|
| 0:00–0:07 | Title card: "Support Voice Copilot · EchoOps" over a blurred Meet call | "Support engineers in India switch between Hindi and English on every call. Finding the fix takes minutes." |
| 0:07–0:12 | Click the toolbar icon → **Pop out** → three columns appear | "Our copilot sits beside Google Meet and listens to both sides of the call." |
| 0:12–0:50 | Lines 1–5, full screen on the pop-out (Meet tab visible on the left) | Caption on line 3: "Hindi + English, error code caught live". Caption on line 4: "Fix found in company runbooks **before the customer finishes**". Caption on line 5: "Frustration detected, escalation suggested". Zoom on the latency pills: "Transcript ~0.6 s · Fix ~2.7 s". |
| 0:50–0:53 | Line 5b: click **Deep answer** (short zoom on the button + counter) | Caption: "Need more? Ask Gemini Enterprise, on demand." |
| 0:53–1:05 | Lines 6–9, zoom on the Suggested reply card and the Similar past tickets | "It drafts a reply in the customer's own style, with sources." |
| 1:05–1:13 | **Cut** to the finished Deep answer: scroll root cause → how to confirm → sources | "A deeper answer across every runbook and past ticket. It takes about 30 s, so it's a button, never on the live path." |
| 1:13–1:20 | Line 10 → cost card, zoom | "And it measures what every call costs." Caption with the take's real numbers, e.g. "₹2.6 live copilot + ₹9.3 Deep answer (upper bound)". |
| 1:20–1:36 | **Create ticket** → draft opens → change severity → **Draft in Gmail** (Gmail compose opens with the Hinglish customer message; don't send on camera, or send to your own address) → back to the panel → **Approve & save** → "Saved as SUP-…" | "After the call, a ticket and a customer email are drafted. Nothing is saved or sent until the engineer approves." |
| 1:36–1:50 | Gemini Enterprise app (admin profile): ask "What did we promise Metro Gadgets?" → **cut the 30–40 s wait** → answer with the commitments | "Every approved call becomes searchable knowledge for the whole team." The note saved in this take may not be indexed yet; an earlier Metro Gadgets ticket (SUP-1129-…) answers just as well. |
| 1:50–2:00 | Metrics slide (screenshot of `docs/metrics.md` tables): latency p50/p95, WER 2.2 %, codes 13/13, cost per call | "Measured, not claimed: sub-second transcripts, Hinglish handled, cost per call known." |

## Plan B (no second person / bad network)
Turn on **Replay recording** in the pop-out and press Start: the bundled clip (lines 2–5, synthetic Hinglish voice)
plays as the customer while you speak lines 1 and 6 live into the mic. Say on screen "customer audio
replayed from a recording". Everything downstream (transcript, fix card, Deep answer, cost) is still live.
If the Deep answer fails or is slow on the take, skip shots 0:50–0:53 and 1:05–1:13 and give the time to the
ticket shot; the rest of the story doesn't depend on it.

## After recording
- `bash gateway/deploy.sh cool`
- Check billing in the console.
- Use the real per-call cost from the take in the caption (don't reuse ₹2.62 if the take differs). The Deep answer line is priced at the Gemini Enterprise overage rate ($0.10), an upper bound: say "up to".
