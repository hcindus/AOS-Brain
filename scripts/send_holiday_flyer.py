#!/usr/bin/env python3
"""
Send a specific holiday flyer to the PSD customer list.

Usage:
  python3 scripts/send_holiday_flyer.py <flyer.html> <subject> [--dry-run]

Sends the flyer HTML (with a plain-text fallback) to every recipient in
data/depot_chaos/holiday_campaign_emails.csv, from the sales Gmail, BCC
info@psdepot.com. Throttled. Logs to data/depot_chaos/flyer_sent.log.

Note: the flyer is an HTML page with some embedded images (base64/SVG) that
won't render in Gmail — only hosted images (psdepot.com) will show. That is
expected; the send still delivers the flyer content.
"""
import csv, smtplib, time, sys, os, datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr

ROOT = "/root/.openclaw/workspace"
CSV_PATH = f"{ROOT}/data/depot_chaos/holiday_campaign_emails.csv"
SENT_LOG = f"{ROOT}/data/depot_chaos/flyer_sent.log"
ENV_PATH = f"{ROOT}/aocros/secrets/sales_email.env"

FROM_EMAIL = "performancesupplydepotsales@gmail.com"
FROM_NAME = "Sales Performance Supply Depot"
BCC = "info@psdepot.com"
THROTTLE = 3.0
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

def main():
    if len(sys.argv) < 2:
        print("usage: send_holiday_flyer.py <flyer.html> <subject> [--dry-run]"); return
    flyer = sys.argv[1]
    subject = sys.argv[2] if len(sys.argv) > 2 else "Happy holidays from Performance Supply Depot"
    dry = "--dry-run" in sys.argv

    html = open(flyer, encoding="utf-8").read()
    text = ("Happy holidays from Performance Supply Depot!\n\n"
            "View this email as HTML to see our holiday flyer — thermal paper, "
            "printer ribbons, toner & ink, and pour-control.\n\n"
            "Antonio Hudnall · Performance Supply Depot\n888-881-6834 · psdepot.com\n\n"
            "To unsubscribe, reply \"unsubscribe\".\n")

    emails = []
    with open(CSV_PATH) as f:
        for row in csv.DictReader(f):
            e = (row.get("email") or "").strip().lower()
            if e and "@" in e and e not in EXCLUDE:
                emails.append(e)

    # skip already-sent (resume-safe)
    already = set()
    if os.path.exists(SENT_LOG):
        already = {l.split("\t")[0].strip() for l in open(SENT_LOG) if "\t" in l}
    todo = [e for e in emails if e not in already]

    print(f"flyer={flyer} recipients={len(emails)} to_send={len(todo)}")
    if dry:
        return

    app_pass = load_app_pass()
    if not app_pass:
        print("ERROR: no app password"); return

    sent = 0; failed = 0
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.ehlo(); s.starttls(); s.ehlo(); s.login(FROM_EMAIL, app_pass)
        for i, email in enumerate(todo, 1):
            msg = MIMEMultipart("alternative")
            msg["From"] = formataddr((FROM_NAME, FROM_EMAIL))
            msg["To"] = email
            msg["Subject"] = subject
            msg.attach(MIMEText(text, "plain", "utf-8"))
            msg.attach(MIMEText(html, "html", "utf-8"))
            try:
                s.sendmail(FROM_EMAIL, [email, BCC], msg.as_string())
                with open(SENT_LOG, "a") as lf:
                    lf.write(f"{email}\tsent\t{datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
                sent += 1
            except Exception as ex:
                with open(SENT_LOG, "a") as lf:
                    lf.write(f"{email}\tfailed:{ex}\t{datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
                failed += 1
            if i % 25 == 0:
                print(f"  progress {i}/{len(todo)} sent={sent} failed={failed}", flush=True)
            time.sleep(THROTTLE)

    print(f"DONE sent={sent} failed={failed}")

if __name__ == "__main__":
    main()
