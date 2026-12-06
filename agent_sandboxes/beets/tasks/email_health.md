# Ops Task — Email Health Review + Closeter/DepotChaos + Notifications

**Assigned:** Captain, 2026-12-06
**Keep it simple** — nothing overly complex.

## 1. Closeter → DepotChaos (outreach + write-back)
Tie Closeter (port 8087, `scripts/psdepot_order_api.py`) into the DepotChaos DB (`depot_chaos.db`) so outreach reads real accounts. Closeter must ALSO **update the records of his contacts** — write back enrichment/outcome to the contact's record after each interaction.

## 1b. DepotChaos notes — append-only, timestamped, multi-entry
Change the notes model so a contact can hold **more than one note**, each with a **date/time stamp**, that **persist** (append-only). New notes are added without overwriting/losing history.
- Current: single note field (overwritten).
- Target: timestamped note entries that accumulate (full history preserved).

## 2a. Review ALL folders + spam rescue
Review **inbox, spam, and trash** — keep all clean of inbound/spam/trash. Review the **spam folder** to catch mis-sorted email: if a **vendor, customer, or the Captain's** email landed in spam, flag it as **not spam** (rescue it), then take the appropriate action if actionable.

## 2. Email bounce/rejection checking
Check **all inboxes** daily for **rejected/bounced** emails — sales Gmail (`performancesupplydepotsales@gmail.com`), Miles' Hostinger (`miles@myl0nr0s.cloud`), **and Mortimer's email** (`mortimer@myl0nr0s.cloud`), via `scripts/vendor_comms.py` + `data/email_inbox/`:
- Flag bounce/rejection notices.
- Mark the offending address so non-working addresses can be **removed**.
- Hand removed/bad addresses to **Beets** for re-verification (DNS check etc.).

## 2b. Email cleanliness (inbox hygiene) — EMPTY the trash
Keep the email clean as part of daily maintenance: archive processed emails, **remove/empty the trash (actually delete)**, clear junk/spam, keep the inbox tidy, and don't let it pile up. Bounced addresses removed on the spot.
**Key rule:** the work log is the source of *history* — the raw email is NOT the truth. Once logged, the email can be safely deleted/trashed, because the log preserves what happened (sender, subject, action, timestamp).

## 3. Temporal — daily email review
Wire a daily Temporal workflow (localhost:7233) that reviews emails, flags bounces, and appends findings to the **status report**. Durable + retry, not just cron.

## 4. Notifications
For any **actionable incoming email** or issue, notify the Captain via:
- **Telegram** (1611228942)
- **SMS**
- **Email** → info@psdepot.com

## Output
Daily status-report section: bounces flagged, addresses removed, re-verification queue, actionable emails surfaced.

## 6. Actionability split (who can act)
- **Sales Gmail** (`performancesupplydepotsales@gmail.com`) → **CAN be actionable**: existing-customer correspondence, outreach replies, pricing inquiries. (Pricing is normally sent in the 1st/2nd outreach to *new* customers, so a pricing question implies an existing/active thread — respond accordingly.)
- **Website contact request** → fires a **Telegram notice** to the Captain (existing lead-portal path).
- **Miles' personal email** (`miles@myl0nr0s.cloud`) → **not actionable** (blog content only), UNLESS from the Captain.

## 6b. Miles' email review → blog content (not actionable)
Review Miles' personal email (`miles@myl0nr0s.cloud`) for **opportunities, ideas, and content** for the blog schedule — NOT for action. Rule: Miles' emails are **not actionable** UNLESS they come from the Captain on Miles' personal email (those are the only actionable ones). Everything else is mined for blog material only.

## 7. Blog schedule → Temporal + Marketing Team
Wire the blog schedule into Temporal (durable) and hand content ideas to the **Marketing Team**. Blog content sourced from Miles' email review feeds the schedule.

## 5. Work log (persistent record)
Keep a running log of every email-maintenance action so we can look back at what happened even when the actual email is gone. Each entry: timestamp, inbox, sender, subject (or summary), action (flagged / removed / archived / replied / re-queued). Append-only; never overwrite. Store at `data/email_health_log.jsonl` (or `data/email_inbox/` log).
