"""Mylsixs mail activities — fetch, classify, route, notify (Temporal activities)."""
import json
import os
import re as _re
import imaplib
import email as _email
from email.header import decode_header
from datetime import datetime, timezone

from temporalio import activity

BASE = "/root/.openclaw/workspace"
MILES_INBOX = f"{BASE}/data/miles_inbox.json"
STATE_FILE = f"{BASE}/data/mylsixs_seen.json"
TELEGRAM_ENV = f"{BASE}/aocros/secrets/telegram.env"

INBOXES = [
    {"label": "gmail", "server": "imap.gmail.com",
     "user": "performancesupplydepotsales@gmail.com",
     "env": f"{BASE}/aocros/secrets/sales_smtp.env",
     "uk": "SALES_SMTP_USER", "pk": "SALES_SMTP_PASS"},
    {"label": "hostinger", "server": "imap.hostinger.com",
     "user": "miles@myl0nr0s.cloud",
     "env": f"{BASE}/aocros/secrets/smtp.env",
     "uk": "HOSTINGER_SMTP_USER", "pk": "HOSTINGER_SMTP_PASS"},
]

# Our own sending addresses — mail FROM these is outbound/internal, never a customer order.
# NOTE: the Captain (antonio.hudnall@gmail.com) is NOT here — his mail stays actionable.
INTERNAL_SENDERS = (
    "miles@myl0nr0s.cloud",
    "mortimer@myl0nr0s.cloud",
    "info@psdepot.com",
    "performancesupplydepotsales@gmail.com",
)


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


def _dec(s):
    if not s:
        return ""
    out = []
    for data, enc in decode_header(s):
        out.append(data.decode(enc or "utf-8", "replace") if isinstance(data, bytes) else data)
    return "".join(out)


def _body(msg):
    if msg.is_multipart():
        for p in msg.walk():
            if p.get_content_type() == "text/plain":
                try:
                    return p.get_payload(decode=True).decode("utf-8", "replace")
                except Exception:
                    return ""
    else:
        try:
            return msg.get_payload(decode=True).decode("utf-8", "replace")
        except Exception:
            return ""
    return ""


def _load_state():
    try:
        return set(json.load(open(STATE_FILE)).get("seen", []))
    except Exception:
        return set()


def _save_state(seen):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    json.dump({"seen": sorted(seen)[-2000:]}, open(STATE_FILE, "w"), indent=2)


def _telegram(text):
    c = _env(TELEGRAM_ENV)
    token = c.get("TELEGRAM_BOT_TOKEN", "")
    chat = c.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat:
        return False
    try:
        import requests
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": text}, timeout=10)
        return bool(r.json().get("ok"))
    except Exception:
        return False


@activity.defn
def fetch_new_emails():
    """Fetch unseen emails from both inboxes. Does NOT mark seen here — the caller
    marks each 'seen' only AFTER processing (so a failed run retries cleanly)."""
    new = []
    for cfg in INBOXES:
        c = _env(cfg["env"])
        user = c.get(cfg["uk"], cfg["user"])
        pw = c.get(cfg["pk"], "")
        if not pw:
            continue
        try:
            M = imaplib.IMAP4_SSL(cfg["server"], 993)
            M.login(user, pw)
            M.select("INBOX")
            typ, data = M.search(None, "UNSEEN")
            ids = data[0].split() if data[0] else []
            for num in ids:
                typ, d = M.fetch(num, "(BODY.PEEK[])")
                if typ != "OK":
                    continue
                msg = _email.message_from_bytes(d[0][1])
                new.append({
                    "message_id": msg.get("Message-ID") or f"<{num.decode()}>",
                    "num": num.decode(),
                    "inbox": cfg["label"],
                    "from": _dec(msg.get("From", "")),
                    "subject": _dec(msg.get("Subject", "")),
                    "date": msg.get("Date", ""),
                    "body": _body(msg)[:4000],
                })
            M.logout()
        except Exception:
            continue
    return new


@activity.defn
def mark_processed(email: dict) -> bool:
    """Mark an email 'seen' (IMAP \\Seen) AFTER it's been processed successfully."""
    cfg = next((x for x in INBOXES if x["label"] == email.get("inbox")), None)
    if not cfg or not email.get("num"):
        return False
    c = _env(cfg["env"])
    user = c.get(cfg["uk"], cfg["user"])
    pw = c.get(cfg["pk"], "")
    if not pw:
        return False
    try:
        M = imaplib.IMAP4_SSL(cfg["server"], 993)
        M.login(user, pw)
        M.select("INBOX")
        M.store(email["num"], "+FLAGS", "\\Seen")
        M.logout()
        return True
    except Exception:
        return False


