#!/usr/bin/env python3
"""Daily Queue Email Report - December 20, 2026 (live data @ 09:42 UTC)."""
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
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (09:42 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (09:42 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   6 weeks, 8h55m (~42 days)
• CPU Load: 1.88 / 1.76 / 1.84  🟢 (settled from 3.28/2.07/1.93 this morning)
• Memory:   8.6 Gi used / 15 Gi total  🟢
• Available: 7.0 Gi  🟢 (recovered from 5.8 Gi earlier)
• Swap:     2.7 Gi / 29 Gi  🟢 (holding near morning low)
• Disk:     160G / 193G (83%)  🟡 (flat vs 06:00)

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

• PENDING_TASKS.json:  6,050 tasks  (+50 from 06:00's 6,000)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-20 08:08:12 UTC  🟢 FRESH (refresher ran today)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                24,324  (unchanged from 06:00)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               44,753  (was 44,562 at 06:00 → +191)
    - sales_contacts:           197  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Memory recovered — 5.8 Gi → 7.0 Gi available; load settled back
     to ~1.8 after this morning's 3.28 spike.

  2. Vendors kept climbing +191 (44,562 → 44,753) since 06:00.

  3. PENDING_TASKS refresher fired again today (lastUpdated 12-20 08:08
     UTC), +50 → 6,050. Still mock CA_SOS data — do not send.

  4. Swap holding low at 2.7 Gi (from 5.2 Gi yesterday).

🟡 WATCH (unchanged, standing)
  5. certbot.service + dailyaidecheck.service still FAILED (multi-week).
     certbot is the priority — renew before any SSL cert lapses.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. Disk at 83% (160G/193G). Flat this cycle — watch large
     ingestion/export.

🟢 NOTE
  8. Email queue unchanged — 148 synthetic, 59 sent, no new sends
     pending. Sender path working but idle.

All core systems operational. Headline: clean late-morning — memory and
load recovered from the earlier spike, vendors still compounding (+191
since 06:00), and the PENDING_TASKS refresher fired on schedule. Same two
standing watch-items (certbot + dailyaidecheck failed services, and the
failed_emails backlog). Standing by.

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
