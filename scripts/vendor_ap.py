#!/usr/bin/env python3
"""
Vendor AP (Accounts Payable) — track what we owe suppliers.

Two tables (DepotChaos/depot_chaos.db):
  suppliers         — our suppliers/vendors (ACM, Domtar, MS-Cash Drawer, ...)
  vendor_invoices   — invoices received from them (amount, due, paid)

Answers: how much do we spend per vendor, and how much is still outstanding
(payment due). Feeds the P&L "spending" side alongside the orders ledger.

Usage:
  python3 vendor_ap.py add-supplier --name "ACM Tech" --account 71152
  python3 vendor_ap.py add-invoice --vendor "Domtar" --no INV-001 --amount 1200.00 --due 2026-12-30
  python3 vendor_ap.py pay --vendor "Domtar" --no INV-001 --amount 1200.00
  python3 vendor_ap.py summary
"""
import sqlite3
import argparse
from datetime import datetime, timezone, date

DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"


def _init():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            account_no TEXT,
            contact TEXT,
            phone TEXT,
            email TEXT,
            terms TEXT DEFAULT 'Net 30',
            notes TEXT,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vendor_invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor TEXT NOT NULL,
            invoice_no TEXT,
            invoice_date TEXT,
            due_date TEXT,
            amount REAL NOT NULL DEFAULT 0,
            amount_paid REAL NOT NULL DEFAULT 0,
            status TEXT DEFAULT 'open',     -- open | partial | paid
            notes TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)
    con.commit()
    con.close()


def _now():
    return datetime.now(timezone.utc).isoformat()


def add_supplier(name, account_no="", contact="", phone="", email="", terms="Net 30", notes=""):
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO suppliers (name, account_no, contact, phone, email, terms, notes, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (name, account_no, contact, phone, email, terms, notes, _now()))
    con.commit()
    # return the id (existing or new)
    cur.execute("SELECT id FROM suppliers WHERE name=?", (name,))
    sid = cur.fetchone()[0]
    con.close()
    return sid


def add_invoice(vendor, invoice_no, amount, invoice_date=None, due_date=None, notes=""):
    """Record an invoice received from a vendor. Returns invoice id."""
    _init()
    add_supplier(vendor)  # ensure the vendor exists
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(
        "INSERT INTO vendor_invoices (vendor, invoice_no, invoice_date, due_date, amount, amount_paid, status, notes, created_at, updated_at) "
        "VALUES (?,?,?,?,?,0,'open',?,?,?)",
        (vendor, invoice_no, invoice_date or date.today().isoformat(),
         due_date, float(amount), notes, _now(), _now()))
    iid = cur.lastrowid
    con.commit()
    con.close()
    return iid


def record_payment(vendor=None, invoice_no=None, invoice_id=None, amount=0.0, paid_date=None):
    """Apply a payment to a vendor invoice (by invoice id, or vendor + invoice_no).
    Updates amount_paid + status (open -> partial -> paid)."""
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    if invoice_id is not None:
        cur.execute("SELECT id FROM vendor_invoices WHERE id=?", (invoice_id,))
    else:
        cur.execute("SELECT id FROM vendor_invoices WHERE vendor=? AND invoice_no=?",
                    (vendor, invoice_no))
    row = cur.fetchone()
    if not row:
        con.close()
        return None
    iid = row[0]
    cur.execute("SELECT amount, amount_paid FROM vendor_invoices WHERE id=?", (iid,))
    total, paid = cur.fetchone()
    new_paid = round((paid or 0) + float(amount), 2)
    status = "paid" if new_paid >= total else ("partial" if new_paid > 0 else "open")
    cur.execute("UPDATE vendor_invoices SET amount_paid=?, status=?, updated_at=? WHERE id=?",
                (new_paid, status, _now(), iid))
    con.commit()
    con.close()
    return iid


