# SUP-2302 – High UPI failure rate (ERR_PAY_UPI_408)

- **Customer:** Kirana Mart Online
- **Account ID:** ACR-11730 (Growth plan)
- **Product:** Payments Hub (SwiftUPI)
- **Error codes:** ERR_PAY_UPI_408
- **Severity:** Sev 3
- **Opened:** 2026-10-27 18:30 IST via phone · **Resolved:** 2026-10-27 18:50 IST
- **Engineer:** Rohit Verma · **Runbooks used:** RB-004
- **Status:** Resolved

## Customer report
> "UPI payments bahut fail ho rahe hain, ERR_PAY_UPI_408. Customers bolte hain ki app mein request aayi hi nahi ya late aayi."
> (Neha Gupta, Tech Lead)

## Steps tried
1. `ERR_PAY_UPI_408` rate over 24 h: 27 % of UPI attempts (normal is under 8 %).
2. Settings: collect expiry had been set to **3 minutes** during a checkout experiment.
3. Only the *Collect* method was enabled; Intent and QR were off.

## Root cause
A short collect expiry combined with collect-only UPI, during a period of slow PSP notifications.

## Resolution
1. Set the collect expiry back to 5 minutes.
2. Enabled **UPI Intent** (mobile) and **UPI QR** (desktop).
3. Next day: UPI failure rate 6 %.

## Commitments made to the customer
- None.
