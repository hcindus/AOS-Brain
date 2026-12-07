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

STATUSES = ["captured", "quoted", "confirmed", "paid", "vendor", "fulfilled", "cancelled"]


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
    # migrate older tables: add cost / margin / paid if missing
    for col, ddl in (("cost", "REAL"), ("margin", "REAL"), ("paid", "INTEGER DEFAULT 0")):
        try:
            cur.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl}")
        except Exception:
            pass  # already present
    con.commit()
    con.close()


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
    items_json = json.dumps([
        {"sku": l["sku"], "name": l["name"], "qty": l["qty"], "sell": l["sell"], "cost": l["cost"]}
        for l in order.get("lines", [])
    ])
    con = sqlite3.connect(DB)
    cur = con.cursor()
    paid = 1 if order.get("paid") else 0
    cur.execute(
        "INSERT INTO orders (ts, channel, from_, raw, items, subtotal, shipping, tax, total, "
        "cost, margin, customer_name, customer_email, status, po, paid, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (now, source, order.get("phone", ""), "",
         items_json,
         order.get("subtotal"), order.get("shipping"), order.get("tax"), order.get("total"),
         order.get("cost"), order.get("margin"),
         order.get("business_name", ""), order.get("email", ""),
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


def list_orders(limit=20):
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("SELECT id, ts, channel, from_, total, status FROM orders ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    con.close()
    return rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")

    c = sub.add_parser("create")
    c.add_argument("--channel", default="voice")
    c.add_argument("--from", dest="from_", required=True)
    c.add_argument("--raw", required=True)

    sub.add_parser("list")

    sub.add_parser("financials")

    a = sub.add_parser("advance")
    a.add_argument("id", type=int)
    a.add_argument("status", choices=STATUSES)

    args = ap.parse_args()

    if args.cmd == "create":
        oid, items, quote = create(args.channel, args.from_, args.raw)
        print(f"ORDER #{oid} created | items={items} | status={'quoted' if quote else 'captured'}")
        if quote:
            print(f"  subtotal ${quote['subtotal']:.2f} + ship ${quote['shipping']:.2f} + tax ${quote['tax']:.2f} = ${quote['total']:.2f}")
    elif args.cmd == "list":
        for r in list_orders():
            print(f"  #{r[0]} {r[1][:16]} {r[2]:6s} {r[3]} ${r[4] or 0:.2f} [{r[5]}]")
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
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
