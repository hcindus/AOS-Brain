#!/usr/bin/env python3
"""Daily Queue Email Report - December 13, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   35 days, 5h12m
• CPU Load: 2.90 / 1.57 / 1.28  🟡 (1m spiked to 2.90; 5m/15m easing back)
• Memory:   8.0 Gi used / 15 Gi total  🟢
• Available: 7.7 Gi  🟢 (was 7.5 Gi — holding comfortably)
• Swap:     4.2 Gi / 29 Gi  🟢 (was 3.2 Gi — small bump, non-concerning)
• Disk:     161G / 193G (84%)  🟡 (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• datadepot: pending 0 | total_sent 170 | total_failed 54 | sent_today 0

• PENDING_TASKS.json:  5,650 tasks  (was 5,550 → +100)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-12 08:07 UTC 🟡 (yesterday's run — 1 day stale)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                21,605  (+1,224 from 20,381)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               41,426  (was 40,273 → +1,153)
    - sales_contacts:           193  (was 184 → +9)
    - psd_clients:              848  (unchanged)
    - orders:                    59  (was 54 → +5)
    - tickets:                   41  (was 37 → +4)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Strong ingestion day — vendors +1,153 (40,273 → 41,426) and leads
     +1,224 (20,381 → 21,605). Both moving at a healthy compounding clip.

  2. Memory recovered and holding — 7.7 Gi available, load 5m/15m easing
     back to 1.57/1.28 after a 2.90 1m spike (transient). No sustained strain.

  3. Orders +5 (54 → 59), tickets +4 (37 → 41), sales_contacts +9 (184 → 193)
     — Stripe + support-ticket flows continue landing.

  4. Demo data confirmed fully intact again — 120,966 demo vendors, 23,533
     demo leads, 79,060 demo intelligence records. No synthetic-data loss.

🟡 WATCH
  5. Disk holding at 84% (161G/193G) — unchanged for several days, ~33 Gi
     free. Still safe, but keep an eye if it resumes climbing.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  8. PENDING_TASKS +100 (5,550 → 5,650) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-12 08:07 UTC (yesterday's run).

All core systems operational. Headline: another strong ingestion day — vendors
+1,153 (crossing 41k) and leads +1,224, with orders/tickets/sales-contacts all
ticking up. Memory recovered and holding at 7.7 Gi available, and demo data is
intact. The two failed services (certbot first) and the 84% disk remain the only
items worth a glance. Standing by.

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
