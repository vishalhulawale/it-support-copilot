# RB-012 – Custom domain certificate expired (CERT_EXPIRED_495)

Product: Storefront · Error codes: CERT_EXPIRED_495, CERT_CHAIN_INCOMPLETE · Last reviewed: 2026-09-12 · Owner: Platform Support
Severity guide: Sev 1 (shoppers can't reach the store).

## Symptoms
- Shoppers see "Your connection is not private" (NET::ERR_CERT_DATE_INVALID) on `shop.merchant.example`.
- Storefront logs show `CERT_EXPIRED_495`; traffic drops sharply.

## Two kinds of custom domain
1. **Managed certificate** (default): Acme issues and renews automatically. Renewal fails if the merchant changed DNS so the domain no longer points at Acme (`CNAME shops.acmeretail.example`), or added a CAA record that doesn't allow our CA.
2. **Bring-your-own (BYO) certificate**: the merchant uploads it. We send expiry emails 30/14/3 days ahead, but it's the merchant's job to renew.

## Diagnose
1. Settings → Domains → domain → **Certificate status** (Managed: `renewal_failed: dns_mismatch` / `caa_blocked`; BYO: `expired on <date>`).
2. Check DNS: `nslookup -type=CNAME shop.merchant.example`, and `nslookup -type=CAA merchant.example`.

## Fix
- Managed + `dns_mismatch`: restore the CNAME, then click **Retry issuance**. Usually live within 10 min.
- Managed + `caa_blocked`: add `0 issue "pki.goog"` to the CAA record, then Retry issuance.
- BYO: upload the renewed full-chain cert + key (see RB-011 for the full-chain check). Or **switch to Managed** to avoid a repeat.
- **Fast workaround:** the store is always reachable at `merchant.acmeretail.example`. Share it on social or WhatsApp while fixing.

## What to tell the customer
- Hinglish: "Aapke domain ka certificate kal expire ho gaya, isliye browser warning aa rahi hai. Main suggest karunga Managed certificate pe switch kar lijiye, wo automatically renew hota hai. Tab tak aapka store merchant.acmeretail.example pe chal raha hai."

## Related
RB-011 · SUP-2249
