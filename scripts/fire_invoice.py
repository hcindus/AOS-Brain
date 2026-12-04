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


def _smtp_send(to, subject, body_plain, html=None, attachments=None, bcc="info@psdepot.com"):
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
    msg["Subject"] = subject
    rcpts = [to, bcc] if bcc else [to]
    try:
        s = smtplib.SMTP(host, port, timeout=30)
        s.starttls()
        s.login(user, pw)
        s.sendmail(user, rcpts, msg.as_string())
        s.quit()
        return {"ok": True, "to": to, "bcc": bcc}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def cost_summary_email(order):
    """Internal cost/profit summary (no vendor format) — the 'margin' email."""
    lines = order["lines"]
    po = order.get("po", "")
    ordered_items = "\n".join(f"{l['sku']} {l['name']} ({l['pack']}): {l['qty']}" for l in lines)
    profit_blocks = []
    for l in lines:
        p = l["sell"] - l["cost"]
        unit_cost = l["cost"] / l["qty"] if l["qty"] else 0
        unit_sell = l["sell"] / l["qty"] if l["qty"] else 0
        pct = round(p / l["cost"] * 100, 1) if l["cost"] else 0
        profit_blocks.append(
            f"{l['sku']} {l['name']} ({l['pack']})\nQty: {l['qty']}\nCost: ${unit_cost:.2f}\n"
            f"Sell: ${unit_sell:.2f}\nLine Profit: ${p:.2f} ({pct}%)")
    profit = "\n\n".join(profit_blocks)
    tax_pct = f"{order['tax_rate'] * 100:g}%"
    ship = f"{order.get('address','')}\n{order.get('city','')}, {order.get('state','')} {order.get('zip','')}"
    return f"""Performance Supply Depot LLC
psdepot.com • 888-881-6834 • info@psdepot.com

PO Number: {po}

COST / PROFIT SUMMARY (INTERNAL ONLY)

Business: {order.get('business_name','')}
Manager: {order.get('manager_name','')}
Ship To: {ship}
Order Date: {order.get('date','')}

Ordered Items:
{ordered_items}

----------------------------------------
PROFIT SUMMARY
----------------------------------------
{profit}

----------------------------------------
TOTALS
----------------------------------------
Subtotal (Sell): ${order['subtotal']:.2f}
Shipping: ${order['shipping']:.2f}
Tax ({tax_pct}): ${order['tax']:.2f}
Grand Total: ${order['total']:.2f}
Total Cost: ${order['cost']:.2f}
Total Profit: ${order['margin']:.2f} ({order['margin_pct']}%)"""


def vendor_review_email(order):
    """Vendor order block for owner review (blind-drop PO)."""
    vendor = op.vendor_order_email(order)
    po = order.get("po", "")
    ship_to = order.get("business_name") or order.get("address") or ""
    attention = order.get("manager_name") or ""
    parts = [f"Performance Supply Depot LLC — VENDOR ORDER (FOR REVIEW)\n\nPO Number: {po}\nShip To: {ship_to}\nAttention: {attention}\n"]
    if vendor.get("domtar"):
        d = vendor["domtar"]
        parts.append(f"DOMTAR → to {d['to']} (cc {d['cc']})\nSubject: {d['subject']}\n\n{d['body']}")
    if vendor.get("acm"):
        parts.append("ACM items (SOAP API, not emailed):")
        for l, desc in vendor["acm"]:
            parts.append(f"  - {desc}  Qty {l['qty']}")
    return "\n\n".join(parts)


def fire_invoice(order, customer_email=None, send_vendor_to_review=True):
    """Fire the three order emails. `order` must have 'lines' + customer fields.
    Returns {'po', 'cost_summary', 'vendor', 'customer'}."""
    # 1. Assign SLS PO (idempotent)
    if not order.get("po"):
        order["po"] = op._next_po()
    po = order["po"]

    results = {}

    # 2. Cost summary → owner
    r = _smtp_send(OWNER_EMAIL, f"Cost Summary — PO {po}", cost_summary_email(order))
    results["cost_summary"] = r

    # 3. Vendor review → owner (+ blind-drop to vendor if enabled)
    if send_vendor_to_review:
        r = _smtp_send(OWNER_EMAIL, f"Vendor Order (review) — PO {po}", vendor_review_email(order))
        results["vendor"] = r
    if op.vendor_emails_enabled():
        vendor = op.vendor_order_email(order)
        if vendor.get("domtar"):
            d = vendor["domtar"]
            r = _smtp_send(d["to"], d["subject"], d["body"], bcc=OWNER_EMAIL)
            results["vendor_blind_drop"] = r

    # 4. Customer courtesy invoice (thank-you + HTML + PDF), references SLS PO
    if customer_email:
        body = op.customer_email(order)
        html = op.courtesy_invoice_html(order)
        pdf = f"/tmp/invoice_{po}.pdf"
        try:
            op.courtesy_invoice_pdf(order, pdf)
        except Exception:
            pdf = None
        r = _smtp_send(customer_email, f"Courtesy Invoice — PO {po}", body,
                       html=html, attachments=[pdf] if pdf else None)
        results["customer"] = r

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
