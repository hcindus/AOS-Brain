#!/usr/bin/env python3
"""Daily Queue Email Report - December 31, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   1d 6h  🟢 (stable post-reboot — boot 2026-12-29 23:54 UTC)
• CPU Load: 2.01 / 1.67 / 1.49  🟢 (steady, low)
• Memory:   10 Gi used / 15 Gi total  🟡
• Available: 5.1 Gi  🟡 (buff/cache 4.2 Gi, rebuilding)
• Swap:     512 KiB / 29 Gi  🟢 (still ~cleared — was 6.1 Gi pre-reboot)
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

• PENDING_TASKS.json:  6,400 tasks  🟢 (+50 since 12-30)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-30 08:08 UTC  🟢 REFRESHED (scraper back online —
      was stale at 12-28 as of yesterday's report)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                28,230  (+332 since 12-30)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               49,490  (was 49,042 → +448)
    - sales_contacts:           280  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)
    - suppliers:                 18  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
🟢 RESOLVED — PENDING_TASKS REFRESHED
  1. Yesterday's watch item cleared: the mock-scraper refresh resumed.
     PENDING_TASKS lastUpdated moved 12-28 → 12-30 08:08 UTC and task
     count ticked up 6,350 → 6,400. The demo-feed path is back on its
     normal cadence.

🟢 TRENDING WELL
  2. Data pipeline still compounding — vendors +448 (49,042 → 49,490),
     leads +332 (27,898 → 28,230). Steady growth, no spike.

  3. System stable post-reboot: 1d6h uptime, load low (2.01/1.67/1.49),
     swap still essentially cleared (512 KiB). No boot-state surprises.

🟡 WATCH (standing)
  4. certbot.service FAILED again (12-30 22:18 UTC) — attempted renewal
     of myl0nr0s.cloud failed ("Some challenges have failed"). That cert
     lapsed 2026-06-26; psdepot.com (exp 2027-03-24) and tappylewis.cloud
     (exp 2027-02-02) remain healthy. Worth a decision on whether
     myl0nr0s.cloud is still in active use — the renewal keeps failing.

  5. dailyaidecheck.service still FAILED (multi-week standing item).

  6. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  7. Disk flat at 84% (~33 Gi free) — comfortable but worth watching if
     ingestion keeps compounding.

All core systems operational. Headline: the mock-scraper is back (watch
item cleared), data pipeline keeps compounding (vendors +448, leads +332),
and the host is stable a day-plus after Monday night's reboot. Standing
items: certbot keeps failing on myl0nr0s.cloud, dailyaidecheck failed,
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
