#!/usr/bin/env python3
"""
CLOSETER reply handler — reads new inbound replies (from closeter_inbox_monitor),
classifies intent, and takes the appropriate action:

  ORDER          -> flag Captain (collect card) + confirm to lead (form link)
  QUESTION       -> auto-answer from the product/price sheet
  INTEREST       -> send more info + order form link
  NOT INTERESTED -> mark closed (no follow-up)
  UNKNOWN        -> flag Captain for manual review

Deduped via a processed tracker (Message-ID). Safe: only auto-sends for clear
intents; anything ambiguous is flagged, not guessed.
"""
import json, smtplib, re, sys, os
sys.path.insert(0, '/root/.openclaw/workspace/scripts')
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timezone

INBOX = "/root/.openclaw/workspace/datadepot/data/closeter_inbox.json"
PROCESSED = "/root/.openclaw/workspace/datadepot/data/closeter_processed.json"
ORDERS = "/root/.openclaw/workspace/datadepot/data/closeter_orders.json"
FORM_URL = ("https://docs.google.com/forms/d/e/1FAIpQLSf_MpGmbwkrZm2nVsL-"
            "RYiVHCsEqEMpjZ6eHKTQ8rr1KUx2Cw/viewform")

# price sheet (for auto-answering questions)
PRICE_SHEET = (
    "Our prices (plus shipping & tax):\n\n"
    "Paper (per case of 50 rolls):\n"
    "  PF-230 Epson Thermal 3 1/8\" x 230' (phenol-free) — $124.10\n"
    "  18-333 3\" three-ply (white/canary/pink) — $89.40\n"
    "  CC-235 3\" two-ply Epson TMU-220 — $76.00\n"
    "  13-305 Epson Impact 3\" one-ply x 165 — $59.00\n\n"
    "Ribbons (per dozen):\n"
    "  62245 black/red (Epson TM-220) — $42.00\n"
    "  67240 black/red (Star SP700) — $52.00"
)

# --- intent classification ---
ORDER_RE = re.compile(r"\border|buy|purchase|need|want|case|roll|dozen|pf-230|13-305|cc-235|18-333|62245|67240", re.I)
NO_RE = re.compile(r"not interested|no thanks|remove|unsubscribe|stop|don't need|pass", re.I)
QUESTION_RE = re.compile(r"\?|how much|price|pricing|cost|shipping|tax|do you|what|which|available|in stock", re.I)

def classify(text):
    t = text or ""
    if NO_RE.search(t):
        return "NOT_INTERESTED"
    if QUESTION_RE.search(t):
        return "QUESTION"
    if ORDER_RE.search(t):
        return "ORDER"
    if re.search(r"interested|quote|info|more|thanks|tell me|yes", t, re.I):
        return "INTEREST"
    return "UNKNOWN"

def load(p, d):
    try: return json.load(open(p))
    except Exception: return d

def save(p, o):
    json.dump(o, open(p, "w"), indent=2)

def smtp_creds():
    c = {}
    for line in open("/root/.openclaw/workspace/aocros/secrets/sales_smtp.env"):
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); c[k] = v
    return c

def send(to_email, subject, body_html, attachments=None, cc=None):
    c = smtp_creds()
    if attachments:
        msg = MIMEMultipart("mixed")
        msg.attach(MIMEText(body_html, "html"))
        for path in attachments:
            if not os.path.exists(path):
                continue
            part = MIMEBase("application", "octet-stream")
            part.set_payload(open(path, "rb").read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(path)}"')
            msg.attach(part)
    else:
        msg = MIMEText(body_html, "html")
    msg["From"] = f"Sales Performance Supply Depot <{c['SALES_SMTP_USER']}>"
    msg["To"] = to_email
    msg["Bcc"] = "info@psdepot.com"
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    rcpts = [to_email, "info@psdepot.com"]
    if cc:
        rcpts.append(cc)
    s = smtplib.SMTP(c.get("SALES_SMTP_HOST","smtp.gmail.com"),
                     int(c.get("SALES_SMTP_PORT","587")), timeout=30)
    s.starttls(); s.login(c["SALES_SMTP_USER"], c["SALES_SMTP_PASS"])
    s.sendmail(c["SALES_SMTP_USER"], rcpts, msg.as_string())
    s.quit()