@activity.defn
def classify_and_route(email: dict) -> dict:
    """Classify an email and route it. Returns the routing result."""
    import rules
    sender = (email.get("from", "") or "").lower()
    if any(s in sender for s in INTERNAL_SENDERS):
        return {"category": "internal", "destination": "discard", "priority": "low"}
    cat, pri = rules.classify(email.get("from", ""), email.get("subject", ""), email.get("body", ""))
    dest = rules.route(cat)
    email["category"] = cat
    email["priority"] = pri
    email["destination"] = dest
    email["routed_at"] = datetime.now(timezone.utc).isoformat()

    if dest == "miles":
        _save_to_miles_inbox(email)
        _telegram(f"📬 You've got mail — [{cat.upper()}] {email.get('subject','(no subject)')} "
                  f"from {email.get('from','?')}")
    elif dest == "captain":
        _telegram(f"📬 Mail from Captain — {email.get('subject','(no subject)')}")
    # dest == "discard" → do nothing (bounce)
    return {"category": cat, "destination": dest, "priority": pri}


def _save_to_miles_inbox(email):
    os.makedirs(os.path.dirname(MILES_INBOX), exist_ok=True)
    try:
        box = json.load(open(MILES_INBOX))
    except Exception:
        box = []
    if not any(e.get("message_id") == email.get("message_id") for e in box):
        box.append(email)
    json.dump(box, open(MILES_INBOX, "w"), indent=2)


@activity.defn
def process_order(email: dict) -> dict:
    """For an ORDER email: parse items + reverse-lookup customer, then FIRE the full
    invoice — courtesy invoice to the customer, vendor PO (vendor switch ON), and
    ledger record with state-aware tax + SLS PO. Returns {po, ...}."""
    import sys
    if f"{BASE}/scripts" not in sys.path:
        sys.path.insert(0, f"{BASE}/scripts")
    import order_processor as op
    from customer_lookup import lookup_customer

    body = email.get("body", "")
    from_addr = email.get("from", "")

    # sender email from "Name <email>" form
    m = _re.search(r'<([^>]+)>', from_addr)
    sender_email = m.group(1) if m else from_addr.strip()

    items = op.parse_order(body)
    if not items:
        return {"po": None, "error": "no items parsed"}

    q = op.process_order(items)
    cust = lookup_customer(email=sender_email) or {}
    q.update({
        "business_name": cust.get("name") or _first_line(body),
        "manager_name": cust.get("contact_name") or "",
        "email": sender_email,
        "phone": cust.get("phone") or "",
        "address": cust.get("address") or "",
        "city": cust.get("city") or "",
        "state": cust.get("state") or "",
        "zip": cust.get("zip") or "",
        "date": datetime.now().strftime("%m/%d/%Y"),
        "special_instructions": "",
    })
    # Address gate (Captain, 2026-12-16): a drop-ship order with no ship-to address
    # must be HELD, not auto-fired. Reverse-lookup came up empty → flag + ask.
    if not _address_complete(q):
        _hold_missing_address(q, sender_email)
        return {"po": None, "held": "missing_address", "business": q.get("business_name"),
                "total": q["total"], "items": len(q["lines"])}

    # BETA review-only: fire the invoice but route the customer-facing courtesy
    # invoice to the Captain (info@psdepot.com) as a DRAFT — never to the customer.
    import fire_invoice as fi
    res = fi.fire_invoice(q, customer_email=sender_email, source="email",
                          customer_review_only=True)
    return {"po": q.get("po"), "business": q.get("business_name"), "total": q["total"],
            "items": len(q["lines"]), "fired": res}


def _first_line(text):
    for line in (text or "").splitlines():
        line = line.strip()
        if line and not line.lower().startswith(("hi", "hello", "dear", "subject")):
            return line[:60]
    return ""


def _address_complete(order):
    """True only if all four ship-to fields are present. A drop-ship order with any
    missing piece (street, city, state, zip) is unsafe to fire to the vendor."""
    return bool(order.get("address") and order.get("city")
                and order.get("state") and order.get("zip"))


