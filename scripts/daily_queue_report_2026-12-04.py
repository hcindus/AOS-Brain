#!/usr/bin/env python3
"""Daily Queue Email Report - December 4, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   26 days, 5h12m
• CPU Load: 3.19 / 1.86 / 1.45  🟡 up from 2.50/1.80/1.56 on 12-02
• Memory:   9.2 Gi used / 15 Gi total  🟢
• Available: 6.4 Gi  🟢 (down from 8.1 Gi, still comfortable)
• Swap:     4.1 Gi / 29 Gi  🟢
• Disk:     160G / 193G (83%)  🟡 flat (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,300 tasks  (+100 from 5,200)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-03 12:23 UTC 🟢 (fresh, was 2-days stale)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                17,877  (was 16,986 on 12-02 → +891)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               37,392  (was 36,699 → +693)
    - sales_contacts:            74  (was 37 → +37)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    17  (was 7 → +10)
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
  1. Demo vendors RESOLVED — the 120,966 synthetic demo vendors reported as
     "dropped out" on 12-02 were NOT lost. They live at
     DepotChaos/depot_chaos_demo.db (capital-D "DepotChaos"), not
     data/depot_chaos/. The prior "empty" flag was a path mix-up. Synthetic
     demo data is fully intact across all three demo stores. ✅

  2. Live CRM grew again — vendors +693 (36,699 → 37,392), sales_contacts +37
     (37 → 74), orders +10 (7 → 17). Steady, healthy ingestion.

  3. New CRM tables appeared (tickets, write_offs, vendor_interactions) —
     signal of an active AR/ticketing workflow expansion.

🟡 WATCH
  4. leads +891 (16,986 → 17,877), continuing the CA_SOS_V3 surge first flagged
     on 12-02. Same open question: confirm these are landing in LIVE
     intentionally and not via the synthetic feed crossing over.

  5. CPU load ticked up (3.19 vs 2.50) and available memory down (6.4 vs 8.1 Gi)
     — still in range, but trending the wrong direction since 12-02.

  6. Disk holding at 83% — flat for 2 days, still safe; watch trend.

  7. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot is the priority: renew before certs lapse.

🟢 NOTE
  8. Email queue unchanged — 148 synthetic, no new sends. Sender path working
     but idle; nothing queued to push.

All core systems operational. Headline: healthy and growing — demo vendors
confirmed intact (prior "loss" was a path mix-up), live CRM grew again (+693
vendors, +37 contacts, +10 orders), and a new AR/ticketing schema is emerging.
The leads surge (+891, CA_SOS_V3) and the 2 failed services remain the items
worth a quick look. Standing by.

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
