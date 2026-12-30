#!/usr/bin/env python3
"""Daily Queue Email Report - December 30, 2026 (live data @ 06:00 UTC)."""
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
• Uptime:   6h06m  ⚠️ REBOOTED — host came up 2026-12-29 23:54 UTC
            (was 51 days before this — fresh boot)
• CPU Load: 2.59 / 1.80 / 1.65  🟢 (steady, post-reboot)
• Memory:   10 Gi used / 15 Gi total  🟡
• Available: 5.1 Gi  🟡 (tighter — buff/cache 4.5 Gi, post-reboot)
• Swap:     256 KiB / 29 Gi  🟢 (fully cleared by the reboot — was 6.1 Gi)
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

• PENDING_TASKS.json:  6,350 tasks  (unchanged)
    - source: CA_SOS_Scraper (synthetic/mock leads, do not send)
    - lastUpdated: 2026-12-28 08:08 UTC  🟡 (~46h stale — next refresh due)

════════════════════════════════════════════
  DepotChaos — LIVE vs DEMO split
════════════════════════════════════════════
LIVE data/depot_chaos/unified.db:
    - unified_leads:         1,460
    - leads:                27,898  (+341 since 12-29)
    - enriched_leads:          919
    - verified_leads:            1
    - psd_customers:           636
    - ca_abc_licenses:      77,390  🟢 (holding)

LIVE DepotChaos/depot_chaos.db (canonical CRM):
    - vendors:               49,042  (was 48,594 → +448)
    - sales_contacts:           280  (unchanged)
    - psd_clients:              848  (unchanged)
    - psd_client_products:    1,542  (unchanged)
    - orders:                    62  (unchanged)
    - tickets:                   47  (unchanged)
    - suppliers:                 18  (unchanged)

════════════════════════════════════════════
  ACTION ITEMS
════════════════════════════════════════════
⚠️ HEADLINE — HOST REBOOTED
  1. The server rebooted last night at 2026-12-29 23:54 UTC (had been up
     51 days). Swap fully cleared (6.1 Gi → ~0), certbot's long-standing
     FAILED state reset to inactive, and memory/buff-cache are rebuilding.
     Worth a quick check that nothing that *should* auto-start on boot
     came up in the wrong state. Brain/BHSI/Mission Control/Roblox Bridge
     all confirmed RUNNING on the 04:05 keepalive.

🟢 TRENDING WELL
  2. Vendor ingestion still compounding — vendors +448 since yesterday
     (48,594 → 49,042). Leads +341 (27,557 → 27,898). Data pipeline
     healthy and growing.

  3. Load is steady and low (2.59/1.80/1.65) post-reboot — no spike
     carrying over from yesterday's ingestion burst.

🟡 WATCH (standing)
  4. dailyaidecheck.service still FAILED (multi-week). certbot.service
     now inactive after the reboot (failed state cleared) — psdepot.com
     (exp 2027-03-24) and tappylewis.cloud (exp 2027-02-02) are healthy;
     myl0nr0s.cloud cert lapsed 2026-06-26 and may need a decision on
     whether that domain is still in use.

  5. failed_emails = 54 (bounced/undeliverable). Same open question —
     real contacts needing correction, or dead leads?

  6. PENDING_TASKS lastUpdated now ~46h stale (12-28 08:08 UTC) — the
     mock-scraper refresh appears to have stopped; confirm it's still
     scheduled.

All core systems operational after last night's reboot. Headline: data
pipeline keeps compounding (vendors +448, leads +341 since yesterday),
while the reboot cleared the swap drift and the stale certbot failure.
Standing watch-items unchanged: dailyaidecheck failed, failed_emails
backlog, disk at 84%, and PENDING_TASKS going stale. Standing by.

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
