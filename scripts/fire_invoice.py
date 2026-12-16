#!/usr/bin/env python3
"""
fire_invoice — orchestrate the THREE order emails from one order dict, all on one SLS- PO.

  1. Cost/profit summary  → info@psdepot.com   (internal margin)
  2. Vendor order (review) → info@psdepot.com   (blind-drop PO for review; vendor copy if enabled)
  3. Customer courtesy invoice → customer       (thank-you + PDF, references the SLS- PO)

Reuses order_processor (the Google-Sheet port) — no re-implementation.

Usage:
  python3 fire_invoice.py --business "Riley's" --items 'PF-230:1' --email antonio.hudnall@gmail.com
"""
import os
import sys
import json
import smtplib
import argparse
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

sys.path.insert(0, "/root/.openclaw/workspace/scripts")
import order_processor as op

BASE = "/root/.openclaw/workspace"
SMTP_ENV = f"{BASE}/aocros/secrets/sales_smtp.env"
OWNER_EMAIL = "info@psdepot.com"


def _creds():
    c = {}
    try:
        for line in open(SMTP_ENV):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                c[k] = v
    except FileNotFoundError:
        pass
    return c


def _smtp_send(to, subject, body_plain, html=None, attachments=None, bcc="info@psdepot.com", cc=None):
    """Send one email. Returns {'ok', 'error'}."""
    c = _creds()
    user = c.get("SALES_SMTP_USER", "")
    pw = c.get("SALES_SMTP_PASS", "")
    host = c.get("SALES_SMTP_HOST", "smtp.gmail.com")
    port = int(c.get("SALES_SMTP_PORT", "587"))
    from_name = c.get("SALES_FROM_NAME", "Performance Supply Depot")
    if not (user and pw):
        return {"ok": False, "error": "sales SMTP not configured"}

    if html or attachments:
        msg = MIMEMultipart("mixed")
        msg.attach(MIMEText(body_plain, "plain"))
        if html:
            msg.attach(MIMEText(html, "html"))
        for p in (attachments or []):
            if not (p and os.path.exists(p)):
                continue
            part = MIMEApplication(open(p, "rb").read(), Name=os.path.basename(p))
            part["Content-Disposition"] = f'attachment; filename="{os.path.basename(p)}"'
            msg.attach(part)
    else:
        msg = MIMEText(body_plain, "plain")

    msg["From"] = f"{from_name} <{user}>"
    msg["To"] = to
    msg["Bcc"] = bcc
    if cc:
        msg["Cc"] = ", ".join(cc)
    msg["Subject"] = subject
    rcpts = [to, bcc] if bcc else [to]
    if cc:
        rcpts.extend(cc)
    rcpts = list(dict.fromkeys([r for r in rcpts if r]))
    try:
        s = smtplib.SMTP(host, port, timeout=30)
        s.starttls()
        s.login(user, pw)
        s.sendmail(user, rcpts, msg.as_string())
        s.quit()
        return {"ok": True, "to": to, "bcc": bcc, "cc": cc or []}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def fire_invoice(order, customer_email=None, source="manual", customer_review_only=False):
    """Fire the order emails — SAME flow as CLOSETER (closeter_reply_handler.py ORDER):
    1. Summary = order_processor.order_email (profit + totals + vendor format at bottom) → info@psdepot.com
    2. Vendor blind-drop PO → vendor (if switch ON) + review copy → info@psdepot.com
    3. Customer courtesy invoice → customer (references the SLS- PO)

    `source` is the order origin: "voice" (phone), "email" (CLOSETER), or "manual" (Captain).
    It's stamped on the summary so the Captain can tell auto-generated vs. human-entered.
    Returns {'po', 'summary', 'vendor', 'customer'}."""
    # 1. Apply state-aware tax (CA = taxable, out-of-state = 0%), then assign SLS PO + build summary.
    op.apply_state_tax(order)
    body = op.order_email(order)  # sets order['po'] = SLS-MMDDYY###
    po = order["po"]
    results = {}

    # Auto-mint the payment link from the FINALIZED order (subtotal + tax + shipping)
    # for EVERY order, not just ones with a customer email. Single source of truth —
    # the link amount always matches the invoice total. No caller must ask for it.
    if not order.get("payment_url"):
        try:
            order["payment_url"] = op.mint_payment_link(order)
        except Exception as e:
            print("[payment] mint failed:", e)

    # Bookkeeper's ledger — record the finalized order (state-aware totals + PO).
    try:
        import order_desk as _od
        _od.record_invoice(order, source=source, status="invoiced")
    except Exception as e:
        print("[ledger] record failed:", e)

    if order.get("payment_url"):
        body += f"\nPayment link: {order['payment_url']}\n"

    body = f"Source: {source}\n{body}"
    biz = order.get('business_name','') or order.get('manager_name','') or 'customer'
    subj = f"Customer Order — {biz} — PO {po} [{source.upper()}]"
    results["summary"] = _smtp_send(OWNER_EMAIL, subj, body)

    # 2. Vendor blind-drop PO → vendor (if enabled) + review copy to info@psdepot.com
    vendor = op.vendor_order_email(order)
    if vendor.get("domtar"):
        d = vendor["domtar"]
        if op.vendor_emails_enabled():
            results["vendor"] = _smtp_send(d["to"], d["subject"], d["body"], bcc=OWNER_EMAIL,
                                           cc=[d["cc"]] if d.get("cc") else None)
        else:
            results["vendor_review"] = _smtp_send(OWNER_EMAIL, f"Vendor PO (held for review) — {po}", d["body"])
    if vendor.get("acm"):
        a = vendor["acm"]
        if op.vendor_emails_enabled():
            results["vendor_acm"] = _smtp_send(a["to"], a["subject"], a["body"], bcc=OWNER_EMAIL,
                                               cc=[a["cc"]] if a.get("cc") else None)
        else:
            results["vendor_acm_review"] = _smtp_send(OWNER_EMAIL, f"Vendor PO (held for review) — {po}", a["body"])

    # 3. Customer courtesy invoice (thank-you + HTML + PDF), references SLS PO
    #    In beta, customer_review_only=True routes this to the Captain (info@psdepot.com)
    #    as a DRAFT instead of emailing the customer directly.
    if customer_email or customer_review_only:
        cust = op.customer_email(order)
        html = op.courtesy_invoice_html(order)
        cc = op.owner_cc_emails(order)
        # Auto-mint the payment link from the finalized order so it ALWAYS matches the
        # invoice total (single source of truth) — no caller-supplied payment_url drift.
        if not order.get("payment_url"):
            try:
                order["payment_url"] = op.mint_payment_link(order)
            except Exception as e:
                print("[payment] mint failed:", e)
        if order.get("payment_url"):
            pay = order["payment_url"]
            cust += f"\n\nComplete your payment online: {pay}\n"
            html += (f'<div style="margin-top:20px">'
                     f'<a href="{pay}" style="display:inline-block;background:#2d5a87;color:#fff;'
                     f'padding:13px 30px;border-radius:8px;text-decoration:none;font-weight:bold;'
                     f'font-size:15px">Pay Now</a></div>')
        pdf = f"/tmp/invoice_{po}.pdf"
        try:
            op.courtesy_invoice_pdf(order, pdf)
        except Exception:
            pdf = None
        if customer_review_only:
            # Beta review-only: send the DRAFT to the Captain, never the customer.
            dest = OWNER_EMAIL
            subj = f"DRAFT — Courtesy Invoice — PO {po} (review before sending)"
            cust = (f"REVIEW ONLY — do not forward to the customer yet.\n\n"
                    f"Intended recipient: {customer_email or '(none)'}\n\n"
                    f"--- DRAFT CUSTOMER EMAIL ---\n\n" + cust)
            results["customer"] = _smtp_send(dest, subj, cust,
                                             html=html, attachments=[pdf] if pdf else None)
        else:
            results["customer"] = _smtp_send(customer_email, f"Courtesy Invoice — PO {po}", cust,
                                             html=html, attachments=[pdf] if pdf else None, cc=cc)

    return {"po": po, **results}


# --- CLI / test ---
def _order_from(items_spec, business, name, email, address, city, state, zip):
    items = []
    for spec in items_spec:
        sku, _, qty = spec.partition(":")
        items.append({"sku": sku.strip(), "qty": int(qty or 1)})
    o = op.process_order(items)
    o.update({
        "business_name": business, "manager_name": name, "email": email,
        "address": address, "city": city, "state": state, "zip": zip,
        "date": datetime.now().strftime("%m/%d/%Y"),
        "special_instructions": "",
    })
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--business", default="Riley's")
    ap.add_argument("--name", default="Riley")
    ap.add_argument("--email", default="antonio.hudnall@gmail.com")
    ap.add_argument("--address", default="123 Main St")
    ap.add_argument("--city", default="Fairfield")
    ap.add_argument("--state", default="CA")
    ap.add_argument("--zip", default="94534")
    ap.add_argument("--items", default="PF-230:1", help="comma list SKU:qty, e.g. PF-230:1,62245:2")
    args = ap.parse_args()

    items_spec = [s.strip() for s in args.items.split(",") if s.strip()]
    order = _order_from(items_spec, args.business, args.name, args.email,
                        args.address, args.city, args.state, args.zip)
    res = fire_invoice(order, customer_email=args.email)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
