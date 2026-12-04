#!/usr/bin/env python3
"""
Tickets — every inbound call gets a ticket, no matter what.

Fields: call log (transcript), initial request, disposition (open/closed),
        status ("sent to:"), date, time, caller info.

Usage:
  python3 tickets.py list
"""
import json
import sqlite3
import argparse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"
PT = ZoneInfo("America/Los_Angeles")


def _init():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_no TEXT,
            call_sid TEXT,
            caller_phone TEXT,
            caller_name TEXT,
            business_name TEXT,
            initial_request TEXT,
            disposition TEXT DEFAULT 'open',
            status TEXT,
            date TEXT,
            time TEXT,
            call_log TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)
    con.commit()
    con.close()


def _next_ticket_no():
    pt = datetime.now(PT)
    prefix = f"PSD-{pt.strftime('%Y%m%d')}"
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM tickets WHERE ticket_no LIKE ?", (prefix + "%",))
    n = (cur.fetchone()[0] or 0) + 1
    con.close()
    return f"{prefix}-{n:04d}"


def open_ticket(call_sid, caller_phone, caller_name="", business_name=""):
    """Create a ticket at the start of a call. Returns (id, ticket_no)."""
    _init()
    now = datetime.now(timezone.utc)
    pt = datetime.now(PT)
    ticket_no = _next_ticket_no()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        INSERT INTO tickets (ticket_no, call_sid, caller_phone, caller_name, business_name,
                             initial_request, disposition, status, date, time, call_log,
                             created_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (ticket_no, call_sid, caller_phone, caller_name, business_name,
          "", "open", "greeting", pt.strftime("%Y-%m-%d"), pt.strftime("%H:%M"),
          "[]", now.isoformat(), now.isoformat()))
    tid = cur.lastrowid
    con.commit()
    con.close()
    return tid, ticket_no


def _append_log(tid, entry):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("SELECT call_log FROM tickets WHERE id=?", (tid,))
    row = cur.fetchone()
    try:
        log = json.loads(row[0]) if row and row[0] else []
    except (json.JSONDecodeError, TypeError):
        log = []
    log.append(entry)
    cur.execute("UPDATE tickets SET call_log=?, updated_at=? WHERE id=?",
                (json.dumps(log), datetime.now(timezone.utc).isoformat(), tid))
    con.commit()
    con.close()


def update_ticket(tid, **fields):
    _init()
    allowed = {"initial_request", "disposition", "status", "caller_name", "business_name"}
    sets, vals = [], []
    for k, v in fields.items():
        if k in allowed:
            sets.append(f"{k}=?")
            vals.append(v)
    if not sets:
        return
    sets.append("updated_at=?")
    vals.append(datetime.now(timezone.utc).isoformat())
    vals.append(tid)
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(f"UPDATE tickets SET {', '.join(sets)} WHERE id=?", vals)
    con.commit()
    con.close()


def close_ticket(tid, status, disposition="closed", log_entry=None):
    _init()
    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("UPDATE tickets SET status=?, disposition=?, updated_at=? WHERE id=?",
                (status, disposition, now, tid))
    con.commit()
    con.close()
    if log_entry:
        _append_log(tid, log_entry)


def list_tickets(limit=20):
    _init()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        SELECT id, ticket_no, date, time, caller_phone, caller_name, business_name,
               initial_request, disposition, status
        FROM tickets ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    con.close()
    return rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    args = ap.parse_args()
    if args.cmd == "list":
        for r in list_tickets():
            print(f"  #{r[0]} {r[1]} {r[2]} {r[3]} {r[4]} | {r[5] or ''} {r[6] or ''} "
                  f"| req='{r[7]}' [{r[8]}] status='{r[9]}'")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