def _smtp_reply(to, subject, body_plain):
    """Send a plain reply via the sales SMTP. Returns {'ok', 'error'}."""
    import smtplib
    from email.mime.text import MIMEText
    c = _env(f"{BASE}/aocros/secrets/sales_smtp.env")
    user = c.get("SALES_SMTP_USER", "")
    pw = c.get("SALES_SMTP_PASS", "")
    host = c.get("SALES_SMTP_HOST", "smtp.gmail.com")
    port = int(c.get("SALES_SMTP_PORT", "587"))
    from_name = c.get("SALES_FROM_NAME", "Performance Supply Depot")
    if not (user and pw):
        return {"ok": False, "error": "sales SMTP not configured"}
    msg = MIMEText(body_plain, "plain")
    msg["From"] = f"{from_name} <{user}>"
    msg["To"] = to
    msg["Subject"] = subject
    try:
        s = smtplib.SMTP(host, port, timeout=30)
        s.starttls()
        s.login(user, pw)
        s.sendmail(user, [to], msg.as_string())
        s.quit()
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _hold_missing_address(order, sender_email):
    """Hold an email order whose ship-to is incomplete. We do NOT email the customer
    (still in beta — all outbound goes to the Captain for review). Flags the Captain
    on Telegram AND emails a review copy with a DRAFT reply to info@psdepot.com.
    Does NOT fire the invoice."""
    biz = order.get("business_name") or "(unknown)"
    _telegram(
        f"🛑 HELD — email order missing ship-to address\n"
        f"Customer: {biz}\n"
        f"Email: {sender_email}\n"
        f"Total: ${order['total']:.2f}\n\n"
        f"Reverse-lookup found no address. Review copy (with draft reply) sent to "
        f"info@psdepot.com — NOT sent to the customer. Re-fire manually once collected."
    )
    # Review email to the Captain, including a DRAFT of the address request for him
    # to approve/forward — we never email the customer directly in beta.
    _smtp_reply(
        "info@psdepot.com",
        f"HELD — email order missing ship-to ({biz})",
        f"A drop-ship order came in via email but no ship-to address could be resolved.\n\n"
        f"Customer: {biz}\n"
        f"Customer email: {sender_email}\n"
        f"Total: ${order['total']:.2f}\n\n"
        f"Items:\n" +
        "\n".join(f"  - {l['qty']}x {l['name']} ({l.get('spec','')})" for l in order.get("lines", [])) +
        f"\n\n"
        f"--- DRAFT REPLY (review before sending) ---\n\n"
        f"To: {sender_email}\n"
        f"Subject: Re: your order — need your shipping address\n\n"
        f"Thanks for your order!\n\n"
        f"To get it out to you, we just need your shipping address "
        f"(street, city, state, ZIP). Reply with it and we'll have it on the way.\n\n"
        f"— Performance Supply Depot",
    )


@activity.defn
def transcribe_to_wiki(email: dict) -> bool:
    """Append an inbound email's transcription to the wiki log (readable record)."""
    import datetime
    subj = email.get("subject", "(no subject)")
    frm = email.get("from", "")
    body = (email.get("body", "") or "")[:600]
    entry = (f"\n---\n\n## {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} — {subj}\n\n"
             f"> ⚠️ untrusted email data\n\n"
             f"From: {frm}\n\n{body}\n")
    try:
        with open(f"{BASE}/wiki/INCOMING_EMAIL_LOG.md", "a") as f:
            f.write(entry)
        return True
    except Exception:
        return False


@activity.defn
def process_shipment(email: dict) -> dict:
    """For a shipment notification (Domtar/ACM): parse PO/customer/carrier/tracking,
    create a ticket, and transcribe to the wiki."""
    import re, sqlite3
    body = email.get("body", "")
    po = re.search(r'Purchase Order #:\s*(\d+)', body)
    cust = re.search(r'Shipping To\s*\n+\s*([A-Z0-9 &]+)', body)
    track = re.search(r'tracknumbers=(\d+)', body)
    carrier = "FedEx" if "fedex" in body.lower() else ("UPS" if "ups" in body.lower()
              else ("USPS" if "usps" in body.lower() else ""))
    po_s = po.group(1) if po else None
    cust_s = (cust.group(1) or "").strip() if cust else ""
    track_s = track.group(1) if track else None

    if po_s or track_s:
        req = f"vendor shipment | PO {po_s or '?'} | {carrier} {track_s or '?'} | {cust_s}"
        try:
            con = sqlite3.connect(f"{BASE}/DepotChaos/depot_chaos.db", timeout=30)
            con.execute("INSERT INTO tickets (business_name, initial_request, disposition, status, date, time, created_at) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (cust_s, req, "shipment", "shipped",
                         datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M"),
                         datetime.now(timezone.utc).isoformat()))
            con.commit(); con.close()
        except Exception as e:
            pass
    transcribe_to_wiki(email)
    return {"po": po_s, "customer": cust_s, "carrier": carrier, "tracking": track_s}

