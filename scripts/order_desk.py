#!/usr/bin/env python3
"""
Order Desk — unified, automated order pipeline.

One place that takes an order (voice/email/text) and marches it through:
  captured → quoted → confirmed → paid → vendor → fulfilled  (→ cancelled)

Only the "confirm/charge" step is human (you). Everything else auto-fires.

Usage:
  python3 order_desk.py create --channel voice --from +14155551234 --raw "2 cases PF-230"
  python3 order_desk.py list
  python3 order_desk.py advance <id> confirmed|paid|vendor|fulfilled|cancelled
"""
import json
import sqlite3
import argparse
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/root/.openclaw/workspace/scripts")
import order_processor as op

DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"

STATUSES = ["captured", "quoted", "confirmed", "paid", "vendor", "fulfilled", "shipped", "delivered", "cancelled"]


def _init():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT, channel TEXT, from_ TEXT, raw TEXT,
            items TEXT, subtotal REAL, shipping REAL, tax REAL, total REAL,
            cost REAL, margin REAL,
            customer_name TEXT, customer_email TEXT,
            status TEXT, po TEXT, vendor_notes TEXT, paid INTEGER DEFAULT 0, updated_at TEXT
        )
    """)
    # migrate older tables: add cost / margin / paid / address fields if missing
    for col, ddl in (("cost", "REAL"), ("margin", "REAL"), ("paid", "INTEGER DEFAULT 0"),
                     ("address", "TEXT"), ("city", "TEXT"), ("state", "TEXT"), ("zip", "TEXT"),
                     ("address_verified", "INTEGER DEFAULT 0"), ("address_match", "TEXT"),
                     ("tracking_number", "TEXT"), ("carrier", "TEXT")):
        try:
            cur.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl}")
        except Exception:
            pass  # already present
    con.commit()
    con.close()


def verify_address(street, city, state, zip_):
    """Geocode an address via the free US Census geocoder. Returns dict:
    {'verified': bool, 'matched': str}. 'verified' True = exact match found."""
    import urllib.request as _ur, urllib.parse as _up, json as _json
    full = " ".join(x for x in [street, city, state, zip_] if x).strip()
    if not full:
        return {"verified": False, "matched": ""}
    q = _up.urlencode({"address": full, "benchmark": "Public_AR_Current", "format": "json"})
    url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q
    try:
        req = _ur.Request(url, headers={"User-Agent": "psdepot-order-desk/1.0"})
        with _ur.urlopen(req, timeout=10) as r:
            d = _json.loads(r.read())
        matches = (d.get("result", {}) or {}).get("addressMatches", []) or []
        if matches:
            return {"verified": True, "matched": matches[0].get("matchedAddress", "")}
        return {"verified": False, "matched": ""}
    except Exception:
        return {"verified": False, "matched": ""}


def create(channel, from_, raw):
    _init()
    items = op.parse_order(raw)
    quote = op.process_order(items) if items else None
    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(
        "INSERT INTO orders (ts, channel, from_, raw, items, subtotal, shipping, tax, total, "
        "cost, margin, status, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (now, channel, from_, raw, json.dumps(items),
         quote["subtotal"] if quote else None, quote["shipping"] if quote else None,
         quote["tax"] if quote else None, quote["total"] if quote else None,
         quote["cost"] if quote else None, quote["margin"] if quote else None,
         "quoted" if quote else "captured", now))
    oid = cur.lastrowid
    con.commit()
    con.close()
    return oid, items, quote


def record_invoice(order, source="voice", status="invoiced"):
    """Write a FINALIZED (state-aware) order to the bookkeeper's ledger (orders table).
    Called from fire_invoice after tax is resolved + PO assigned. `order` is the full
    order dict (has lines, subtotal/shipping/tax/total, business/email/phone, po)."""
    _init()
    now = datetime.now(timezone.utc).isoformat()
    # Every order gets an SLS PO — assign if not already set.
    if not order.get("po"):
        order["po"] = op._next_po()
    items_json = json.dumps([
        {"sku": l["sku"], "name": l["name"], "qty": l["qty"], "sell": l["sell"], "cost": l["cost"]}
        for l in order.get("lines", [])
    ])
    con = sqlite3.connect(DB)
    cur = con.cursor()
    paid = 1 if order.get("paid") else 0
    av = verify_address(order.get("address", ""), order.get("city", ""),
                        order.get("state", ""), order.get("zip", ""))
    cur.execute(
        "INSERT INTO orders (ts, channel, from_, raw, items, subtotal, shipping, tax, total, "
        "cost, margin, customer_name, customer_email, address, city, state, zip, "
        "address_verified, address_match, status, po, paid, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (now, source, order.get("phone", ""), "",
         items_json,
         order.get("subtotal"), order.get("shipping"), order.get("tax"), order.get("total"),
         order.get("cost"), order.get("margin"),
         order.get("business_name", ""), order.get("email", ""),
         order.get("address", ""), order.get("city", ""), order.get("state", ""), order.get("zip", ""),
         1 if av["verified"] else 0, av["matched"],
         status, order.get("po", ""), paid, now))
    oid = cur.lastrowid
    con.commit()
    con.close()
    return oid


def financials():
    """Aggregate the bookkeeper's numbers: revenue, cost, margin, tax owed, shipping,
    and unpaid balance. Returns a dict keyed for reporting / the Ledger agent."""
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    def _sum(col):
        try:
            cur.execute(f"SELECT COALESCE(SUM({col}),0) FROM orders")
            return round(float(cur.fetchone()[0] or 0), 2)
        except Exception:
            return 0.0
    out = {
        "orders": 0,
        "revenue": _sum("total"),        # what we're billing (making)
        "cost": _sum("cost"),            # what we're spending (COGS)
        "margin": _sum("margin"),        # gross profit
        "tax_collected": _sum("tax"),    # sales tax owed to the state
        "shipping": _sum("shipping"),    # shipping charged to customers
    }
    try:
        cur.execute("SELECT COUNT(*) FROM orders")
        out["orders"] = cur.fetchone()[0] or 0
    except Exception:
        pass
    try:
        cur.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE paid=0")
        out["unpaid"] = round(float(cur.fetchone()[0] or 0), 2)
    except Exception:
        out["unpaid"] = 0.0
    con.close()
    return out


def advance(oid, status):
    _init()
    if status not in STATUSES:
        raise ValueError(f"bad status {status}")
    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("UPDATE orders SET status=?, updated_at=? WHERE id=?", (status, now, oid))
    con.commit()
    # auto-fire on certain transitions
    if status == "paid":
        cur.execute("SELECT po, raw, from_ FROM orders WHERE id=?", (oid,))
        _po, raw, frm = cur.fetchone() or (None, None, None)
        # mark_payment_received already handles the thank-you; here we just note it.
    con.close()
    return oid


def track(po, carrier, tracking_number):
    """Record shipment tracking on an order → status 'shipped'."""
    d = lookup_order(po=po)
    if not d:
        return {"error": f"no order {po}"}
    con = sqlite3.connect(DB)
    con.execute("UPDATE orders SET carrier=?, tracking_number=?, status='shipped', "
                "updated_at=? WHERE id=?",
                (carrier, tracking_number, datetime.now(timezone.utc).isoformat(), d["id"]))
    con.commit(); con.close()
    return {"ok": True, "po": po, "carrier": carrier, "tracking": tracking_number, "status": "shipped"}


def release_vendor_po(po):
    """Release a HELD vendor PO — blind-drop it to the vendor (Domtar) for this one order.
    Used when the Captain says "release SLS-XXXX" (vendor switch stays OFF globally)."""
    d = lookup_order(po=po)
    if not d:
        return {"ok": False, "error": f"no order found for PO {po}"}
    order = {
        "po": po,
        "business_name": d.get("customer_name", ""),
        "manager_name": "",
        "address": d.get("address", ""),
        "city": d.get("city", ""),
        "state": d.get("state", ""),
        "zip": d.get("zip", ""),
        "special_instructions": "",
        "lines": d.get("items", []),
    }
    v = op.vendor_order_email(order)
    if not v.get("domtar"):
        return {"ok": False, "error": "no Domtar (paper) lines on this PO"}
    dd = v["domtar"]
    import fire_invoice as fi
    cc = [dd["cc"]] if dd.get("cc") else None
    r = fi._smtp_send(dd["to"], dd["subject"], dd["body"], bcc="info@psdepot.com", cc=cc)
    advance(d["id"], "vendor")  # mark released → vendor
    return {"ok": r.get("ok", False), "po": po, "vendor": dd["to"],
            "cc": dd.get("cc"), "subject": dd["subject"], "status": "vendor"}


def list_orders(limit=20):
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("SELECT id, ts, channel, po, customer_name, total, status FROM orders ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    con.close()
    return rows


def lookup_order(po=None, oid=None):
    """Look up an order by SLS PO number (or internal id). Returns full detail dict or None."""
    _init()
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    if oid is not None:
        cur.execute("SELECT * FROM orders WHERE id=?", (oid,))
    elif po:
        cur.execute("SELECT * FROM orders WHERE po=?", (po,))
    else:
        con.close()
        return None
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    d = dict(row)
    try:
        d["items"] = json.loads(d.get("items") or "[]")
    except Exception:
        d["items"] = []
    return d


def _fmt_lookup(d):
    """Render a lookup result for the CLI."""
    lines = []
    lines.append(f"PO: {d.get('po') or '(none)'}   [id #{d.get('id')}]  status={d.get('status')}")
    lines.append(f"Customer: {d.get('customer_name') or '(unknown)'}")
    addr = ", ".join(x for x in [d.get("address"), d.get("city")] if x)
    state_full = op.state_name(d.get("state")) if d.get("state") else ""
    tail = " ".join(x for x in [state_full, d.get("zip")] if x)
    ship = (addr + ", " + tail) if (addr and tail) else (addr or tail)
    if ship:
        flag = "✅ verified" if d.get("address_verified") else "⚠️ unverified"
        lines.append(f"Ship to: {ship}   [{flag}]")
    if d.get("customer_email"):
        lines.append(f"Email: {d.get('customer_email')}")
    if d.get("from_"):
        lines.append(f"Phone: {d.get('from_')}")
    lines.append("Items:")
    for it in d.get("items", []):
        lines.append(f"  - {it.get('name','')} x{it.get('qty',1)}  (SKU {it.get('sku','')})  sell ${it.get('sell',0):.2f}  cost ${it.get('cost',0):.2f}")
    lines.append(f"Subtotal ${d.get('subtotal',0) or 0:.2f}  + shipping ${d.get('shipping',0) or 0:.2f}  + tax ${d.get('tax',0) or 0:.2f}  =  TOTAL ${d.get('total',0) or 0:.2f}")
    lines.append(f"Cost ${d.get('cost',0) or 0:.2f}  ·  Margin ${d.get('margin',0) or 0:.2f}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")

    c = sub.add_parser("create")
    c.add_argument("--channel", default="voice")
    c.add_argument("--from", dest="from_", required=True)
    c.add_argument("--raw", required=True)

    sub.add_parser("list")

    lk = sub.add_parser("lookup")
    lk.add_argument("--po", default=None)
    lk.add_argument("--id", dest="oid", type=int, default=None)

    sub.add_parser("financials")

    a = sub.add_parser("advance")
    a.add_argument("id", type=int)
    a.add_argument("status", choices=STATUSES)

    r = sub.add_parser("release")
    r.add_argument("po")

    t = sub.add_parser("track")
    t.add_argument("po")
    t.add_argument("carrier")
    t.add_argument("tracking_number")

    args = ap.parse_args()

    if args.cmd == "create":
        oid, items, quote = create(args.channel, args.from_, args.raw)
        print(f"ORDER #{oid} created | items={items} | status={'quoted' if quote else 'captured'}")
        if quote:
            print(f"  subtotal ${quote['subtotal']:.2f} + ship ${quote['shipping']:.2f} + tax ${quote['tax']:.2f} = ${quote['total']:.2f}")
    elif args.cmd == "list":
        for r in list_orders():
            print(f"  {r[3] or '-':16s} {r[4] or '(no customer)':26s} ${r[5] or 0:,.2f} [{r[6]}]")
    elif args.cmd == "lookup":
        d = lookup_order(po=args.po, oid=args.oid)
        print(_fmt_lookup(d) if d else "not found")
    elif args.cmd == "financials":
        f = financials()
        print(f"orders: {f['orders']}")
        print(f"revenue (billed): ${f['revenue']:,.2f}")
        print(f"cost (spent):     ${f['cost']:,.2f}")
        print(f"margin (profit):  ${f['margin']:,.2f}")
        print(f"tax collected:    ${f['tax_collected']:,.2f}")
        print(f"shipping:         ${f['shipping']:,.2f}")
        print(f"unpaid balance:   ${f['unpaid']:,.2f}")
    elif args.cmd == "advance":
        advance(args.id, args.status)
        print(f"ORDER #{args.id} -> {args.status}")
    elif args.cmd == "release":
        import json
        print(json.dumps(release_vendor_po(args.po), indent=2))
    elif args.cmd == "track":
        import json
        print(json.dumps(track(args.po, args.carrier, args.tracking_number), indent=2))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
