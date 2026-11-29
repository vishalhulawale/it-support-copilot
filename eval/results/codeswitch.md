## Code-switching (Hindi–English) – 2026-11-29 22:03

Pipeline: Chirp 3 streaming (`hi-IN` + `en-IN`, us) → Gemini normalises to Latin-script Hinglish and extracts entities. WER after normalisation (codes as one token, lower-case, no punctuation, common transliteration variants folded; see `eval/codeswitch/scoring.py`).

| Metric | Value |
|---|---|
| Utterances | 15 (skipped: none) |
| **WER (Latin-script Hinglish, after normalisation)** | **2.7%** |
| WER – balanced | 4.3% |
| WER – english-heavy | 2.2% |
| WER – hindi-heavy | 1.9% |
| **Error-code exact match** | **13/13** |
| **Account-ID exact match** | **3/3** |
| False entities on utterances without codes | 0 |

| ID | Mix | WER | Code | Acct | Chirp language tags | Copilot text |
|---|---|---|---|---|---|---|
| cs01 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×3 | Hello, main Kirana Mart se bol raha hoon. hamare UPI payments fail ho rahe hain. Error aa  |
| cs02 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×1, en-IN×1 | Hamara account id hai ACR12051. Please jaldi check kijiye. |
| cs03 | balanced | 8% | ✓ | ✓ | hi-IN×3 | login nahi ho raha. SSO se Okta pay error dikha raha hai auth 401 SSO. |
| cs04 | english-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×1 | Since this morning, our API calls are failing with rate 429. Matlab too many requests aa r |
| cs05 | hindi-heavy | 12% | ✓ | ✓ | hi-IN×2 | Checkout par pay wala 502 error aa raha hai. sab customers ka order fail ho raha hai. |
| cs06 | balanced | 0% | ✓ | ✓ | hi-IN×2, ×1 | webhooks ka signature reject ho raha hai WH_SIG_401 kal humne secret rotate kiya tha. |
| cs07 | english-heavy | 7% | ✓ | ✓ | hi-IN×2 | aur custom domain certificate expire ho gaya lagta hai. Browser mein cert expired 495 dikh |
| cs08 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×2 | Storefront bahut slow hai. Reports export karte waqt DB timeout 5003 aata hai. |
| cs09 | balanced | 7% | ✓ | ✓ | hi-IN×2 | Inventory sync mein INV sync 422 error aa raha hai. Kuch SKU ki quantity galat hai. |
| cs10 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×2, en-IN×1 | Ek customer ko do baar charge ho gaya. Log mein pay 409 dikh raha hai. account ACR 13591 |
| cs11 | balanced | 0% | ✓ | ✓ | hi-IN×3 | admin user lock ho gaya hai. Auth 423 locked aa raha hai. Password reset bhi kaam nahi kar |
| cs12 | english-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×1 | We deployed the new release and got deploy error health check. Ab automatically roll back  |
| cs13 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×3 | Payment provider timeout de raha hai. Pay 504 aa raha hai. Nova Pay ka status page bhi dek |
| cs14 | balanced | 8% | ✓ | ✓ | hi-IN×2 | shayad API ki sandbox wali thi. Live mein auth 401 API key aa raha hai. |
| cs15 | hindi-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×3 | Thank you. Problem solve ho gaya. Ab orders aa rahe hain. Account ACR 10937 ka ticket clos |
