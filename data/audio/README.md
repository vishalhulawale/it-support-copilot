# Test audio

Synthetic customer audio for Spike A, replay mode and latency tests.
Not part of the knowledge base: don't upload this folder to the data store.

All `.wav` files: 16 kHz, mono, PCM16 little-endian (what Speech-to-Text expects).
Converted from the ElevenLabs `.mp3` with:

```
ffmpeg -i in.mp3 -ar 16000 -ac 1 -c:a pcm_s16le out.wav
```

## cust_err_pay_502_take_a / take_b

- Source: ElevenLabs `eleven_v4`, voice "Shubham" (young male, Hindi), 2 takes, 29 Nov 2026
- Scenario: Metro Gadgets (account ACR-10156), checkout failing with ERR_PAY_502 after an SSL cert rotation
- Length: take A 23.8 s, take B 23.4 s

TTS input (Hindi words in Devanagari, English words in Latin script):

> हेलो, हाँ... मैं Metro Gadgets से बोल रहा हूँ। देखिए, हमारा checkout सुबह से fail हो रहा है, screen पे error आ रहा है — E R R PAY 5 0 2. कल रात हमने SSL certificate rotate किया था, उसके बाद से ही payments नहीं हो रहे। हमारा account ID है A C R 1 0 1 5 6. Please जल्दी check कीजिए, customers बहुत complain कर रहे हैं।

Expected Hinglish (Latin script) transcript:

> hello haan main Metro Gadgets se bol raha hoon. dekhiye hamara checkout subah se fail ho raha hai, screen pe error aa raha hai, ERR_PAY_502. kal raat humne SSL certificate rotate kiya tha, uske baad se hi payments nahi ho rahe. hamara account ID hai ACR-10156. please jaldi check kijiye, customers bahut complain kar rahe hain.

Expected entities: errorCodes `[ERR_PAY_502]`, accountIds `[ACR-10156]`.
