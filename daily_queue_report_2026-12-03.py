#!/usr/bin/env python3
"""Daily Queue Email Report - December 3, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   25 days, 8h53m
• CPU Load: 1.59 / 1.22 / 1.31  🟡 (was 1.14/1.23/1.27 on 11-29 — mild uptick)
• Memory:   9.6 Gi used / 15 Gi total  🟡
• Available: 6.0 Gi  🟢
• Swap:     3.3 Gi / 29 Gi  🟢 (down from 5.1 Gi — good)
• Disk:     159G / 193G (83%)  🟡 (was 82% — +1% over 4 days)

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

• PENDING_TASKS.json:  5,200 tasks
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-02 12:23 UTC  🟢 FRESH (refresher ran — was stale 11-27)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split (active since 11-22 18:58 UTC)
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                17,437  (was 14,049 on 11-29 → +3,388 real)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               37,147  (was 35,355 on 11-29 → +1,792)
    - sales_contacts:            41  (was 33 → +8)
    - psd_clients:              848
    - psd_client_products:    1,542

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. Live leads +3,388 (14,049 → 17,437) and vendors +1,792 (35,355 →
     37,147) — big real-ingestion jump since 11-29. Post-split pipeline
     firing cleanly.

  2. PENDING_TASKS refresher ran again (lastUpdated 12-02 12:23 UTC).
     No longer stale. Still mock CA_SOS data — do not send.

  3. Swap dropped 5.1 Gi → 3.3 Gi. Memory pressure easing.

🟡 WATCH
  4. Disk ticked up 82% → 83% over four days. Still safe, but watch the
     trend — a large ingestion/export job could push it faster than the
     historical ~1%/week pace.

  5. CPU load 1-minute average 1.59 (was 1.14). Brief spike — check
     whether it's the lead ingestion or a transient process. No sustained
     elevation in 5/15-min averages.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. 2 services still FAILED (unchanged, multi-week) — certbot (SSL
     renewals) + dailyaidecheck. certbot is the priority: renew before
     certs lapse.

🟢 NOTE
  8. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle — nothing queued to push.

All core systems operational. Headline: a strong growth day — live leads
(+3,388) and vendors (+1,792) climbed sharply on real ingestion, the
PENDING_TASKS refresher is healthy again, and swap eased. Standing items
are routine watch flags (certbot + dailyaidecheck failed services,
failed_emails backlog, disk now at 83%). Standing by.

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
