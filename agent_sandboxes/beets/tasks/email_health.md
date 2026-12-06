# Ops Task — Email Health Review + Closeter/DepotChaos + Notifications

**Assigned:** Captain, 2026-12-06
**Keep it simple** — nothing overly complex.

## 1. Closeter → DepotChaos (outreach)
Tie Closeter (port 8087, `scripts/psdepot_order_api.py`) into the DepotChaos DB (`depot_chaos.db`) so outreach reads real accounts. Read-only on the CRM, controlled ingest on writes.

## 2. Email bounce/rejection checking
Check the inbox (`scripts/vendor_comms.py` + `data/email_inbox/`) daily for **rejected/bounced** emails:
- Flag bounce/rejection notices.
- Mark the offending address so non-working addresses can be **removed**.
- Hand removed/bad addresses to **Beets** for re-verification (DNS check etc.).

## 3. Temporal — daily email review
Wire a daily Temporal workflow (localhost:7233) that reviews emails, flags bounces, and appends findings to the **status report**. Durable + retry, not just cron.

## 4. Notifications
For any **actionable incoming email** or issue, notify the Captain via:
- **Telegram** (1611228942)
- **SMS**
- **Email** → info@psdepot.com

## Output
Daily status-report section: bounces flagged, addresses removed, re-verification queue, actionable emails surfaced.
