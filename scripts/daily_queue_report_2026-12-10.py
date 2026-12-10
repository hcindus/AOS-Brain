#!/usr/bin/env python3
"""Daily Queue Email Report - December 10, 2026 (live data @ 09:41 UTC)."""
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
• Uptime:   32 days, 8h53m
• CPU Load: 1.25 / 1.42 / 1.45  🟢 (was 1.57/2.18/2.07 — eased further)
• Memory:   8.1 Gi used / 15 Gi total  🟢
• Available: 7.5 Gi  🟢 (was 4.0 Gi — memory recovered nicely overnight)
• Swap:     3.2 Gi / 29 Gi  🟢 (was 1.5 Gi — small bump, non-concerning)
• Disk:     161G / 193G (84%)  🟡 (unchanged)

════════════════════════════════════════════
  QUEUE STATUS
════════════════════════════════════════════
• Email queue (data/depot_chaos/unified.db → email_queue):
    207 total — capton_hospitality_202607
    - 59 SENT 🟢 (unchanged)
    - 148 "synthetic"  ⚠️ unchanged (do not send)

• datadepot: pending 0 | followup 100 | sent 170 | failed 54

• PENDING_TASKS.json:  5,550 tasks  (was 5,500 → +50)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 12-10 08:07 UTC 🟢 (today's run — fresh)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                20,381  (+418 from 19,963)
    - ca_abc_licenses:      77,390
    - enriched_leads:          919
    - datadepot_intelligence: 77,390  🟢 (deduped, holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               40,273  (was 39,825 → +448)
    - sales_contacts:           184  (was 171 → +13)
    - psd_clients:              848  (unchanged)
    - orders:                    54  (was 49 → +5)
    - tickets:                   37  (was 31 → +6)

DEMO (synthetic, kept for demos):
    - DepotChaos/depot_chaos_demo.db: vendors 120,966  🟢 INTACT
    - unified_demo.db leads:              23,533  🟢 INTACT
    - datadepot_intelligence_demo:        79,060  🟢 INTACT

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Vendors +448 (39,825 → 40,273) and leads +418 (19,963 → 20,381) —
     another strong compounding day on the live CRM. Vendors have now
     cleared the 40k mark.

  2. Memory recovered cleanly — 7.5 Gi available vs yesterday's tight 4.0 Gi.
     Load also eased to 1.25/1.42/1.45. No sustained strain.

  3. Orders +5 (49 → 54) and tickets +6 (31 → 37) — Stripe payment and
     support-ticket flows continue landing; sales_contacts +13 (171 → 184).

  4. Demo data confirmed fully intact again — 120,966 demo vendors, 23,533
     demo leads, 79,060 demo intelligence records. No synthetic-data loss.

🟡 WATCH
  5. Disk holding at 84% (161G/193G) — unchanged for the last few days,
     ~32 Gi free. Still safe, but keep an eye if it resumes climbing.

  6. 2 services still FAILED (unchanged, multi-week) — certbot (SSL renewals)
     + dailyaidecheck. certbot remains the priority: renew before certs lapse.

🟢 NOTE
  7. Email queue unchanged — 148 synthetic, 59 sent, no new sends. Sender
     path working but idle; nothing queued to push.

  8. PENDING_TASKS +50 (5,500 → 5,550) — mock scraper re-shuffle; still
     synthetic (do not send), lastUpdated 12-10 08:07 UTC (fresh).

All core systems operational. Headline: vendors crossed 40k on another steady
ingestion day (+448 vendors, +418 leads, +13 sales contacts, +5 orders,
+6 tickets), and memory recovered to a comfortable 7.5 Gi available. Demo data
intact, no regressions. The two failed services (certbot first) and the 84%
disk remain the only items worth a glance. Standing by.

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
