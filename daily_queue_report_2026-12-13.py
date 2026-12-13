#!/usr/bin/env python3
"""Daily Queue Email Report - December 13, 2026 (live data @ 09:41 UTC)."""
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

════════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════════
• Uptime:   35 days, 8h53m
• CPU Load: 1.35 / 1.55 / 1.51  🟢 (down from 1.85/2.13/1.77 on 12-12)
• Memory:   6.7 Gi used / 15 Gi total  🟢 (recovered from 10 Gi on 12-12)
• Available: 8.9 Gi  🟢 (up from 4.9 Gi — pressure eased)
• Swap:     4.2 Gi / 29 Gi  🟡 (up from 1.8 Gi — ticked back up)
• Disk:     161G / 193G (84%)  🟡 (flat vs 84%)

════════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send — confirm re-label intent)

• datadepot/queue:
    - pending_emails.json:   0 (drained)
    - followup_queue:      100
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  5,700 tasks  (was 5,650 on 12-12 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-13 08:08 UTC  🟢 FRESH (ran today)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                21,605  (was 21,213 on 12-12 → +392)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               41,617  (was 41,169 → +448)
    - sales_contacts:           193  (was 192 → +1)
    - psd_clients:              848
    - psd_client_products:    1,542

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. Memory recovered — 10 Gi → 6.7 Gi used (8.9 Gi available). Last
     cycle's mild reversal has cleared.

  2. Live leads +392 (21,213 → 21,605) and vendors +448
     (41,169 → 41,617) — ingestion still climbing steadily.

  3. sales_contacts +1 (192 → 193), continuing the post-11-22 climb.

  4. Load back down to 1.35/1.55/1.51 after yesterday's 1.85/2.13 spike.

  5. PENDING_TASKS refresher ran again today (lastUpdated 12-13 08:08 UTC),
     +50 → 5,700. Still mock CA_SOS data — do not send.

🟡 STANDING (unchanged)
  6. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  7. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  8. Disk at 84% (161G/193G). Flat this cycle — watch any large
     ingestion/export.

  9. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle.

  10. Swap ticked back up 1.8 Gi → 4.2 Gi — worth a glance if it keeps
      climbing.

All core systems operational. Headline: continued strong ingestion (leads
+392, vendors +448) and memory fully recovered to 6.7 Gi (8.9 Gi available).
Load settled back down. The standing watch flags are unchanged (certbot +
dailyaidecheck failed services, failed_emails backlog, disk 84%, idle email
queue), and swap ticked back up to 4.2 Gi. Standing by.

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
