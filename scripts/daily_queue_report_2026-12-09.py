#!/usr/bin/env python3
"""Daily Queue Email Report - December 9, 2026 (live data @ 06:00 UTC)."""
import smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

SMTP_SERVER = "smtp.hostinger.com"
SMTP_PORT = 587
EMAIL = "miles@myl0nr0s.cloud"
PASSWORD = "Myl0n.R0s"
RECIPIENT = "Antonio.hudnall@gmail.com"

now = datetime.utcnow()
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (06:00 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (06:00 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   31 days, 5h12m
• CPU Load: 1.59 / 1.46 / 1.60  🟢 (was 2.63/1.67/1.47 — eased nicely)
• Memory:   6.1 Gi used / 15 Gi total  🟢
• Available: 9.6 Gi  🟢 (was 9.5 Gi — holding)
• Swap:     5.7 Gi / 29 Gi  🟡 (unchanged)
• Disk:     161G / 193G (84%)  🟡 (was 83% — +1%, ticking up)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,500 tasks  (was 5,450 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-08 08:04 UTC 🟡 (yesterday's run; today's not yet due)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                19,963  (+405 from 19,558)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               39,634  (was 39,186 → +448)
    - sales_contacts:           171  (was 170 → +1)
    - psd_clients:              848  (unchanged)
    - orders:                    49  (was 43 → +6)
    - tickets:                   31  (was 26 → +5)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Vendors +448 (39,186 → 39,634) and leads +405 (19,558 → 19,963) —
     another strong compounding day on the live CRM, consistent with the
     recent run rate.

  2. Load eased meaningfully — 1.59/1.46/1.60 vs yesterday's 2.63/1.67/1.47.
     No sustained strain; memory buffer holding at 9.6 Gi available.

  3. Orders +6 (43 → 49) and tickets +5 (26 → 31) — both Stripe payment and
     support-ticket flows are landing; tickets showing a healthy uptick.

  4. Demo data confirmed fully intact again — 120,966 demo vendors, 23,533
     demo leads, 79,060 demo intelligence records. No synthetic-data loss.

🟡 WATCH
  5. Disk ticked up to 84% (161G/193G) — first +1% move in days. Still
     ~33 Gi free and safe, but the trend bears a look if it keeps climbing.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  8. PENDING_TASKS +50 (5,450 → 5,500) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-08 08:04 UTC.

All core systems operational. Headline: another steady ingestion day
(+448 vendors, +405 leads, +6 orders, +5 tickets) with load easing back
down. Demo data intact, no regressions. The two failed services (certbot
first) and the 84% disk are the only items worth a glance. Standing by.

— Miles 🚀
Autonomous Operations Engine
Performance Supply Depot LLC / AGI Company
"""

msg = MIMEMultipart()
msg['From'] = EMAIL
msg['To'] = RECIPIENT
msg['Subject'] = subject
msg.attach(MIMEText(body, 'plain'))

ctx = ssl.create_default_context()
with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as s:
    s.ehlo()
    s.starttls(context=ctx)
    s.ehlo()
    s.login(EMAIL, PASSWORD)
    s.sendmail(EMAIL, [RECIPIENT], msg.as_string())

print(f"✅ Sent daily queue report to {RECIPIENT}")
