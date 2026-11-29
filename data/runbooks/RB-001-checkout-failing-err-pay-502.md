# RB-001 – Checkout failing with ERR_PAY_502

Product: Payments Hub · Error codes: ERR_PAY_502 · Last reviewed: 2026-11-12 · Owner: Payments Support
Severity guide: Sev 1 if more than 20 % of checkouts fail, otherwise Sev 2 (see POL-001).

## Symptoms
- Shoppers see "Payment could not be completed. Please try again." at the last checkout step.
- Merchant dashboard → Orders → **Failed payments** fills up with `ERR_PAY_502`.
- Usually affects **all card and netbanking payments** routed through NovaPay at once. UPI via SwiftUPI often still works.
- Often starts right after the merchant (or their bank) **rotated a certificate**.

## Likely causes (most common first)
1. **mTLS client certificate rotated at NovaPay but not updated in Acme** (about 60 % of cases). Merchants on the *Bring your own processor credentials* plan authenticate to NovaPay with their own client certificate. When they rotate it in the NovaPay portal and don't upload the new one to Acme, every handshake fails.
2. **New certificate uploaded without its intermediate CA** (about 20 %). Uploading only the leaf certificate gives `CERT_CHAIN_INCOMPLETE` in Connection health. See RB-011.
3. **Private key doesn't match the uploaded certificate**, e.g. the merchant uploaded the new cert but kept the old key.
4. **NovaPay outage or degraded API** (about 15 %). Connection health is green, but NovaPay returns 5xx. Check status.novapay.example and RB-002.

## Diagnose (2–3 minutes)
1. Ask for the **account ID** (`ACR-xxxxx`) and the time the failures started.
2. Admin console → Accounts → `ACR-xxxxx` → **Payments Hub → Connection health**.
   - `TLS handshake failed: certificate_unknown` or `bad_certificate` → cause 1 or 3.
   - `CERT_CHAIN_INCOMPLETE` or `unknown_ca` → cause 2.
   - All green, but recent errors show `upstream_status=503` → cause 4.
3. Check **Settings → Payments → Processor credentials** → *Certificate valid from*. If it's older than the merchant's rotation date, it's cause 1.
4. Ask: "Did you or your bank rotate or renew any certificate in the last 72 hours?"

## Fix
1. Ask the merchant to download the **full chain PEM** (leaf + intermediate) and the matching private key from the NovaPay portal (NovaPay → Developer → Certificates → Download bundle).
2. Merchant goes to Acme dashboard → **Settings → Payments → Processor credentials → Replace certificate**, uploads the bundle and the key, and clicks **Save**.
3. Click **Test connection**. Expect `200 OK – handshake succeeded`. If it shows `CERT_CHAIN_INCOMPLETE`, the intermediate is missing (RB-011).
4. Ask the merchant to place a ₹1 test order with a card.
5. **Recover failed orders:** Orders → Failed payments → filter `ERR_PAY_502` → **Retry payment link**. This emails shoppers a new pay link. Card authorisations can't be replayed automatically.

## Workaround while fixing
Turn on **Fallback routing → SwiftUPI** (Settings → Payments → Routing). Checkout then shows UPI only, so the merchant keeps taking orders.

## What to tell the customer
- English: "This looks like the payment certificate was renewed on the NovaPay side but not updated in Acme. If you upload the new certificate bundle under Processor credentials, checkout should start working within a minute. Meanwhile I can switch on UPI fallback so you don't lose orders."
- Hinglish: "Lagta hai NovaPay side pe certificate renew hua hai lekin Acme mein update nahi hua. Aap Processor credentials mein naya certificate bundle upload kar dijiye, ek minute mein checkout chalu ho jayega. Tab tak main UPI fallback on kar deta hoon taaki orders miss na ho."

## Escalate when
- Test connection still fails after a correct full-chain upload → Payments on-call (Sev 1 if checkouts are blocked).
- Connection health is green and NovaPay status is OK, but errors continue → Payments on-call with 3 sample order IDs.

## Related
RB-011 Certificate rotation checklist · RB-002 ERR_PAY_504 · Past tickets SUP-2291, SUP-2317, SUP-2240
