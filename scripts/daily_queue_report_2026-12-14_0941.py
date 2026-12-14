#!/usr/bin/env python3
"""Daily Queue Email Report - December 14, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   36 days, 8h53m
• CPU Load: 1.59 / 1.63 / 1.62  🟢 (1m spike from this morning cleared — back to normal)
• Memory:   5.5 Gi used / 15 Gi total  🟢
• Available: 10 Gi  🟢 (recovered further from 9.3 Gi this morning)
• Swap:     6.2 Gi / 29 Gi  🟡 (unchanged from this morning — held flat)
• Disk:     161G / 193G (84%)  🟡 (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• PENDING_TASKS.json:  5,750 tasks  (was 5,700 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-14 08:08 UTC 🟢 (today's run — fresh)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                21,998  (unchanged from this morning)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               42,065  (was 41,874 → +191)
    - sales_contacts:           193  (unchanged)
    - psd_clients:              848  (unchanged)
    - orders:                    59  (unchanged)
    - tickets:                   41  (unchanged)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Morning load spike fully cleared — 1m load back to 1.59 (was 3.32 at
     06:00). 5m/15m flat at ~1.6. The transient ingest burst receded exactly
     as expected.

  2. Memory recovered again — 10 Gi available (was 9.3 Gi this morning).
     No memory pressure.

  3. Steady ingestion continues — vendors +191 (41,874 → 42,065). Leads held
     at 21,998 (the +393 jump landed this morning, now settling). Demo data
     confirmed intact (120,966 demo vendors / 23,533 demo leads / 79,060
     demo intelligence records).

🟡 WATCH
  4. Swap held flat at 6.2 Gi (no further climb since this morning's +2.0 Gi
     bump). Load has receded, so this looks settled for now — but I'll keep
     an eye on it next report.

  5. Disk holding at 84% (161G/193G) — unchanged, ~33 Gi free. Still safe.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  8. PENDING_TASKS +50 (5,700 → 5,750) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-14 08:08 UTC (today's run).

All core systems operational. Headline: the morning's transient load spike
cleared cleanly and memory recovered to 10 Gi available — a quiet, healthy
mid-morning. Ingestion keeps compounding (vendors +191), demo data is intact,
and the standing watch-items remain certbot renewals and the 84% disk. Nothing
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
