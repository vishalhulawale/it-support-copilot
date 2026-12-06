# Prototype submission – texts (hack2skill form, 6 Dec 2026)

Every form field is limited to 1024 characters. Character counts are checked by `python -c` before pasting.

**Challenge:** Customer & Frontline Voice Agents

## Prototype Brief

<!-- brief:start -->
Support Voice Copilot is a Chrome extension that sits beside a Google Meet support call and listens to both sides in English, Hindi and Hinglish. Customer (Meet tab) and engineer (mic) are two separate Chirp 3 streams. Gemini 3.5 Flash-Lite turns Hindi into Latin-script Hinglish and picks out error codes, account IDs and sentiment. As soon as a code is heard, it searches the Gemini Enterprise data store (runbooks + past tickets) and writes a cited fix and a ready-to-say Hinglish reply while the customer is still talking. It also shows the customer's account, an escalation alert when frustration rises, and an on-demand streamAssist Deep answer. After the call it drafts a ticket and a Gmail message; nothing is saved or sent until the engineer approves. An ADK agent on Agent Engine answers "What did we promise customer X?" in Gemini Enterprise. Measured on Cloud Run: transcript p50 0.6 s with both streams live, fix 2.7 s, WER 2.2%, cost ₹2.6 per demo call.
<!-- brief:end -->

## Share your build journey

<!-- journey:start -->
7 days, one Java developer new to Python and LLM apps, built with Claude Code. Day 1: three risk spikes. Chirp 3 + Hindi only works in the "us"/"eu" regions, and supershort endpointing cut finals to ~0.8 s. streamAssist was grounded but took ~19 s to first words, so we moved the live path to Gemini Enterprise data-store search (~1.4 s, 0.2 s on Cloud Run) and kept streamAssist for a Deep answer button. Day 2: MV3 tabCapture + mic, an AudioWorklet downsampling to 16 kHz PCM16, one WebSocket. Day 3: gemini-3.5-flash p50 4.1 s with a 178 s outlier vs flash-lite 1.2 s, so flash-lite plus hedged requests. Codes were 5/13 until we gave Gemini the error catalogue: now 13/13. Day 4: approval-gated tickets, call notes indexed back into the KB, and the ADK agent in Gemini Enterprise. Day 5: per-stage latency stamps and a cost meter on every call. Day 6: Cloud Run, a GCP Organization for the GE web app, UI polish. Day 7: account lookup, frustration alert, Gmail drafts, video.
<!-- journey:end -->
