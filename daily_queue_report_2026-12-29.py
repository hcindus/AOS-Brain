#!/usr/bin/env python3
"""Daily Queue Email Report - December 29, 2026 (live data @ 09:43 UTC)."""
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
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (09:43 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (09:43 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════════
• Uptime:   51 days, 8h55m
• CPU Load: 2.56 / 2.20 / 1.96  🟡 (up from 1.74/1.72/1.69 on 12-23)
• Memory:   7.3 Gi used / 15 Gi total  🟢 (flat vs 7.4 Gi)
• Available: 8.4 Gi  🟢 (flat vs 8.2 Gi)
• Swap:     6.0 Gi / 29 Gi  🟡 (up from 5.8 Gi — still creeping)
• Disk:     162G / 193G (84%)  🟡 (flat vs 84%)

════════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send — confirm re-label intent)

• datadepot/queue:
    - pending_emails.json:   0 (drained; last touched 12-26)
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  6,350 tasks  (was 6,200 on 12-23 → +150)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-28 08:08 UTC  🟢 FRESH (ran yesterday)

════════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                27,557  (was 25,418 on 12-23 → +2,139)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               48,785  (was 46,097 → +2,688)
    - sales_contacts:           280  (was 198 → +82)
    - psd_clients:              848
    - psd_client_products:    1,542
    - orders:                    62  (+1)
    - tickets:                   47  (+2)
    - suppliers:                 18

════════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion accelerated over the 6-day gap since 12-23: leads +2,139
     (25,418 → 27,557) and vendors +2,688 (46,097 → 48,785). Sales
     contacts also climbed +82 (198 → 280) — strongest gain in weeks.

  2. Memory steady at 7.3 Gi used (8.4 Gi available); no OOM pressure.

  3. PENDING_TASKS refresher ran again (lastUpdated 12-28 08:08 UTC),
     +150 → 6,350. Still mock CA_SOS data — do not send.

🟡 STANDING (unchanged)
  4. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  5. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  6. Disk at 84% (162G/193G). Flat this cycle — watch large ingestion.

  7. Email queue "synthetic" 148 records unchanged; no new sends since
     11-11. Sender path working but idle.

  8. Swap crept again 5.8 Gi → 6.0 Gi, and load ticked up to
     2.56/2.20/1.96 — worth a glance if either keeps climbing.

All core systems operational. Headline: ingestion accelerated (leads +2,139,
vendors +2,688, sales contacts +82) while memory held steady at 7.3 Gi.
Standing watch flags unchanged — certbot + dailyaidecheck failed services,
failed_emails backlog (54), disk 84%, idle email queue — and swap (6.0 Gi)
plus load (2.56) edged higher. Standing by.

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
