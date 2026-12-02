#!/usr/bin/env python3
"""
Launch the PSD holiday email campaign.

Sends the final holiday email (subject + HTML + text) to every recipient in
data/depot_chaos/holiday_campaign_emails.csv, from the sales Gmail, BCC
info@psdepot.com. Throttled to stay under Gmail's free-tier sending limits.
Logs each send (with timestamp + status) for resume/audit.

Usage:
  python3 scripts/launch_holiday_campaign.py            # send all unsent
  python3 scripts/launch_holiday_campaign.py --dry-run  # print recipients, no send
"""
import csv, smtplib, time, sys, json, os, datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr

ROOT = "/root/.openclaw/workspace"
CSV_PATH = f"{ROOT}/data/depot_chaos/holiday_campaign_emails.csv"
SENT_LOG = f"{ROOT}/data/depot_chaos/campaign_sent.log"
ENV_PATH = f"{ROOT}/aocros/secrets/sales_email.env"

FROM_EMAIL = "performancesupplydepotsales@gmail.com"
FROM_NAME = "Sales Performance Supply Depot"
BCC = "info@psdepot.com"
SUBJECT = "A holiday thank-you + a year-end supply heads-up"
THROTTLE_SEC = 3.0
UNSUB_PATH = f"{ROOT}/data/depot_chaos/unsubscribed.txt"
def _load_unsubscribed():
    s = set()
    if os.path.exists(UNSUB_PATH):
        for line in open(UNSUB_PATH):
            e = line.strip().lower()
            if e: s.add(e)
    return s
EXCLUDE = {"antonio.hudnall@gmail.com"} | _load_unsubscribed()

def load_app_pass():
    env = {}
    for line in open(ENV_PATH):
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env.get("SALES_EMAIL_APP_PASS", "")

TEXT = """Hello Dear Valued Customer,

This is Antonio, and I wanted to say Happy holidays from the team at Performance Supply Depot. As the year winds down, I wanted to say a quick thank-you for your business — and give you a heads-up before the calendar flips.

If you want to lock in your receipt paper, printer ribbons, and toner before year-end, now's a good time. We've got thermal paper, POS ribbons, toner & ink, and pour-control all stocked and ready to ship — and we'll make sure your registers keep running through the holiday rush.

If we haven't heard from you in a while, we'd love to hear from you soon.

Want me to send over pricing? Just reply here or call 888-881-6834 and I'll get you a quote same day.

Wishing you a busy, profitable close to the year,

Antonio Hudnall · Performance Supply Depot
888-881-6834 · psdepot.com

To unsubscribe, reply "unsubscribe".
"""

