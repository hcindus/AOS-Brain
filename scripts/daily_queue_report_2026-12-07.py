#!/usr/bin/env python3
"""Daily Queue Email Report - December 7, 2026 (live data @ 09:41 UTC)."""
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
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (09:41 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (09:41 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   29 days, 8h53m
• CPU Load: 2.06 / 1.71 / 1.60  🟡 (was 2.22/1.37/1.26)
• Memory:   7.7 Gi used / 15 Gi total  🟢
• Available: 7.9 Gi  🟡 (was 8.9 Gi)
• Swap:     5.4 Gi / 29 Gi  🟡 (was 5.3 Gi)
• Disk:     160G / 193G (83%)  🟡 flat (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,450 tasks  (+100 from 5,350)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-07 08:04 UTC 🟢 refreshed! (was 12-06 08:03 — feed running daily)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                19,145  (+410 from 18,735)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               38,928  (was 38,289 → +639)
    - sales_contacts:           170  (was 165 → +5)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    40  (was 39 → +1)
    - tickets:                   26  (was 24 → +2)
    - write_offs:                 4
    - vendor_interactions:        0

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Vendors jumped +639 (38,289 → 38,928) — the strongest single-day
     vendor ingestion in the recent run. Leads +410, sales contacts +5.
     The live CRM keeps compounding at an accelerating clip.

  2. Mock scraper feed is now running daily — PENDING_TASKS refreshed to
     12-07 08:04 UTC (+100 tasks). The earlier ~2-day stall has fully
     resolved and the feed is back to a steady cadence.

  3. Demo data confirmed fully intact again — 120,966 demo vendors, 23,533
     demo leads, 79,060 demo intelligence records. No synthetic-data loss.

  4. Load average settled at 2.06/1.71/1.60, no sustained strain.

🟡 WATCH
  5. Orders +1 (39 → 40), tickets +2 — the Stripe payment flow continues
     to land, just a slower day than yesterday's +18 burst.

  6. Memory available dipped slightly to 7.9 Gi (from 8.9 Gi) — still
     healthy with 24 Gi free swap, but note the buffer is tightening.

  7. Disk holding at 83% — flat for days, still safe; watch the trend.

  8. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  9. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

All core systems operational. Headline: a strong vendor-ingestion day
(+639 vendors, the best single-day gain in the recent run) plus leads +410
and contacts +5. The mock scraper feed is back on a daily cadence and all
demo data is intact. The two failed services (certbot first), the slightly
tightened memory buffer, and flat 83% disk are the only items worth a
glance. Standing by.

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
