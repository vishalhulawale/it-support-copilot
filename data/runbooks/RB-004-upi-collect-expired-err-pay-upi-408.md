# RB-004 – UPI collect request expired (ERR_PAY_UPI_408)

Product: Payments Hub (SwiftUPI) · Error codes: ERR_PAY_UPI_408 · Last reviewed: 2026-10-03 · Owner: Payments Support

## Symptoms
Shoppers choose UPI, enter their VPA, and the order fails after 5 minutes with `ERR_PAY_UPI_408`.

## Likely causes
1. The shopper didn't approve the collect request in their UPI app in time (most cases; normal behaviour).
2. The UPI app's notification never arrived (PSP-side delay). Spikes during bank maintenance.
3. The merchant set the collect expiry too short (Settings → Payments → UPI → *Collect expiry*; the minimum allowed is 3 min, the default 5 min).

## Diagnose
- Rate of `ERR_PAY_UPI_408` over the last 24 h. Normal is under 8 % of UPI attempts. Above 20 % suggests cause 2 or 3.
- Check the collect expiry setting.

## Fix
- Set the collect expiry back to the default 5 minutes.
- Enable **UPI Intent / QR** (Settings → Payments → UPI → Methods). Intent and QR flows don't depend on push notifications and fail far less.

## What to tell the customer
- English: "A UPI collect request expires after 5 minutes if the shopper doesn't approve it in their app. I'd suggest also turning on UPI QR and Intent. They fail much less often."
- Hinglish: "UPI collect request 5 minute mein expire ho jaati hai agar customer app mein approve na kare. Main suggest karunga ki aap UPI QR aur Intent bhi on kar dein, usme failure kaafi kam hota hai."

## Related
RB-002 · SUP-2302
