"""Management cadence activities — Jordan (R&D) + Patricia (Operations) rhythm.

Each activity marks a cadence beat and notifies the Captain. The deep agent work
(deliverable generation) hooks in here in Phase 3 — for now these are the durable
Temporal triggers that fire on schedule instead of cron.
"""
import json
import os
from datetime import datetime, timezone

BASE = "/root/.openclaw/workspace"
TELEGRAM_ENV = f"{BASE}/aocros/secrets/telegram.env"
LOG = f"{BASE}/aocros/org/cadence_log.json"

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


def _log(beat, owner):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    try:
        data = json.load(open(LOG))
    except Exception:
        data = []
    data.append({"beat": beat, "owner": owner, "at": datetime.now(timezone.utc).isoformat()})
    json.dump(data, open(LOG, "w"), indent=2)


@activity.defn
def daily_standup(owner: str = "Patricia + Jordan + Chelios") -> str:
    _log("daily", owner)
    report = _generate_standup(owner)
    _telegram(f"🗓️ Daily standup — {owner}\n{report['summary']}")
    return f"daily standup: {owner} ({report['total']} tasks, {report['high']} HIGH)"


def _generate_standup(owner):
    """Read the LIVE work queue (DepotChaos tickets/orders + per-agent sandbox tasks)
    and produce a prioritized daily standup. NOT the synthetic PENDING_TASKS.json."""
    from collections import Counter
    from datetime import datetime as _dt
    import sqlite3

    # 1. DepotChaos tickets (open work)
    tickets = {"total": 0, "open": 0}
    try:
        con = sqlite3.connect(f"{BASE}/DepotChaos/depot_chaos.db")
        cur = con.cursor()
        cur.execute("SELECT COUNT(*) FROM tickets")
        tickets["total"] = cur.fetchone()[0] or 0
        cur.execute("SELECT COUNT(*) FROM tickets WHERE disposition='open' OR status NOT LIKE '%closed%'")
        tickets["open"] = cur.fetchone()[0] or 0
        con.close()
    except Exception:
        pass

    # 2. DepotChaos orders (status breakdown)
    order_statuses = {}
    try:
        con = sqlite3.connect(f"{BASE}/DepotChaos/depot_chaos.db")
        cur = con.cursor()
        cur.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
        order_statuses = dict(cur.fetchall())
        con.close()
    except Exception:
        pass

    # 3. Per-agent CRITICAL tasks (from each sandbox's PENDING_TASKS.md)
    agent_critical = []
    sandboxes = f"{BASE}/aocros/agent_sandboxes"
    if os.path.isdir(sandboxes):
        for agent in sorted(os.listdir(sandboxes)):
            p = f"{sandboxes}/{agent}/PENDING_TASKS.md"
            if not os.path.isfile(p):
                continue
            try:
                text = open(p).read()
            except Exception:
                continue
            n = text.count("🔴") + text.count("CRITICAL")
            if n:
                agent_critical.append((agent, n))
    agent_critical.sort(key=lambda x: -x[1])

    date = _dt.now().strftime("%Y-%m-%d")
    path = f"{BASE}/aocros/daily_standups/{date}_standup.md"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    L = [f"# Daily Standup — {date}", "", f"**Owner:** {owner}", "", "## Live queue (real)"]
    L.append(f"- Tickets: {tickets['total']} total · {tickets['open']} open")
    L.append("- Orders: " + (", ".join(f"{s}: {n}" for s, n in sorted(order_statuses.items())) or "none"))
    L += ["", "## Agent CRITICAL tasks (from sandboxes)", ""]
    for agent, n in agent_critical[:15]:
        L.append(f"- {agent}: {n} critical flags")
    open(path, "w").write("\n".join(L))

    summary = f"{tickets['total']} tickets · {tickets['open']} open · {len(agent_critical)} agents w/ critical tasks"
    return {"total": tickets["total"], "high": len(agent_critical), "summary": summary}


@activity.defn
def monthly_review(owner: str = "Jordan + Ledger-9") -> str:
    _log("monthly", owner)
    _telegram(f"📅 Monthly review due — {owner}. Compliance, financial close, audits.")
    return f"monthly review: {owner}"


@activity.defn
def quarterly_review(owner: str = "Patricia") -> str:
    _log("quarterly", owner)
    _telegram(f"📈 Quarterly business review due — {owner}. Revenue, KPIs, strategy.")
    return f"quarterly review: {owner}"


@activity.defn
def annual_planning(owner: str = "Patricia + Captain") -> str:
    _log("annual", owner)
    _telegram(f"🎯 Annual planning due — {owner}. Retrospective + next-year plan.")
    return f"annual planning: {owner}"
