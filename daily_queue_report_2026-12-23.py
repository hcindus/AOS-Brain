#!/usr/bin/env python3
"""Daily Queue Email Report - December 23, 2026 (live data @ 09:42 UTC)."""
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
• Uptime:   45 days, 8h54m
• CPU Load: 1.74 / 1.72 / 1.69  🟡 (down slightly from 1.77/1.82/1.99 on 12-21)
• Memory:   7.4 Gi used / 15 Gi total  🟢 (down from 8.5 Gi)
• Available: 8.2 Gi  🟢 (up from 7.1 Gi — pressure eased)
• Swap:     5.8 Gi / 29 Gi  🟡 (up from 4.8 Gi — creeping)
• Disk:     161G / 193G (84%)  🟡 (flat vs 84%)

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

• PENDING_TASKS.json:  6,200 tasks  (was 6,100 on 12-21 → +100)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-23 08:08 UTC  🟢 FRESH (ran today)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                25,418  (was 24,691 on 12-21 → +727)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               46,097  (was 45,201 → +896)
    - sales_contacts:           198  (unchanged)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    61
    - tickets:                   45
    - suppliers:                 18

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion stayed strong over the 2-day gap since 12-21: leads +727
     (24,691 → 25,418) and vendors +896 (45,201 → 46,097).

  2. Memory recovered — 8.5 Gi → 7.4 Gi used (8.2 Gi available), and load
     settled slightly to 1.74/1.72/1.69 after the 12-21 uptick.

  3. PENDING_TASKS refresher ran again today (lastUpdated 12-23 08:08 UTC),
     +100 → 6,200. Still mock CA_SOS data — do not send.

  4. No new failed services; only the two standing watch items remain.

🟡 STANDING (unchanged)
  5. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. Disk at 84% (161G/193G). Flat this cycle — watch any large
     ingestion/export.

  8. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle.

  9. Swap crept up again 4.8 Gi → 5.8 Gi — worth a glance if it keeps
     climbing.

All core systems operational. Headline: ingestion continued strong (leads
+727, vendors +896) and memory recovered to 7.4 Gi (8.2 Gi available) with
load easing. The standing watch flags are unchanged (certbot +
dailyaidecheck failed services, failed_emails backlog, disk 84%, idle email
queue), and swap ticked up to 5.8 Gi. Standing by.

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
