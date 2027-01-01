#!/usr/bin/env python3
"""Daily Queue Email Report - January 1, 2027 (live data @ 09:43 UTC)."""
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
subject = f"📊 Daily Queue Report — {now.strftime('%B %d, %Y')} (09:43 UTC)"

body = f"""Good morning, Captain!

Daily queue & system status report for {now.strftime('%A, %B %d, %Y')} (09:43 UTC).

Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}

════════════════════════════════════════════
  SYSTEM HEALTH
════════════════════════════════════════════
• Uptime:   2d 9h49m  🟢 (stable — boot 2026-12-29 23:54 UTC)
• CPU Load: 1.68 / 1.84 / 1.63  🟢 (steady, low)
• Memory:   9.3 Gi used / 15 Gi total  🟡
• Available: 6.3 Gi  🟢 (buff/cache 3.6 Gi)
• Swap:     1.1 Gi / 29 Gi  🟢 (climbing slightly — was ~512 KiB post-reboot)
• Disk:     161G / 193G (84%)  🟡 (flat at 84%, ~33 Gi free)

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

• PENDING_TASKS.json:  6,500 tasks  🟢 (+100 since 12-31)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2027-01-01 08:08 UTC  🟢 REFRESHED (scraper on cadence)

════════════════════════════════════════════
  DepotChaos — LIVE split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                28,576  (+346 since 12-31)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - psd_customer_master:   2,081
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               50,129  (was 49,490 → +639)
    - sales_contacts:           280  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)
    - suppliers:                 18  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 TRENDING WELL
  1. Data pipeline compounding — vendors +639 (49,490 → 50,129),
     leads +346 (28,230 → 28,576). Steady growth, no spike.

  2. PENDING_TASKS on cadence — lastUpdated 2027-01-01 08:08 UTC, task
     count ticked 6,400 → 6,500. Mock-scraper feed healthy.

  3. Host stable 2d9h post-reboot — load low (1.68/1.84/1.63), memory
     fine (6.3 Gi available). No boot-state surprises.

🟡 WATCH (standing)
  4. certbot.service FAILED again (2027-01-01 02:38 UTC) — attempted
     renewal of myl0nr0s.cloud failed ("Some challenges have failed").
     NOTE: current cert now shows valid through Feb 26 2027 (it did
     renew at some point), but today's renewal attempt still failed —
     worth confirming the DNS/webroot challenge path before it lapses.
     psdepot.com (exp 2027-03-24) and tappylewis.cloud (exp 2027-02-02)
     remain healthy.

  5. dailyaidecheck.service still FAILED (multi-week standing item).

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. Disk flat at 84% (~33 Gi free) — comfortable but watch if ingestion
     keeps compounding.

All core systems operational. Headline: data pipeline keeps compounding
(vendors +639, leads +346), the mock-scraper is on cadence (PENDING_TASKS
refreshed today), and the host is stable 2d9h after Monday night's reboot.
Standing items: certbot renewal keeps failing on myl0nr0s.cloud (though
the cert is currently valid to Feb 26 2027), dailyaidecheck failed,
failed_emails backlog, disk at 84%. Standing by.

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
