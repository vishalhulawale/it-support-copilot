# Code-switching test (Hindi–English / Hinglish)

Answers reviewer ask #2: **does the copilot handle Hindi–English code-switching?**
15 short support utterances: Hindi-heavy, English-heavy and balanced, each with an error code or
account ID read the loose way customers say them ("pay wala five zero two").

## 1. Record (about 10 minutes)
- Quiet room, laptop mic or headset, normal speaking speed, as if you're the customer on a call.
- Windows **Sound Recorder** app: one recording per line, then rename to `cs01.m4a` … `cs15.m4a`
  and put them in `eval/codeswitch/recordings/`.
- Read the **Say** column exactly. Spell out letters ("E R R", "A C R") and digits one by one
  ("five zero two") as written. That is what makes the test hard and realistic.

| ID | Say |
|---|---|
| cs01 | Hello, main Kirana Mart se bol raha hoon. Hamare UPI payments fail ho rahe hain, error aa raha hai E R R pay U P I four zero eight. |
| cs02 | Hamara account ID hai A C R one two zero five one, please jaldi check kijiye. |
| cs03 | Login nahi ho raha SSO se, Okta pe error dikha raha hai auth four zero one SSO. |
| cs04 | Since this morning our API calls are failing with rate four two nine, matlab too many requests aa raha hai. |
| cs05 | Checkout pe pay wala five zero two error aa raha hai, sab customers ka order fail ho raha hai. |
| cs06 | Webhooks ka signature reject ho raha hai, W H sig four zero one, kal humne secret rotate kiya tha. |
| cs07 | Our custom domain certificate expire ho gaya lagta hai, browser mein cert expired four nine five dikha raha hai. |
| cs08 | Storefront bahut slow hai, reports export karte waqt D B timeout five zero zero three aata hai. |
| cs09 | Inventory sync mein I N V sync four two two error aa raha hai, kuch SKUs ki quantity galat hai. |
| cs10 | Ek customer ko do baar charge ho gaya, log mein pay four zero nine dikh raha hai, account A C R one three five nine one. |
| cs11 | Admin user lock ho gaya hai, auth four two three locked aa raha hai, password reset bhi kaam nahi kar raha. |
| cs12 | We deployed the new release and got deploy error health check, ab automatically rollback ho gaya hai. |
| cs13 | Payment provider timeout de raha hai, pay five zero four aa raha hai, NovaPay ka status page bhi dekh liya. |
| cs14 | Shayad API key sandbox wali thi, live mein auth four zero one API key aa raha hai. |
| cs15 | Thank you, problem solve ho gaya, ab orders aa rahe hain. Account A C R one zero nine three seven ka ticket close kar dijiye. |

Expected transcripts and entities are in `utterances.json`.

## 2. Convert and run
```
gateway\.venv\Scripts\python eval\codeswitch\convert.py
gateway\.venv\Scripts\python eval\codeswitch\run_codeswitch.py
```
The gateway must be running. Output: `eval/results/codeswitch.md` (table for the video) and `.json`.

## What is measured
- **WER** on the copilot's Latin-script Hinglish text (what the panel shows), after normalisation:
  codes as one token, lower case, no punctuation, common transliteration variants folded
  (`scoring.py`). Raw Chirp output is partly Devanagari, so it can't be compared word for word.
- **Exact match** of error codes and account IDs, the part an engineer actually acts on.
- **Chirp language tags** per final result (`hi-IN` / `en-IN`), to show the code-switching.
