#!/usr/bin/env python3
"""Daily Queue Email Report - December 21, 2026 (live data @ 09:42 UTC)."""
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
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (09:42 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (09:42 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════════
• Uptime:   43 days, 8h54m
• CPU Load: 1.77 / 1.82 / 1.99  🟡 (up from 1.35/1.55/1.51 on 12-13)
• Memory:   8.5 Gi used / 15 Gi total  🟡 (up from 6.7 Gi)
• Available: 7.1 Gi  🟡 (down from 8.9 Gi — mild pressure returning)
• Swap:     4.8 Gi / 29 Gi  🟡 (up from 4.2 Gi — creeping)
• Disk:     160G / 193G (83%)  🟡 (flat vs 84%)

════════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send — confirm re-label intent)

• datadepot/queue:
    - pending_emails.json:   0 (drained)
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  6,100 tasks  (was 5,700 on 12-13 → +400)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-21 08:08 UTC  🟢 FRESH (ran today)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                24,691  (was 21,605 on 12-13 → +3,086)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               45,201  (was 41,617 → +3,584)
    - sales_contacts:           198  (was 193 → +5)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    61
    - tickets:                   45
    - suppliers:                 18

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. Strong ingestion continued over the 8-day gap since 12-13: leads
     +3,086 (21,605 → 24,691) and vendors +3,584 (41,617 → 45,201).

  2. sales_contacts +5 (193 → 198), continuing the steady climb.

  3. PENDING_TASKS refresher ran again today (lastUpdated 12-21 08:08 UTC),
     +400 → 6,100. Still mock CA_SOS data — do not send.

  4. No new failed services; only the two standing watch items remain.

🟡 STANDING (unchanged)
  5. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. Disk at 83% (160G/193G). Flat this cycle — watch any large
     ingestion/export.

  8. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle.

  9. Memory ticked back up to 8.5 Gi (7.1 Gi available) and swap to 4.8 Gi,
     with load at 1.77/1.82/1.99 — mild pressure returning after the 12-13
     relief. Worth a glance if it keeps climbing.

All core systems operational. Headline: ingestion stayed strong over the gap
(leads +3,086, vendors +3,584, sales_contacts +5). The standing watch flags
are unchanged (certbot + dailyaidecheck failed services, failed_emails
backlog, disk 83%, idle email queue), and memory/swap ticked back up with
load around 1.8 — mild, but watch it. Standing by.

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
    s.sendmail(EMAIL, RECIPIENT, msg.as_string())

print("SENT to", RECIPIENT, "|", subject)
