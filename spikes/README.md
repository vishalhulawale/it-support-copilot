# M0 risk spikes

## Setup (once)

```powershell
cd spikes
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
gcloud auth application-default login   # if not done yet
```

The scripts read `GCP_PROJECT_ID` from the repo-root `.env`.

The test WAVs are git-ignored. Regenerate them from the committed MP3s (see `data/audio/README.md`):

```powershell
ffmpeg -i ..\data\audio\cust_err_pay_502_take_a.mp3 -ar 16000 -ac 1 -c:a pcm_s16le ..\data\audio\cust_err_pay_502_take_a.wav
```

## Spike A: Chirp 3 streaming (`spike_a_chirp3_stream.py`)

API: Speech-to-Text **v2** gRPC `StreamingRecognize`, model `chirp_3`, library `google-cloud-speech==2.41.0`
(`google.cloud.speech_v2.SpeechAsyncClient`). The script streams the WAV in 100 ms chunks at real-time pace.

```powershell
python spike_a_chirp3_stream.py ..\data\audio\cust_err_pay_502_take_a.wav --endpointing supershort
# options: --region us|eu   --lang hi-IN en-IN | auto   --endpointing standard|short|supershort
```

### Results (29 Nov 2026, from the local dev PC over home broadband, take A, 23.8 s Hinglish)

"Phrase lag" = wall-clock time when the result arrived minus the audio position it covers (`result_end_offset`).
It includes the network round trip to the region.

| Region | Languages | Endpointing | Results arrive | Phrase lag | Final after audio end | Error code heard as |
|---|---|---|---|---|---|---|
| us | hi-IN, en-IN | standard | one interim every **~5 s** | 0.85–1.2 s | 1.19 s | `ईआरआर पे 502` |
| us | hi-IN, en-IN | short | one interim every ~5 s | 0.85–1.1 s | 1.00 s | (same pattern) |
| **us** | **hi-IN, en-IN** | **supershort** | **one final per phrase (7 for the clip)** | **0.71–0.89 s** | **0.88 s** | `ERR पे 502` |
| eu | hi-IN, en-IN | supershort | one final per phrase | 0.76–0.92 s | 0.83 s | `ERR 502` (dropped PAY) |
| us | auto | supershort | one final per phrase | 0.75–0.86 s | 0.85 s | `ERR pay 502` |
| asia-south1 | hi-IN | – | **rejected**: `PERMISSION_DENIED … chirp_3 locale hi-IN … no longer generally available in region asia-south1` | | | |

### What we learned

1. **Use `us` with `supershort` endpointing.** With standard endpointing, Chirp 3 streaming only emits an interim result
   about every 5 s, which is useless for a live UI. With `supershort` we get one final per phrase **under 0.9 s** after
   the phrase ends. That is our sub-second STT number. Risk: it may split a sentence when the speaker pauses. That's
   fine for us, because the gateway joins segments anyway.
2. **Hinglish works.** Hindi comes back in Devanagari and English product words in Latin (`Metro Gadget`, `SSL`, `ACR 10156`).
   Each phrase is tagged with one language (mostly `hi-IN`). Normalising to Latin script with Gemini Flash (M2) is needed as planned.
3. **Error codes come back mangled**: `ईआरआर पे 502`, `ERR पे 502`, `ERR 502`, `ERR pay 502`, and `ACR 10156` instead of `ACR-10156`.
   M2 needs (a) Gemini Flash entity extraction that maps these onto the known catalogue (`data/error-codes.md`), and
   (b) optionally STT model adaptation (phrase hints). The supported-languages table lists "model adaptation: yes" for chirp_3 hi-IN.
4. The `us` and `eu` regions are about equally fast from the dev PC. `us` is closer to Gemini/Vertex and Gemini Enterprise (global/us).

## Spike B: Gemini Enterprise streamAssist (`spike_b_stream_assist.py`) + alternatives (`spike_b2_search_answer.py`)

Setup done on 29 Nov 2026: data store `acme-kb` (unstructured, layout chunking 500 tokens, 36/36 docs imported via the
Discovery Engine v1 REST API). It's attached to app `support-copilot`. **That attach step had to be done in the console**: `engines.patch`
returns "Engines with multiple data stores can not remove data stores such that <2 data stores remain linked".

API: Discovery Engine **v1** `assistants.streamAssist`, `google-cloud-discoveryengine==0.20.7`
(`discoveryengine_v1.AssistantServiceAsyncClient.stream_assist`, assistant `default_assistant`).

```powershell
python spike_b_stream_assist.py --data-store acme-kb            # grounded
python spike_b_stream_assist.py --data-store acme-kb --model gemini-2.5-flash
python spike_b2_search_answer.py "some question" --runs 1       # search + answer API timings
```

### Results (question: "checkout failing with ERR_PAY_502 after cert rotation", from the local dev PC)

| API | First text | Done | Grounded on acme-kb? |
|---|---|---|---|
| streamAssist, default | 25–33 s | 34–38 s | **No**: generic answer from model knowledge, 0 citations |
| streamAssist, `toolsSpec.vertexAiSearchSpec` = acme-kb | **19 s** | 30 s | Yes: RB-001, RB-011, SUP-2291, SUP-2317, error-codes |
| streamAssist + acme-kb + `gemini-2.5-flash` | 25 s | 33 s | Yes (`gemini-2.5-flash-lite` → "disabled by default") |
| Answer API (`streamAnswer` on the app), fresh query | 5.1–6.4 s | 8–10 s | Yes, same citations |
| Search API on the **app** (`engines/…/servingConfigs/default_search`), fresh query | – | 4.0–4.9 s | Yes (repeat query cached: 0.5 s) |
| Search API on the **data store** (`dataStores/acme-kb/servingConfigs/default_search`), fresh query, curl | – | **1.40–1.51 s** | Yes, top-2 hits correct for all 5 test questions |

### What we learned
1. streamAssist answers well, with Acme-specific steps and correct citations, but only when you pass `toolsSpec` pointing at the data store.
   Without it the assistant answers from general knowledge.
2. **streamAssist is far too slow for the live path.** The default assistant runs about 20 s of planner/"thinking" steps
   before the first answer text, and a faster model doesn't help. Our M2 target is a fix card within ~2 s of the customer finishing.
3. The fastest grounded option is data-store search (~1.4 s) followed by our own Gemini Flash call to write the fix card from the returned chunks.
