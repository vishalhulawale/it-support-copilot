# POL-001 – Severity and escalation policy

Last reviewed: 2026-09-30 · Owner: Head of Support

## Severity levels

| Severity | Definition | Examples | First response | Update cadence |
|---|---|---|---|---|
| Sev 1 – Critical | Revenue stopped or most shoppers blocked; no workaround | >20 % of checkouts failing (ERR_PAY_502 / ERR_PAY_504), storefront down, all admins locked out | 15 min | every 30 min |
| Sev 2 – High | Major feature broken, workaround exists | One payment method down with fallback, SSO broken but password login works, webhooks failing | 1 h | every 2 h |
| Sev 3 – Medium | Partial impact, few users | Single SKU sync errors, occasional RATE_429 | 8 business h | daily |
| Sev 4 – Low | Question or cosmetic | How-to, docs, feature request | 2 business days | on change |

## Escalation
- **Sev 1:** page the on-call engineer for the product (Payments, Identity, Platform) via the incident channel `#inc-live`. The support engineer stays incident commander until handover.
- **Sev 2:** post in the product team's support channel; escalate to on-call if there's no progress in 2 h.
- **Processor incidents** (NovaPay, SwiftUPI): Payments on-call opens a case with the processor. Support never contacts the processor directly.
- **Security** (suspected account takeover, leaked API key): Sev 1 regardless of impact. Revoke first, investigate second.

## Commitments we may make to customers
- RCA (root-cause analysis) for Sev 1 within **3 business days**; for Sev 2 on request within 5 business days.
- **Never promise** refunds, credits, SLA payouts or release dates on a call. Say "I'll check with the team and confirm in writing". Credits need approval from the Account Manager.
- Record every commitment in the ticket's **Commitments** section.

## Ticket hygiene
Every ticket must have: customer name, account ID, error codes, severity, steps tried, resolution, commitments, and a link to the runbook used.
