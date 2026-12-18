#!/usr/bin/env python3
"""Daily Queue Email Report - December 18, 2026 (live data @ 09:42 UTC)."""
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
• Uptime:   40 days, 8h54m
• CPU Load: 1.72 / 1.62 / 1.71  🟢 (settled after yesterday's 3.27 spike)
• Memory:   6.8 Gi used / 15 Gi total  🟢
• Available: 8.8 Gi  🟢 (healthy)
• Swap:     5.2 Gi / 29 Gi  🟡 (down from 6.2 Gi — easing)
• Disk:     160G / 193G (83%)  🟡 (down 1 pt from 84%, ~33 Gi free)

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

• PENDING_TASKS.json:  5,950 tasks  (+50; was 5,900)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-18 08:08:05 UTC  🟢 FRESH (today's run fired)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                23,576  (was 23,190 → +386)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               43,857  (was 43,409 → +448)
    - sales_contacts:           196  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Leads +386 (23,190 → 23,576) and vendors +448 (43,409 → 43,857) —
     ingestion compounding steadily again this cycle.

  2. PENDING_TASKS refresher fired today (lastUpdated 12-18 08:08:05 UTC),
     +50 → 5,950. Still mock CA_SOS output — do not send.

  3. Load settled back to 1.72/1.62/1.71 after yesterday's morning spike.

  4. Swap eased 6.2 Gi → 5.2 Gi; disk ticked down to 83% (160G/193G).

🟡 WATCH (unchanged, standing)
  5. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends pending.
     Sender path working but idle.

All core systems operational. Headline: steady, healthy morning — load settled,
swap eased, and ingestion climbed again (leads +386, vendors +448). Same two
standing watch-items remain (certbot renewals + failed_emails backlog), plus
the idle outbound queue with no real sends pending. Standing by.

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
