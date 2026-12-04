#!/usr/bin/env python3
"""
Thank-you email to John (omersidick@yahoo.com) for full payment of Kimono invoices.
CC accountant Amy. BCC info@psdepot.com.
"""
import smtplib
from email.mime.text import MIMEText

creds = {}
for line in open("/root/.openclaw/workspace/aocros/secrets/smtp.env"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        creds[k] = v
FROM = creds["HOSTINGER_SMTP_USER"]
PASSWORD = creds["HOSTINGER_SMTP_PASS"]
HOST = creds.get("HOSTINGER_SMTP_SERVER", "smtp.hostinger.com")
PORT = int(creds.get("HOSTINGER_SMTP_PORT", "587"))

TO = "omersidick@yahoo.com"
CC = "amy@slaterandassoc.net"
BCC = "info@psdepot.com"
SUBJECT = "Thank you, John! Payment received"

body = ("Hi John,\n\n"
        "Thank you so much — we received your payment and everything is all "
        "caught up on our end. We really appreciate it.\n\n"
        "It's always a pleasure working with you and the Kimono crew. If there's "
        "ever anything you need, or if something doesn't look right, just give us "
        "a shout.\n\n"
        "Thanks again for your business — we're grateful for it.\n\n"
        "Warmly,\n\n"
        "Miles\n"
        "Performance Supply Depot\n"
        "psdepot.com | 1-888-881-6834")

msg = MIMEText(body)
msg["From"] = f"Performance Supply Depot <{FROM}>"
msg["To"] = TO
msg["Cc"] = CC
msg["Bcc"] = BCC
msg["Subject"] = SUBJECT

try:
    s = smtplib.SMTP(HOST, PORT, timeout=30)
    s.starttls()
    s.login(FROM, PASSWORD)
    s.sendmail(FROM, [TO, CC, BCC], msg.as_string())
    s.quit()
    print("SENT_THANKYOU_OK")
except Exception as e:
    print(f"FAILED: {e}")