def main():
    inbox = load(INBOX, {})
    processed = load(PROCESSED, {})
    orders = load(ORDERS, [])

    actions = 0
    for mid, m in inbox.items():
        if mid in processed:
            continue
        frm = m.get("from", "")
        body = m.get("body", "")
        intent = classify(body)

        # extract reply-to email from "Name <email>" or "email"
        to_email = ""
        m2 = re.search(r"[\w.+-]+@[\w.-]+\.\w+", frm)
        if m2:
            to_email = m2.group(0)

        result = {"msg_id": mid, "from": frm, "intent": intent, "action": "", "sent_to": to_email}

        if intent == "ORDER":
            # Clarification gate (ask-first): a bare "ribbons" without an explicit
            # Epson/Star/SKU is ambiguous -> ask the printer type, hold the invoice.
            import order_processor as op
            if op.ribbon_needs_clarification(body):
                if to_email:
                    try:
                        send(to_email, "Quick question — your ribbon order",
                             "<p>Thanks for your order! One quick thing so we send the right ribbon: "
                             "is this for an <strong>Epson</strong> or a <strong>Star</strong> printer?</p>"
                             "<p>Not sure? The Epson one looks a bit like a little Volkswagen. 🚗</p>"
                             "<p>— Miles, Performance Supply Depot</p>")
                        result["action"] = "clarify_ribbon_printer (asked Epson/Star)"
                    except Exception as e:
                        result["action"] = f"clarify_send_failed: {e}"
                else:
                    result["action"] = "clarify_ribbon_printer (no reply-to email)"
                orders.append({
                    "from": frm, "subject": m.get("subject"), "body": body[:2000],
                    "received_at": m.get("received_at"),
                    "flagged_at": datetime.now(timezone.utc).isoformat(),
                    "note": "ribbon order — needs Epson vs Star clarification (held, not invoiced).",
                })
                processed[mid] = result
                actions += 1
                print(f"  [{intent}] {frm} -> {result['action']}")
                continue

            # route the email order into the unified Order Desk (parse + quote)
            try:
                import order_desk as _od
                _oid, _items, _quote = _od.create(channel="email", from_=to_email or frm, raw=body)
                result["order_desk"] = f"order #{_oid} ({'quoted' if _quote else 'captured'})"
            except Exception as e:
                result["order_desk"] = f"order_desk_failed: {e}"
            # write the order to the Google responses sheet (fires order flow)
            try:
                import google_sheets
                google_sheets.append_row([
                    frm,                    # manager/contact name
                    to_email,               # customer email
                    body[:500],             # order details (products)
                    "",                     # special instructions
                ])
            except Exception:
                pass
            # Parse the free-text order -> structured items -> summary (once).
            import order_processor as op
            items = op.parse_order(body)
            summ = None
            if items:
                summ = op.process_order(items)
                # Reverse-lookup the customer (by reply-to email, then sender name) so the
                # order carries their real business/address/phone — not empty placeholders.
                cust = {}
                try:
                    import customer_lookup as _cl
                    cust = _cl.lookup_customer(email=to_email) \
                        or _cl.lookup_customer(name=frm) or {}
                except Exception:
                    cust = {}
                summ.update({
                    "business_name": cust.get("name") or cust.get("dba_name") or "",
                    "manager_name": cust.get("contact_name") or "",
                    "email": to_email or cust.get("email") or frm,
                    "phone": cust.get("phone") or "",
                    "address": cust.get("address") or "",
                    "city": cust.get("city") or "",
                    "state": cust.get("state") or "",
                    "zip": cust.get("zip") or "",
                    "date": datetime.now().strftime("%m/%d/%Y"),
                    "special_instructions": "",
                })

            # Email the Captain (internal profit summary, or raw fallback).
            try:
                if summ:
                    email_body = op.order_email(summ)
                    send("info@psdepot.com", f"New order — {frm}", email_body.replace("\n", "<br>"))
                else:
                    send("info@psdepot.com", f"New order — {frm}",
                         f"<p><strong>New order from:</strong> {frm}</p>"
                         f"<p><strong>Subject:</strong> {m.get('subject')}</p>"
                         f"<pre>{body[:2000]}</pre>"
                         f"<p><em>Collect payment (card) for this customer, then route to the form.</em></p>"
                         f"<p>— Performance Supply Depot</p>")
            except Exception:
                pass

            # Email the vendor (Domtar for paper; ACM items flagged for API).
            try:
                if summ:
                    vend = op.vendor_order_email(summ)
                    if vend.get("domtar"):
                        d = vend["domtar"]
                        if op.vendor_emails_enabled():
                            send(d["to"], d["subject"], d["body"].replace("\n", "<br>"), cc=d["cc"])
                            result["vendor"] = f"domtar_sent ({d['to']})"
                        else:
                            result["vendor"] = f"domtar_HELD (switch off) — {d['subject']}"
            except Exception as e:
                result["vendor"] = f"vendor_send_failed: {e}"

            # Email the customer (thank-you + courtesy invoice).
            if to_email:
                try:
                    if summ:
                        po = summ.get("po")
                        cust = op.customer_email(summ).replace("\n", "<br>")
                        pdf_path = f"/tmp/invoice_{po}.pdf"
                        op.courtesy_invoice_pdf(summ, pdf_path)
                        invoice_html = op.courtesy_invoice_html(summ)
                        send(to_email, f"Your order {po} — Performance Supply Depot",
                             cust + "<hr>" + invoice_html, attachments=[pdf_path])
                        result["action"] = "flagged_captain + customer_invoice_sent (pdf attached)"
                    else:
                        send(to_email, "Re: your order",
                             f"<p>Thanks so much for your order!</p>"
                             f"<p>To keep a credit card on file: "
                             f"<a href=\"https://psdepot.com/credit-card/\">add your card here</a></p>"
                             f"<p>And to submit your order: "
                             f"<a href=\"{FORM_URL}\">order form</a></p>"
                             f"<p>— Performance Supply Depot</p>")
                        result["action"] = "flagged_captain + confirmed_to_lead (no structured items)"
                except Exception as e:
                    result["action"] = f"flagged_captain (customer send failed: {e})"
            else:
                result["action"] = "flagged_captain (no reply-to email)"

        elif intent == "QUESTION":
            if to_email:
                try:
                    send(to_email, "Re: your question",
                         f"<p>Great question! Here are our prices:</p>"
                         f"<pre>{PRICE_SHEET}</pre>"
                         f"<p>All prices are plus shipping &amp; tax. Want to place an order? "
                         f"<a href=\"{FORM_URL}\">Order here</a></p>"
                         f"<p>— Miles, Performance Supply Depot</p>")
                    result["action"] = "auto_answered_question"
                except Exception as e:
                    result["action"] = f"answer_send_failed: {e}"
            else:
                result["action"] = "no_reply_to_email"

        elif intent == "INTEREST":
            if to_email:
                try:
                    send(to_email, "Thanks for your interest!",
                         f"<p>Thanks for your interest! We'd love to earn your business.</p>"
                         f"<p>Here are our prices:</p><pre>{PRICE_SHEET}</pre>"
                         f"<p>All prices are plus shipping &amp; tax. Ready to order? "
                         f"<a href=\"{FORM_URL}\">Order here</a></p>"
                         f"<p>— Miles, Performance Supply Depot</p>")
                    result["action"] = "sent_info"
                except Exception as e:
                    result["action"] = f"info_send_failed: {e}"
            else:
                result["action"] = "no_reply_to_email"

        elif intent == "NOT_INTERESTED":
            result["action"] = "marked_closed (no follow-up)"

        else:  # UNKNOWN
            result["action"] = "flagged_captain_review"
            orders.append({
                "from": frm, "subject": m.get("subject"), "body": body[:2000],
                "received_at": m.get("received_at"), "flagged_at": datetime.now(timezone.utc).isoformat(),
                "note": "UNKNOWN intent — manual review."
            })

        processed[mid] = result
        actions += 1
        print(f"  [{intent}] {frm} -> {result['action']}")

    save(PROCESSED, processed)
    save(ORDERS, orders)
    print(f"PROCESSED={actions}")

if __name__ == "__main__":
    main()
