#!/usr/bin/env python3
"""Daily Queue Email Report - December 17, 2026 (live data @ 09:42 UTC)."""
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
• Uptime:   39 days, 8h54m
• CPU Load: 3.27 / 2.76 / 2.44  🟡 (morning spike, easing over 5/15m)
• Memory:   6.2 Gi used / 15 Gi total  🟢
• Available: 9.5 Gi  🟢 (healthy)
• Swap:     6.2 Gi / 29 Gi  🟡 (held flat, no climb)
• Disk:     161G / 193G (84%)  🟡 (unchanged, ~32 Gi free)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,900 tasks  (+50; was 5,850)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-17 08:07:59 UTC  🟢 FRESH (today's run fired)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                23,190  (unchanged this cycle)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               43,409  (was 43,218 → +191)
    - sales_contacts:           196  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    60  (unchanged)
    - tickets:                   44  (unchanged)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Vendors +191 (43,218 → 43,409) since this morning's report — ingestion
     still compounding steadily.

  2. PENDING_TASKS refresher fired today (lastUpdated 12-17 08:07:59 UTC),
     +50 → 5,900. Still mock CA_SOS output — do not send.

  3. Memory healthy — 9.5 Gi available, swap held flat at 6.2 Gi.

  4. Load is just a mild morning spike (3.27/2.76/2.44) easing over 5/15m.
     No sustained pressure.

🟡 WATCH (unchanged, standing)
  5. certbot + dailyaidecheck still FAILED (multi-week). certbot is the
     priority — renew before any SSL cert lapses.

  6. Disk holding at 84% (161G/193G) — unchanged, ~32 Gi free. Still safe.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends pending.
     Sender path working but idle.

All core systems operational. Headline: quiet, stable morning — steady memory,
vendors +191 and today's mock-scraper run both landed cleanly, and the same
two standing watch-items remain (certbot renewals + 84% disk). Nothing
actionable on the outbound queue front — no real sends pending. Standing by.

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
