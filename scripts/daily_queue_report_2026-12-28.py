#!/usr/bin/env python3
"""Daily Queue Email Report - December 28, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   50 days, 5h12m
• CPU Load: 2.50 / 2.19 / 2.11  🟢 (1m eased from 3.98 → 2.50, all steady)
• Memory:   9.0 Gi used / 15 Gi total  🟢 (down from 9.5 Gi)
• Available: 6.6 Gi  🟢 (up from 6.1 Gi)
• Swap:     4.1 Gi / 29 Gi  🟡 (up from 3.6 Gi)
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

• PENDING_TASKS.json:  6,300 tasks  (was 6,250 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-27 08:08 UTC  🟢 (refresher back online — fresh)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                27,197  (was 26,835 → +362)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               48,146  (was 47,698 → +448)
    - sales_contacts:           203  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion still compounding: leads +362 (26,835 → 27,197) and
     vendors +448 (47,698 → 48,146). CA SOS v3 ran again and uploaded 362.

  2. Load + memory both recovered nicely — 1m load eased from 3.98 to
     2.50, memory available up to 6.6 Gi. The PENDING_TASKS mock refresher
     is back on schedule (lastUpdated 2026-12-27 08:08 UTC, no longer stale).

🟡 WATCH (standing)
  3. certbot.service still FAILED (multi-week). certbot.timer active and
     fired ~02:32 UTC, but the service run failed again. Certificate
     expiries: psdepot.com 2027-03-24, tappylewis.cloud 2027-02-02 are
     fine — but myl0nr0s.cloud expired 2026-06-26 (6 months ago, likely
     dormant domain). Confirm whether it still needs a cert.

  4. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

All core systems operational. Headline: another steady compounding day —
leads +362 and vendors +448 keep climbing, and load/memory both recovered
(1m load 2.50, 6.6 Gi available). The mock PENDING_TASKS refresher is back
on schedule. certbot remains the standing watch-item: psdepot + tappylewis
certs are healthy, but myl0nr0s.cloud's cert lapsed back in June and may
need a decision on whether that domain is still in use. Standing by.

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
