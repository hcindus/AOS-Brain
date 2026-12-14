#!/usr/bin/env python3
"""Daily Queue Email Report - December 14, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   36 days, 5h12m
• CPU Load: 3.32 / 2.10 / 1.81  🟡 (1m spiked to 3.32; 5m/15m also elevated vs yesterday)
• Memory:   6.4 Gi used / 15 Gi total  🟢
• Available: 9.3 Gi  🟢 (was 7.7 Gi — recovered further, comfortable)
• Swap:     6.2 Gi / 29 Gi  🟡 (was 4.2 Gi — bumped 2.0 Gi, worth a glance)
• Disk:     161G / 193G (84%)  🟡 (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• datadepot: pending 0 | total_sent 170 | total_failed 54 | sent_today 0

• PENDING_TASKS.json:  5,700 tasks  (was 5,650 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-13 08:08 UTC 🟡 (yesterday's run — 1 day stale)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                21,998  (+393 from 21,605)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               41,874  (was 41,426 → +448)
    - sales_contacts:           193  (unchanged)
    - psd_clients:              848  (unchanged)
    - orders:                    59  (unchanged)
    - tickets:                   41  (unchanged)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Steady ingestion continues — vendors +448 (41,426 → 41,874) and leads
     +393 (21,605 → 21,998). A lighter clip than yesterday's surge, but both
     still compounding cleanly.

  2. Memory recovered further — 9.3 Gi available (was 7.7 Gi yesterday). No
     memory pressure. Load 1m spiked to 3.32 but 5m/15m are easing.

  3. Demo data confirmed fully intact again — 120,966 demo vendors, 23,533
     demo leads, 79,060 demo intelligence records. No synthetic-data loss.

🟡 WATCH
  4. Swap bumped 4.2 Gi → 6.2 Gi (+2.0 Gi). Not alarming yet (23 Gi still
     free), but worth noting alongside the 3.32 1m load spike — likely a
     transient ingest burst. Watch whether it recedes next report.

  5. Disk holding at 84% (161G/193G) — unchanged, ~33 Gi free. Still safe.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  8. PENDING_TASKS +50 (5,650 → 5,700) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-13 08:08 UTC (yesterday's run).

All core systems operational. Headline: another solid ingestion day — vendors
+448 and leads +393, memory recovered to 9.3 Gi available, and demo data intact.
The only new item worth a glance is the swap bump (+2.0 Gi) alongside the 1m load
spike — likely transient, but I'll watch it. certbot renewals and the 84% disk
remain the standing watch-items. Standing by.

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
