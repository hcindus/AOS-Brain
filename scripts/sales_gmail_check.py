#!/usr/bin/env python3
"""
sales_gmail_check.py — monitor the PSD sales Gmail (performancesupplydepotsales@gmail.com)
for new vendor/order/customer emails and surface them for Telegram notification.

Domtar, POS Supply, Riverdale, TST Impreso, Labels Direct, ACM and other
vendor emails land in this account — NOT miles@ (Hostinger). This script is
the counterpart to vendor_comms.py (which watches miles@).

Output contract (mirrors vendor_comms.py `check`):
  - "NO_NEW_EMAIL"  -> nothing new to surface
  - "NEW_EMAILS:\n<sender> — <subject>" for each new actionable email

State is tracked in data/sales_gmail_state.json using Gmail UIDs.
"""

import imaplib
import ssl
import json
import os
import email
from email.header import decode_header
from pathlib import Path

WORKSPACE = Path("/root/.openclaw/workspace")
STATE_FILE = WORKSPACE / "data" / "sales_gmail_state.json"

GMAIL_IMAP = "imap.gmail.com"
GMAIL_PORT = 993
GMAIL_USER = "performancesupplydepotsales@gmail.com"
GMAIL_PASS = "nlelxrhbxinxklnp"

# senders we ALWAYS surface (vendors/partners the Captain tracks)
PRIORITY_DOMAINS = (
    "domtar", "possupply", "pos supply", "riverdale", "tstimpreso", "impreso",
    "labelsdirect", "labels direct", "acmtech", "acm technologies", "capton",
    "sam4s", "cas", "receiptco",
)

# senders we ignore (noise)
IGNORE_FROM = ("mailer-daemon", "mail delivery subsystem", "mail delivery system",
               "cron", "noreply@domtar.com",  # noreply Domtar is covered by PRIORITY? no — keep explicit below
               )


def dec(v):
    if v is None:
        return ""
    out = ""
    for p, c in decode_header(v):
        if isinstance(p, bytes):
            try:
                out += p.decode(c or "utf-8", "replace")
            except Exception:
                out += p.decode("utf-8", "replace")
        else:
            out += p
    return out


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"seen_uids": []}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def is_noise(subj, frm):
    f = frm.lower()
    s = (subj + " " + frm).lower()
    if any(x in f for x in ("mailer-daemon", "mail delivery subsystem", "mail delivery system")):
        return True
    if any(x in s for x in ("undeliverable", "undelivered", "delivery status notification",
                            "returned mail", "returned to sender")):
        return True
    if "cron" in f or "(cron daemon)" in f:
        return True
    return False


def check():
    first_run = not STATE_FILE.exists()
    state = load_state()
    seen = set(state.get("seen_uids", []))

    ctx = ssl.create_default_context()
    m = imaplib.IMAP4_SSL(GMAIL_IMAP, GMAIL_PORT, ssl_context=ctx)
    m.login(GMAIL_USER, GMAIL_PASS)
    m.select("INBOX")

    # search all messages with UIDs
    typ, data = m.uid("search", None, "ALL")
    all_uids = data[0].split() if data and data[0] else []

    new_emails = []
    for uid in all_uids:
        if uid.decode() in seen:
            continue
        typ, msgdata = m.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
        if typ != "OK" or not msgdata or msgdata[0] is None:
            continue
        hdr = email.message_from_bytes(msgdata[0][1])
        subj = dec(hdr.get("Subject"))
        frm = dec(hdr.get("From"))
        if is_noise(subj, frm):
            seen.add(uid.decode())
            continue
        # surface real email
        new_emails.append((uid.decode(), frm, subj))
        seen.add(uid.decode())

    # persist updated seen set
    state["seen_uids"] = sorted(seen)
    save_state(state)

    m.logout()

    if not new_emails or first_run:
        # First run = baseline only (avoid dumping the whole existing inbox).
        print("NO_NEW_EMAIL")
        return

    print("NEW_EMAILS:")
    for uid, frm, subj in new_emails:
        print(f"  {frm} — {subj}")


if __name__ == "__main__":
    check()