HTML = """<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#eef1f7;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef1f7;padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #e2e8f2;">
<tr><td style="background:#0a0f1e;padding:30px 32px;text-align:center;">
<div style="font-size:13px;letter-spacing:3px;color:#f6c453;text-transform:uppercase;font-weight:700;">&#127876; Happy Holidays &#10024;</div>
<div style="font-size:24px;font-weight:800;color:#ffffff;margin-top:10px;">Performance Supply Depot</div>
<div style="font-size:12px;color:#9fb0d0;margin-top:5px;letter-spacing:1px;text-transform:uppercase;">Point of Sale &amp; Restaurant Supplies</div>
</td></tr>
<tr><td style="height:6px;background:linear-gradient(90deg,#e01e2e 0 33%,#ffffff 33% 66%,#2f6bff 66% 100%);font-size:0;line-height:0;">&nbsp;</td></tr>
<tr><td style="padding:30px 34px;color:#2a3342;font-size:15px;line-height:1.65;">
<p style="margin:0 0 16px;">Hello Dear Valued Customer,</p>
<p style="margin:0 0 16px;">This is Antonio, and I wanted to say <strong>Happy holidays</strong> from the team at Performance Supply Depot. As the year winds down, I wanted to say a quick thank-you for your business &#8212; and give you a heads-up before the calendar flips.</p>
<p style="margin:0 0 16px;">If you want to lock in your receipt paper, printer ribbons, and toner before year-end, now&#8217;s a good time. We&#8217;ve got thermal paper, POS ribbons, toner &amp; ink, and pour-control all stocked and ready to ship &#8212; and we&#8217;ll make sure your registers keep running through the holiday rush.</p>
<p style="margin:0 0 16px;">If we haven&#8217;t heard from you in a while, we&#8217;d love to hear from you soon.</p>
<p style="margin:0 0 22px;">Want me to send over pricing? Just reply here or call and I&#8217;ll get you a quote same day.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 26px;"><tr><td align="center">
<a href="tel:8888816834" style="display:inline-block;background:#e01e2e;color:#ffffff;text-decoration:none;font-weight:700;font-size:16px;padding:14px 30px;border-radius:8px;">&#128222; Call 888-881-6834</a>
</td></tr></table>
<p style="margin:0 0 4px;">Wishing you a busy, profitable close to the year,</p>
<p style="margin:0;font-weight:700;color:#0a0f1e;">Antonio Hudnall</p>
<p style="margin:0;color:#6b7a99;font-size:14px;">Performance Supply Depot</p>
<p style="margin:4px 0 0;color:#6b7a99;font-size:13px;"><a href="https://psdepot.com" style="color:#2f6bff;text-decoration:none;">psdepot.com</a> &middot; 888-881-6834</p>
</td></tr>
<tr><td style="background:#f7f9fc;padding:18px 34px;text-align:center;font-size:11px;color:#8b9abf;line-height:1.6;border-top:1px solid #eef1f7;">
Performance Supply Depot LLC &middot; California, USA<br>
<span style="color:#b6c1d8;">&#127876; Stock up before year-end &#10024;</span><br>
<a href="mailto:info@psdepot.com?subject=Unsubscribe" style="color:#8b9abf;">Unsubscribe</a> &middot; <a href="https://psdepot.com" style="color:#8b9abf;">psdepot.com</a>
</td></tr>
</table>
</td></tr>
</table>
</body></html>
"""

def load_recipients():
    emails = []
    with open(CSV_PATH) as f:
        for row in csv.DictReader(f):
            e = (row.get("email") or "").strip().lower()
            if e and "@" in e and e not in EXCLUDE:
                emails.append(e)
    return emails

def load_sent():
    if not os.path.exists(SENT_LOG):
        return set()
    return {l.split("\t")[0].strip() for l in open(SENT_LOG) if "\t" in l}

def log(email, status):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with open(SENT_LOG, "a") as f:
        f.write(f"{email}\t{status}\t{ts}\n")

def main():
    dry = "--dry-run" in sys.argv
    app_pass = load_app_pass()
    recipients = load_recipients()
    already = load_sent()
    todo = [e for e in recipients if e not in already]

    print(f"recipients={len(recipients)} already_sent={len(already)} to_send={len(todo)}")
    if dry:
        for e in todo[:10]:
            print("  would-send:", e)
        print("  ...")
        return

    if not app_pass:
        print("ERROR: no app password"); return

    sent = 0; failed = 0
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.ehlo(); s.starttls(); s.ehlo()
        s.login(FROM_EMAIL, app_pass)
        for i, email in enumerate(todo, 1):
            msg = MIMEMultipart("alternative")
            msg["From"] = formataddr((FROM_NAME, FROM_EMAIL))
            msg["To"] = email
            msg["Subject"] = SUBJECT
            msg.attach(MIMEText(TEXT, "plain", "utf-8"))
            msg.attach(MIMEText(HTML, "html", "utf-8"))
            try:
                s.sendmail(FROM_EMAIL, [email, BCC], msg.as_string())
                log(email, "sent"); sent += 1
            except Exception as e:
                log(email, f"failed:{e}"); failed += 1
            if i % 25 == 0:
                print(f"  progress {i}/{len(todo)} sent={sent} failed={failed}", flush=True)
            time.sleep(THROTTLE_SEC)

    print(f"DONE sent={sent} failed={failed}")

if __name__ == "__main__":
    main()
