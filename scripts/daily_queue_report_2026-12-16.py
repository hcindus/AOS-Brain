#!/usr/bin/env python3
"""Daily Queue Email Report - December 16, 2026 (live data @ 06:00 UTC)."""
import os, smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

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
• Uptime:   38 days, 5h12m
• CPU Load: 1.76 / 1.53 / 1.46  🟢 (quiet, mild morning bump)
• Memory:   6.6 Gi used / 15 Gi total  🟢
• Available: 9.0 Gi  🟢 (steady)
• Swap:     6.1 Gi / 29 Gi  🟡 (held flat, no climb)
• Disk:     161G / 193G (84%)  🟡 (unchanged, ~32 Gi free)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,800 tasks  (unchanged)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-15 08:07 UTC 🟡 (today's 08:07 run not yet fired)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                22,786  (was 22,384 → +402)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               42,770  (was 42,513 → +257)
    - sales_contacts:           195  (was 194 → +1)
    - psd_clients:              848  (unchanged)
    - orders:                    59  (unchanged)
    - tickets:                   43  (was 42 → +1)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Ingestion keeps compounding — vendors +257 (42,513 → 42,770), leads
     +402 (21,998 → 22,384 → 22,786), plus small CRM ticks (sales_contacts
     +1, tickets +1). Demo data confirmed intact.

  2. Load quiet — 1.76/1.53/1.46, just a mild morning bump. No spikes.

  3. Memory steady at 9.0 Gi available, swap held flat at 6.1 Gi. No pressure.

🟡 WATCH
  4. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

  5. Disk holding at 84% (161G/193G) — unchanged, ~32 Gi free. Still safe.

🟢 NOTE
  6. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  7. PENDING_TASKS still 5,800 — mock scraper output unchanged (do not send).
     File mtime 12-15 08:07; today's scheduled re-shuffle hasn't fired yet
     (normal for 06:00 UTC).

All core systems operational. Headline: another clean, quiet morning — flat
load, steady memory, and healthy ingestion (vendors +257, leads +402). The
standing watch-items remain certbot renewals and the 84% disk. Nothing
actionable on the queue front — no new sends pending. Standing by.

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
