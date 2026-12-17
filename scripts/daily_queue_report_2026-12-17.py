#!/usr/bin/env python3
"""Daily Queue Email Report - December 17, 2026 (live data @ 06:00 UTC)."""
import os, smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# Load SMTP env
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
• Uptime:   39 days, 5h12m
• CPU Load: 3.19 / 2.09 / 1.90  🟡 (1m mild spike, easing over 5/15m)
• Memory:   5.3 Gi used / 15 Gi total  🟢
• Available: 10 Gi  🟢 (healthy)
• Swap:     6.2 Gi / 29 Gi  🟡 (held flat, no climb)
• Disk:     161G / 193G (84%)  🟡 (unchanged, ~32 Gi free)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,850 tasks  (+50; was 5,800)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-16 08:08 UTC 🟡 (today's 08:07 run not yet fired)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                23,190  (was 22,786 → +404)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               43,218  (was 42,770 → +448)
    - sales_contacts:           196  (was 195 → +1)
    - psd_clients:              848  (unchanged)
    - orders:                    60  (was 59 → +1)
    - tickets:                   44  (was 43 → +1)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion keeps compounding — vendors +448 (42,770 → 43,218), leads
     +404 (22,786 → 23,190), plus small CRM ticks (sales_contacts +1,
     orders +1, tickets +1). Demo data confirmed intact.

  2. Memory healthy — 10 Gi available, swap held flat at 6.2 Gi. No pressure.

  3. Load quiet overall — 3.19/2.09/1.90 is just a mild morning spike that
     eases over 5/15m. No sustained pressure.

🟡 WATCH
  4. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

  5. Disk holding at 84% (161G/193G) — unchanged, ~32 Gi free. Still safe.

🟢 NOTE
  6. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  7. PENDING_TASKS up to 5,850 (+50) — mock scraper output (do not send).
     File mtime 12-16 08:08; today's scheduled re-shuffle hasn't fired yet
     (normal for 06:00 UTC).

All core systems operational. Headline: another clean, quiet morning — steady
memory, healthy ingestion (vendors +448, leads +404), and the same two
standing watch-items (certbot renewals + 84% disk). Nothing actionable on
the queue front — no new sends pending. Standing by.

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

print(f"✅ Sent daily queue report to {RECIPIENT}")
