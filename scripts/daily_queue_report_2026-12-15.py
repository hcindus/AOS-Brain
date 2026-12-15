#!/usr/bin/env python3
"""Daily Queue Email Report - December 15, 2026 (live data @ 09:41 UTC)."""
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

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   37 days, 8h53m
• CPU Load: 1.25 / 1.19 / 1.24  🟢 (flat and quiet)
• Memory:   5.6 Gi used / 15 Gi total  🟢
• Available: 10 Gi  🟢 (steady)
• Swap:     6.1 Gi / 29 Gi  🟡 (held flat, no climb)
• Disk:     161G / 193G (84%)  🟡 (unchanged, ~33 Gi free)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,800 tasks  (was 5,750 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-15 08:07 UTC 🟢 (today's run — fresh)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                22,384  (was 21,998 → +386)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               42,513  (was 42,065 → +448)
    - sales_contacts:           194  (was 193 → +1)
    - psd_clients:              848  (unchanged)
    - orders:                    59  (unchanged)
    - tickets:                   42  (was 41 → +1)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Load flat and quiet — 1.25/1.19/1.24, no spikes. Stable all morning.

  2. Memory steady at 10 Gi available, swap held flat at 6.1 Gi (no climb
     from yesterday's 6.2 Gi). No pressure.

  3. Ingestion keeps compounding — vendors +448 (42,065 → 42,513), leads
     +386 (21,998 → 22,384), plus small CRM ticks (sales_contacts +1,
     tickets +1). Demo data confirmed intact.

🟡 WATCH
  4. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

  5. Disk holding at 84% (161G/193G) — unchanged, ~33 Gi free. Still safe.

🟢 NOTE
  6. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  7. PENDING_TASKS +50 (5,750 → 5,800) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-15 08:07 UTC (today's run).

All core systems operational. Headline: a clean, quiet morning — flat load,
steady memory, and healthy ingestion (vendors +448, leads +386). The standing
watch-items remain certbot renewals and the 84% disk. Nothing actionable on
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
