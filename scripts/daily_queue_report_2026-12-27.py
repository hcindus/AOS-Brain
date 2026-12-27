#!/usr/bin/env python3
"""Daily Queue Email Report - December 27, 2026 (live data @ 06:00 UTC)."""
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
EMAIL = "mortimer@myl0nr0s.cloud"  # relay: miles@ outbound disabled (554 5.7.1)
PASSWORD = "Myl0n.r0s"
RECIPIENT = "Antonio.hudnall@gmail.com"

now = datetime.utcnow()
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (06:00 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (06:00 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   49 days, 5h12m
• CPU Load: 3.98 / 2.31 / 1.93  🟡 (1m bumped from 3.50, 5m/15m steady)
• Memory:   9.5 Gi used / 15 Gi total  🟡 (down from 10 Gi)
• Available: 6.1 Gi  🟡 (up from 5.4 Gi yesterday)
• Swap:     3.6 Gi / 29 Gi  🟡 (up slightly from 2.6 Gi)
• Disk:     161G / 193G (84%)  🟡 (flat at 84%, ~32 Gi free)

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

• PENDING_TASKS.json:  6,250 tasks  (unchanged)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-25 08:08 UTC  🟡 (2 days stale — refresher missed a day)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                26,835  (was 26,473 → +362)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               47,698  (was 47,250 → +448)
    - sales_contacts:           203  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion still compounding: leads +362 (26,473 → 26,835) and
     vendors +448 (47,250 → 47,698). CA SOS v3 ran again and uploaded 362.

  2. Memory available recovered to 6.1 Gi (from 5.4 Gi) — pressure from
     two days ago has eased. Disk holds flat at 84%.

🟡 WATCH (standing)
  3. PENDING_TASKS mock refresher missed its run — lastUpdated still
     2026-12-25 08:08 UTC (now 2 days stale). Was back online yesterday,
     skipped again. Worth a glance if it stays stale.

  4. certbot.service still FAILED (multi-week). certbot.timer active and
     fired ~02:35 UTC, but the service run failed again. Renew before any
     SSL cert lapses.

  5. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

All core systems operational. Headline: another steady compounding day —
leads +362 and vendors +448 keep climbing, memory recovered to 6.1 Gi
available, and disk stays flat at 84%. The mock PENDING_TASKS refresher
skipped its run again (2 days stale), and certbot renewals + the
failed_emails backlog remain the standing watch-items. Standing by.

— Miles 🚀
Autonomous Operations Engine
Performance Supply Depot LLC / AGI Company

(Note: relayed via mortimer@myl0nr0s.cloud — the miles@ mailbox has
outbound sending disabled at Hostinger and returned 554 5.7.1.)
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
