#!/usr/bin/env python3
"""Daily Queue Email Report - December 9, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   31 days, 8h53m
• CPU Load: 1.57 / 2.18 / 2.07  🟡 (5/15-min up from 1.39/1.29 on 12-05; 1-min eased)
• Memory:   11 Gi used / 15 Gi total  🔴 (up from 7.3 Gi — see Action #1)
• Available: 4.0 Gi  🔴 (down from 8.3 Gi on 12-05)
• Swap:     1.5 Gi / 29 Gi  🟢 (down from 4.8 Gi — improved)
• Disk:     161G / 193G (84%)  🟡 (up 1% from 83%)

════════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send — confirm re-label intent)

• datadepot/queue:
    - pending_emails.json:   0 (drained)
    - followup_queue:      100
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  5,500 tasks  (was 5,350 on 12-05 → +150)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-08 08:04 UTC  🟢 FRESH

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                19,963  (was 18,307 on 12-05 → +1,656)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               39,825  (was 38,032 → +1,793)
    - sales_contacts:           171  (was 157 → +14)
    - psd_clients:              848
    - psd_client_products:    1,542

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🔴 WATCH
  1. Memory pressure rose sharply: 7.3 Gi → 11 Gi used (only 4.0 Gi
     available). Swap dropped in parallel (4.8 Gi → 1.5 Gi), so a job
     likely released swap back into RAM overnight. Load is steady, but
     worth identifying the resident consumer if this holds through the
     day — a prolonged 11 Gi footprint leaves thin headroom.

🟢 TRENDING WELL
  2. Live leads +1,656 (18,307 → 19,963) and vendors +1,793
     (38,032 → 39,825) — ingestion still climbing steadily.

  3. sales_contacts +14 (157 → 171), continuing the post-11-22 climb.

  4. PENDING_TASKS refresher ran again (lastUpdated 12-08 08:04 UTC),
     +150. Still mock CA_SOS data — do not send.

  5. Swap eased 4.8 Gi → 1.5 Gi. Good recovery signal.

🟡 STANDING
  6. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  7. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  8. Disk at 84% (161G/193G). Creeping up 1% per few days — watch any
     large ingestion/export.

  9. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle.

All core systems operational. Headline: strong continued ingestion (leads
+1,656, vendors +1,793), swap recovered — but memory usage jumped to
11 Gi (4.0 Gi available), the one item to keep an eye on today. Standing
watch flags unchanged (certbot + dailyaidecheck failed services,
failed_emails backlog, disk 84%). Standing by.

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
