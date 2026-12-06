# Ops Task — Email Health Review + Closeter/DepotChaos + Notifications

**Assigned:** Captain, 2026-12-06
**Keep it simple** — nothing overly complex.

## 1. Closeter → DepotChaos (outreach + write-back)
Tie Closeter (port 8087, `scripts/psdepot_order_api.py`) into the DepotChaos DB (`depot_chaos.db`) so outreach reads real accounts. Closeter must ALSO **update the records of his contacts** — write back enrichment/outcome to the contact's record after each interaction.

## 1b. DepotChaos notes — append-only, timestamped, multi-entry
Change the notes model so a contact can hold **more than one note**, each with a **date/time stamp**, that **persist** (append-only). New notes are added without overwriting/losing history.
- Current: single note field (overwritten).
- Target: timestamped note entries that accumulate (full history preserved).

## 2. Email bounce/rejection checking
Check **both inboxes** daily for **rejected/bounced** emails — sales Gmail (`performancesupplydepotsales@gmail.com`) **and** Miles' Hostinger (`miles@myl0nr0s.cloud`), via `scripts/vendor_comms.py` + `data/email_inbox/`:
- Flag bounce/rejection notices.
- Mark the offending address so non-working addresses can be **removed**.
- Hand removed/bad addresses to **Beets** for re-verification (DNS check etc.).

## 2b. Email cleanliness (inbox hygiene)
Keep the email clean as part of daily maintenance: archive processed emails, remove junk/spam, keep the inbox tidy, and don't let it pile up. Bounced addresses removed on the spot.

## 3. Temporal — daily email review
Wire a daily Temporal workflow (localhost:7233) that reviews emails, flags bounces, and appends findings to the **status report**. Durable + retry, not just cron.

## 4. Notifications
For any **actionable incoming email** or issue, notify the Captain via:
- **Telegram** (1611228942)
- **SMS**
- **Email** → info@psdepot.com

## Output
Daily status-report section: bounces flagged, addresses removed, re-verification queue, actionable emails surfaced.
