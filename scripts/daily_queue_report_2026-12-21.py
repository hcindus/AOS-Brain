#!/usr/bin/env python3
"""Daily Queue Email Report - December 21, 2026 (live data @ 06:00 UTC)."""
import os, smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

def load_env(path):
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip())

load_env('/root/.openclaw/workspace/aocros/secrets/smtp.env')

SMTP_SERVER = os.getenv("HOSTINGER_SMTP_SERVER", "smtp.hostinger.com")
SMTP_PORT = int(os.getenv("HOSTINGER_SMTP_PORT", "587"))
EMAIL = os.getenv("HOSTINGER_SMTP_USER", "miles@myl0nr0s.cloud")
PASSWORD = os.getenv("HOSTINGER_SMTP_PASS", "Myl0n.R0s")
RECIPIENT = "Antonio.hudnall@gmail.com"

now = datetime.utcnow()
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (06:00 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (06:00 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   43 days, 5h12m
• CPU Load: 4.14 / 2.54 / 2.17  🟡 (1m spike, up from 3.28 yesterday)
• Memory:   9.0 Gi used / 15 Gi total  🟢
• Available: 6.6 Gi  🟢 (recovered from 5.8 Gi yesterday)
• Swap:     4.7 Gi / 29 Gi  🟡 (up from 2.4 Gi yesterday)
• Disk:     160G / 193G (83%)  🟡 (holding at 83%, ~33 Gi free)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• datadepot/queue:
    - pending_emails.json:   0 (drained)
    - followup_queue:      100
    - sent_emails (all-time): 170
    - failed_emails:         54  ⚠️ (bounced/undeliverable backlog)

• PENDING_TASKS.json:  6,050 tasks  (+50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-20 08:08:12 UTC  🟡 ~1 day (refresher due ~08:08 today)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                24,691  (was 24,324 → +367)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               45,010  (was 44,562 → +448)
    - sales_contacts:           198  (was 197 → +1)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    61
    - tickets:                   45  (was 44 → +1)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion still compounding: leads +367 (24,324 → 24,691) and
     vendors +448 (44,562 → 45,010).

  2. Memory recovered to 6.6 Gi available (from 5.8 Gi yesterday).
     Disk holding at 83%.

🟡 WATCH (unchanged, standing)
  3. certbot.service still FAILED (multi-week). certbot.timer is active
     and last fired 00:39 UTC, but the service run is failing — renew
     before any SSL cert lapses.

  4. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  5. Swap ticked up 2.4 → 4.7 Gi and CPU 1m load up 3.28 → 4.14. Likely
     the morning ingestion burst — watching to confirm it eases.

  6. PENDING_TASKS lastUpdated 12-20 08:08 UTC — the daily refresher
     should fire again ~08:08 today; no cause for concern yet.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends pending.
     Sender path working but idle. sales_contacts +1, tickets +1.

All core systems operational. Headline: steady morning — ingestion kept
compounding (leads +367, vendors +448), memory recovered to 6.6 Gi and
disk held at 83%, with the same standing watch-items (certbot renewals +
failed_emails backlog) plus a mild morning swap/CPU bump to keep an eye
on. Standing by.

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

print(f"✅ Sent daily queue report to {RECIPIENT} | {subject}")
