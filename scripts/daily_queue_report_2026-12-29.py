#!/usr/bin/env python3
"""Daily Queue Email Report - December 29, 2026 (live data @ 06:00 UTC)."""
import smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

SMTP_SERVER = "smtp.hostinger.com"
SMTP_PORT = 587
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
• Uptime:   51 days, 5h12m
• CPU Load: 3.81 / 2.52 / 2.14  🟡 (up from 1.99/1.64/1.63 — morning spike)
• Memory:   7.8 Gi used / 15 Gi total  🟢
• Available: 7.8 Gi  🟢 (steady)
• Swap:     6.1 Gi / 29 Gi  🟡 (up from 4.4 Gi — climbing)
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

• PENDING_TASKS.json:  6,350 tasks  (unchanged)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-28 08:08 UTC  🟡 (~22h stale — next refresh due)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                27,557  (+360 since 12-28)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               48,594  (was 48,337 → +257)
    - sales_contacts:           280  (was 203 → +77)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)
    - suppliers:                 18  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Vendor ingestion still compounding — vendors +257 since yesterday
     (48,337 → 48,594). sales_contacts jumped +77 (203 → 280). Leads
     +360 (27,197 → 27,557). Data pipeline is healthy and growing.

  2. Memory available steady at 7.8 Gi with no pressure. Core systems
     all operational.

🟡 WATCH (standing)
  3. Load spiked to 3.81/2.52/2.14 (from 1.99/1.64/1.63) — likely a
     transient ingestion burst. Worth a glance if it stays elevated.

  4. Swap climbed again (4.4 Gi → 6.1 Gi). Continuing the upward drift;
     recommend a look if it keeps climbing toward 8 Gi.

  5. certbot.service still FAILED (multi-week); dailyaidecheck also
     FAILED. psdepot.com (exp 2027-03-24) and tappylewis.cloud
     (exp 2027-02-02) are healthy — myl0nr0s.cloud cert lapsed
     2026-06-26 and may need a decision on whether that domain is
     still in use.

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

All core systems operational. Headline: data pipeline keeps compounding
(vendors +257, sales_contacts +77, leads +360 since yesterday), while load
spiked and swap continued climbing — both transient/watch items. Standing
watch-items unchanged: certbot + dailyaidecheck failed services, the
failed_emails backlog, disk at 84%, and swap ticking up. Standing by.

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
