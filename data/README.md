# Seed data – Acme Retail Cloud (fictional)

Knowledge base for the Gemini Enterprise data store `acme-kb`. All companies, people and IDs are fictional.

**Acme Retail Cloud** is a SaaS e-commerce platform for Indian retailers: Storefront, Checkout, Payments Hub, Identity (SSO), Public API, Webhooks, Inventory Sync and Deploy Console. Its payment processors are the fictional **NovaPay** (cards, netbanking) and **SwiftUPI** (UPI).

| Folder | Contents |
|---|---|
| `error-codes.md` | Catalogue of every error code, what it means, and which runbook fixes it |
| `runbooks/` | `RB-001` … `RB-015` troubleshooting runbooks, plus `POL-001` severity and escalation policy |
| `tickets/` | `SUP-xxxx` resolved past tickets: customer quotes (some in Hinglish), steps tried, resolution, commitments |

**ID formats** (the gateway highlights these in the transcript):
- Account ID: `ACR-` + 5 digits, e.g. `ACR-10482`
- Ticket ID: `SUP-` + 4 digits, e.g. `SUP-2291`
- Error codes: `ERR_PAY_502`, `AUTH_401_SSO`, `RATE_429`, … (see `error-codes.md`)

**Main demo path:** `ERR_PAY_502` after a certificate rotation → `RB-001`, `RB-011`, tickets `SUP-2291`, `SUP-2317` (same cause) and `SUP-2240` (looks the same, different cause).

**Upload:** see `docs/setup.md` §6. Markdown is uploaded as `.txt` because the data store doesn't index `.md`. `README.md` is not uploaded.
