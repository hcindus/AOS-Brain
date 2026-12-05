#!/usr/bin/env python3
"""Daily Queue Email Report - December 5, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   27 days, 8h53m
• CPU Load: 1.94 / 1.39 / 1.29  🟡 (1-min up from 1.59 on 12-03; 5/15-min steady)
• Memory:   7.3 Gi used / 15 Gi total  🟢 (down from 9.6 Gi — eased)
• Available: 8.3 Gi  🟢 (up from 6.0 Gi)
• Swap:     4.8 Gi / 29 Gi  🟡 (up from 3.3 Gi)
• Disk:     160G / 193G (83%)  🟡 (unchanged %; +1G absolute)

════════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send — confirm re-label intent)

• datadepot queue:
    - pending_emails.json:   0 (drained)
    - followup_queue:      100
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  5,350 tasks  (was 5,200 on 12-03 → +150)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-04 12:24 UTC  🟢 FRESH (refresher running daily)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split (active since 11-22 18:58 UTC)
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                18,307  (was 17,437 on 12-03 → +870)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               38,032  (was 37,147 → +885)
    - sales_contacts:           157  (was 41 → +116)  🚀 big jump
    - psd_clients:              848
    - psd_client_products:    1,542

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. sales_contacts jumped +116 (41 → 157) — a nearly 4x jump in two days.
     Real enrichment/capture is clearly firing; worth a quick sanity check
     that these are unique, deduped records.

  2. Live leads +870 (17,437 → 18,307) and vendors +885 (37,147 →
     38,032) — steady, healthy ingestion continuing since 11-29.

  3. PENDING_TASKS refresher ran again (lastUpdated 12-04 12:24 UTC).
     Fresh and growing (+150). Still mock CA_SOS data — do not send.

  4. Memory eased: 9.6 Gi → 7.3 Gi used (8.3 Gi available). Good.

🟡 WATCH
  5. Swap ticked up 3.3 Gi → 4.8 Gi. Not alarming, but combined with the
     1-min CPU spike (1.94) it suggests a burst job ran overnight. No
     sustained elevation in 5/15-min load.

  6. Disk holding at 83% (160G/193G). Same as 12-03. Watch the trend —
     any large ingestion/export could push it faster.

  7. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  8. 2 services still FAILED (unchanged, multi-week) — certbot (SSL
     renewals) + dailyaidecheck. certbot remains the priority: renew
     before certs lapse.

🟢 NOTE
  9. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle — nothing queued to push.

All core systems operational. Headline: another strong day — sales_contacts
surged +116 (41 → 157), live leads (+870) and vendors (+885) kept climbing
on real ingestion, and memory pressure eased. Standing items are routine
watch flags (certbot + dailyaidecheck failed services, failed_emails
backlog, disk at 83%). Standing by.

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
