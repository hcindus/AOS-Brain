#!/usr/bin/env python3
"""
Recent calls view — every call with date, time, transcript, and disposition.

Single source of truth = the `tickets` table (DepotChaos/depot_chaos.db), populated
by receptionist.py on every call. Disposition is derived from the ticket status.

Usage:
  python3 scripts/recent_calls.py [N]      # N = number of calls (default 20)
  python3 scripts/recent_calls.py --full   # include full transcript per call
"""
import sys
import sqlite3
import json

DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"


def disposition_of(status):
    s = (status or "").lower()
    if "appointment" in s or "appt" in s:
        return "Appointment"
    if "demo" in s:
        return "Demo"
    if "install" in s:
        return "Install"
    if "order" in s:
        return "Order"
    if "quote" in s:
        return "Quote"
    if "repair" in s or "support" in s or "technician" in s:
        return "Support"
    if "voicemail" in s or "message" in s:
        return "Voicemail"
    if "antonio" in s or "sent to" in s or "transfer" in s:
        return "Transfer"
    if "missed" in s:
        return "Missed"
    return "Incomplete"


def _transcript(r):
    try:
        return json.loads(r["call_log"] or "[]")
    except (json.JSONDecodeError, TypeError):
        return []


def _summary(log):
    for e in reversed(log):
        if e.get("who") == "caller" and e.get("text"):
            return e.get("text", "")[:70]
    return "(no transcript)"


def main():
    full = "--full" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    limit = int(args[0]) if args else 20

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    con.close()

    print(f"{'Ticket':16} {'Date':10} {'Time':8} {'Disp':12} {'Caller':14} {'Business':22} Summary")
    print("-" * 110)
    for r in rows:
        disp = disposition_of(r["status"])
        log = _transcript(r)
        print(f"{r['ticket_no']:16} {r['date'] or '':10} {r['time'] or '':8} "
              f"{disp:12} {r['caller_phone'] or '':14} {(r['business_name'] or '')[:22]:22} "
              f"{_summary(log)}")
        if full:
            for e in log:
                who = e.get("who", "?")
                print(f"      [{who}] {e.get('text', '')}")
            print()


if __name__ == "__main__":
    main()