def vendor_summary():
    """Per-vendor AP: total billed, paid, outstanding. Returns list of dicts."""
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        SELECT vendor,
               COUNT(*) AS invoices,
               COALESCE(SUM(amount),0) AS billed,
               COALESCE(SUM(amount_paid),0) AS paid,
               COALESCE(SUM(amount - amount_paid),0) AS due
        FROM vendor_invoices
        GROUP BY vendor
        ORDER BY due DESC, billed DESC
    """)
    rows = cur.fetchall()
    con.close()
    return [{"vendor": r[0], "invoices": r[1], "billed": round(r[2], 2),
             "paid": round(r[3], 2), "due": round(r[4], 2)} for r in rows]


def ap_total():
    """Overall AP totals: billed, paid, outstanding."""
    s = vendor_summary()
    return {
        "billed": round(sum(x["billed"] for x in s), 2),
        "paid": round(sum(x["paid"] for x in s), 2),
        "due": round(sum(x["due"] for x in s), 2),
        "vendors": len(s),
    }


def list_invoices(vendor=None, status=None):
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    q = "SELECT id, vendor, invoice_no, invoice_date, due_date, amount, amount_paid, status FROM vendor_invoices"
    conds, params = [], []
    if vendor:
        conds.append("vendor=?"); params.append(vendor)
    if status:
        conds.append("status=?"); params.append(status)
    if conds:
        q += " WHERE " + " AND ".join(conds)
    q += " ORDER BY due_date"
    cur.execute(q, params)
    rows = cur.fetchall()
    con.close()
    return rows


# --- CLI ---
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("add-supplier")
    s.add_argument("--name", required=True)
    s.add_argument("--account", default="")
    s.add_argument("--contact", default="")
    s.add_argument("--phone", default="")
    s.add_argument("--email", default="")
    s.add_argument("--terms", default="Net 30")

    a = sub.add_parser("add-invoice")
    a.add_argument("--vendor", required=True)
    a.add_argument("--no", dest="invoice_no", required=True)
    a.add_argument("--amount", type=float, required=True)
    a.add_argument("--date", dest="invoice_date", default=None)
    a.add_argument("--due", dest="due_date", default=None)

    p = sub.add_parser("pay")
    p.add_argument("--vendor", default=None)
    p.add_argument("--no", dest="invoice_no", default=None)
    p.add_argument("--id", dest="invoice_id", type=int, default=None)
    p.add_argument("--amount", type=float, required=True)

    sub.add_parser("summary")

    li = sub.add_parser("invoices")
    li.add_argument("--vendor", default=None)
    li.add_argument("--status", default=None)

    args = ap.parse_args()

    if args.cmd == "add-supplier":
        sid = add_supplier(args.name, args.account, args.contact, args.phone, args.email, args.terms)
        print(f"supplier #{sid}: {args.name}")
    elif args.cmd == "add-invoice":
        iid = add_invoice(args.vendor, args.invoice_no, args.amount, args.invoice_date, args.due_date)
        print(f"invoice #{iid}: {args.vendor} {args.invoice_no} ${args.amount:,.2f}")
    elif args.cmd == "pay":
        iid = record_payment(vendor=args.vendor, invoice_no=args.invoice_no,
                             invoice_id=args.invoice_id, amount=args.amount)
        print(f"payment applied to invoice #{iid}")
    elif args.cmd == "summary":
        print(f"{'vendor':28s} {'inv':>3s} {'billed':>10s} {'paid':>10s} {'DUE':>10s}")
        for r in vendor_summary():
            print(f"{r['vendor']:28s} {r['invoices']:>3d} {r['billed']:>10,.2f} {r['paid']:>10,.2f} {r['due']:>10,.2f}")
        t = ap_total()
        print("-" * 64)
        print(f"{'TOTAL':28s} {'':>3s} {t['billed']:>10,.2f} {t['paid']:>10,.2f} {t['due']:>10,.2f}")
    elif args.cmd == "invoices":
        for r in list_invoices(args.vendor, args.status):
            print(f"  #{r[0]} {r[1]:22s} {r[2]:14s} due {r[4]}  amt ${r[5]:,.2f}  paid ${r[6]:,.2f}  [{r[7]}]")


if __name__ == "__main__":
    main()
