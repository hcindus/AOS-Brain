#!/usr/bin/env python3
"""Daily Queue Email Report - December 4, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   26 days, 8h53m
• CPU Load: 1.03 / 1.15 / 1.21  🟢 back to normal (was 3.19/1.86/1.45 earlier)
• Memory:   7.0 Gi used / 15 Gi total  🟢
• Available: 8.6 Gi  🟢 (recovered from 6.4 Gi earlier today)
• Swap:     4.7 Gi / 29 Gi  🟢
• Disk:     160G / 193G (83%)  🟡 flat (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,300 tasks  (unchanged)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-03 12:23 UTC 🟡 (~21h old, still same-day fresh)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                17,877  (unchanged)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               37,583  (was 37,392 → +191)
    - sales_contacts:            90  (was 74 → +16)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    21  (was 17 → +4)
    - calls:                      0
    - new tables: tickets, write_offs, vendor_interactions 🆕

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533
    - datadepot_intelligence_demo:        79,060

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Live CRM keeps growing — vendors +191 (37,392 → 37,583),
     sales_contacts +16 (74 → 90), orders +4 (17 → 21). Steady, healthy
     ingestion continuing across the day.

  2. System load recovered — the 3.19 CPU spike and 6.4 Gi available-memory
     dip observed earlier today have settled back to normal (1.03 load,
     8.6 Gi available). Transient, not sustained.

  3. Demo data confirmed intact again — 120,966 demo vendors, 23,533 demo
     leads, 79,060 demo intelligence records all present. No synthetic-data
     loss.

🟡 WATCH
  4. leads holding at 17,877 (unchanged since 12-02's +891 surge). Still the
     open question: confirm these CA_SOS_V3 leads are landing in LIVE
     intentionally, not via the synthetic feed crossing over.

  5. Disk holding at 83% — flat for 3 days, still safe; watch the trend.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot is the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

All core systems operational. Headline: healthy and growing — the morning CPU
spike was transient (back to normal), live CRM grew again (+191 vendors, +16
contacts, +4 orders), and demo data remains fully intact. The leads-surge
confirmation question and the 2 failed services (certbot first) remain the
items worth a look. Standing by.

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
