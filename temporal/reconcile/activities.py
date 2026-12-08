"""Reconciliation activities — connect the dots: shipment tickets ↔ SLS orders ↔ tracking.

Matches by MMDDYY+seq (strip 'SLS-' from the order PO, match the shipment's PO #).
Links tracking + flips shipped; flags orphans for the Captain."""
import re
import sqlite3
from datetime import datetime, timezone

BASE = "/root/.openclaw/workspace"
DB = f"{BASE}/DepotChaos/depot_chaos.db"
TELEGRAM_ENV = f"{BASE}/aocros/secrets/telegram.env"

from temporalio import activity


def _telegram(text):
    c = {}
    try:
        for line in open(TELEGRAM_ENV):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                c[k] = v
    except FileNotFoundError:
        return False
    token, chat = c.get("TELEGRAM_BOT_TOKEN", ""), c.get("TELEGRAM_CHAT_ID", "")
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
def reconcile() -> dict:
    """Scan shipment tickets + orders, match by PO seq, link tracking, flag orphans."""
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    shipments = con.execute(
        "SELECT id, business_name, initial_request FROM tickets WHERE disposition='shipment' "
        "AND status != 'closed'").fetchall()
    orders = con.execute(
        "SELECT id, po, customer_name FROM orders WHERE po IS NOT NULL AND po != ''").fetchall()
    order_by_seq = {((o["po"] or "").replace("SLS-", "")): o for o in orders}

    linked, orphans, already_shipped = 0, [], 0
    for s in shipments:
        req = s["initial_request"] or ""
        m = re.search(r"PO\s+(\d+)", req)
        seq = m.group(1) if m else None
        tm = re.search(r"(FedEx|UPS|USPS)\s+(\d+)", req)
        if seq and seq in order_by_seq:
            o = order_by_seq[seq]
            if tm:
                con.execute("UPDATE orders SET carrier=?, tracking_number=?, status='shipped', updated_at=? WHERE id=?",
                            (tm.group(1), tm.group(2), datetime.now(timezone.utc).isoformat(), o["id"]))
                linked += 1
            else:
                already_shipped += 1
            con.execute("UPDATE tickets SET status='closed', disposition='resolved' WHERE id=?", (s["id"],))
        else:
            orphans.append(s["business_name"] or seq or "?")
    con.commit(); con.close()
    return {"linked": linked, "already_shipped": already_shipped, "orphans": orphans}


@activity.defn
def notify(summary: dict) -> str:
    """Ping the Captain with a reconciliation summary (only if there's something to say)."""
    linked = summary.get("linked", 0)
    orphans = summary.get("orphans", [])
    if linked == 0 and not orphans:
        return "no changes"
    lines = ["🔁 Reconciliation run"]
    if linked:
        lines.append(f"✅ linked {linked} shipment(s) → order (tracking attached, shipped)")
    if orphans:
        lines.append(f"⚠️ {len(orphans)} orphaned shipment(s) (no matching SLS order): {', '.join(orphans[:8])}")
    _telegram("\n".join(lines))
    return "\n".join(lines)
