#!/usr/bin/env python3
"""
Order inbox checker — poll BOTH inbound inboxes (Gmail + Hostinger) for new,
non-bounce emails. Dedupes by Message-ID via a state file.

Outputs new emails as JSON (one per line), or prints "NO_NEW_EMAIL".

Run on a cron (e.g. every 15 min). The caller (Miles) reads the output, parses
any order emails, and fires the invoice via fire_invoice.

Bounces (mailer-daemon / Delivery Status Notification) are ignored so a trigger
doesn't fire on the ~125 old Gmail DSNs.
"""
import imaplib
import email
import json
import os
from email.header import decode_header
from datetime import datetime, timezone

BASE = "/root/.openclaw/workspace"
STATE_FILE = f"{BASE}/data/email_inbox_state.json"

INBOXES = [
    {
        "label": "gmail",
        "server": "imap.gmail.com",
        "user": "performancesupplydepotsales@gmail.com",
        "env": f"{BASE}/aocros/secrets/sales_smtp.env",
        "user_key": "SALES_SMTP_USER",
        "pass_key": "SALES_SMTP_PASS",
    },
    {
        "label": "hostinger",
        "server": "imap.hostinger.com",
        "user": "miles@myl0nr0s.cloud",
        "env": f"{BASE}/aocros/secrets/smtp.env",
        "user_key": "HOSTINGER_SMTP_USER",
        "pass_key": "HOSTINGER_SMTP_PASS",
    },
]


def _env(path):
    c = {}
    try:
        for line in open(path):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                c[k] = v
    except FileNotFoundError:
        pass
    return c


def _decode(s):
    if not s:
        return ""
    out = []
    for data, enc in decode_header(s):
        if isinstance(data, bytes):
            out.append(data.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(data)
    return "".join(out)


def _load_state():
    try:
        return json.load(open(STATE_FILE))
    except (FileNotFoundError, json.JSONDecodeError):
        return {"seen": []}


def _save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    json.dump(state, open(STATE_FILE, "w"), indent=2)


def _is_bounce(msg):
    frm = _decode(msg.get("From", "")).lower()
    subj = _decode(msg.get("Subject", "")).lower()
    if "mailer-daemon" in frm or "postmaster" in frm:
        return True
    if "delivery status notification" in subj or "undelivered mail" in subj \
       or "delivery failure" in subj or "returned mail" in subj:
        return True
    return False


def _body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    return part.get_payload(decode=True).decode("utf-8", errors="replace")
                except Exception:
                    return ""
    else:
        try:
            return msg.get_payload(decode=True).decode("utf-8", errors="replace")
        except Exception:
            return ""
    return ""


def _check(cfg):
    c = _env(cfg["env"])
    user = c.get(cfg["user_key"], cfg["user"])
    pw = c.get(cfg["pass_key"], "")
    if not pw:
        return []
    M = imaplib.IMAP4_SSL(cfg["server"], 993)
    M.login(user, pw)
    M.select("INBOX")
    typ, data = M.search(None, "UNSEEN")
    ids = data[0].split() if data[0] else []
    out = []
    for num in ids:
        typ, d = M.fetch(num, "(BODY.PEEK[])")
        if typ != "OK":
            continue
        msg = email.message_from_bytes(d[0][1])
        if _is_bounce(msg):
            continue
        mid = msg.get("Message-ID") or f"<{num.decode()}@{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}>"
        out.append({
            "message_id": mid,
            "from": _decode(msg.get("From", "")),
            "subject": _decode(msg.get("Subject", "")),
            "date": msg.get("Date", ""),
            "body": _body(msg)[:4000],
            "inbox": cfg["label"],
        })
    M.logout()
    return out


def main():
    state = _load_state()
    seen = set(state.get("seen", []))
    new = []
    for cfg in INBOXES:
        try:
            for e in _check(cfg):
                if e["message_id"] in seen:
                    continue
                seen.add(e["message_id"])
                new.append(e)
        except Exception as ex:
            new.append({"error": str(ex), "inbox": cfg["label"]})
    state["seen"] = sorted(seen)[-2000:]  # cap the state file
    _save_state(state)

    if not new:
        print("NO_NEW_EMAIL")
    else:
        for e in new:
            print(json.dumps(e))


if __name__ == "__main__":
    main()
