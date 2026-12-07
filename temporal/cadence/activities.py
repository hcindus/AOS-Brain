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
    """Read the live task queue and produce a prioritized daily standup (real deliverable)."""
    from collections import Counter
    from datetime import datetime as _dt
    try:
        d = json.load(open(f"{BASE}/data/PENDING_TASKS.json"))
        tasks = d.get("tasks", [])
    except Exception:
        tasks = []
    by_priority = Counter(t.get("priority", "?") for t in tasks)
    by_agent = Counter(t.get("assigned_to") or "unassigned" for t in tasks)
    high = [t for t in tasks if t.get("priority") == "HIGH"]
    total = len(tasks)

    date = _dt.now().strftime("%Y-%m-%d")
    path = f"{BASE}/aocros/daily_standups/{date}_standup.md"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    L = [f"# Daily Standup — {date}", "", f"**Owner:** {owner}", "", "## Queue",
         f"- Total tasks: {total}",
         f"- HIGH: {by_priority.get('HIGH', 0)} · MEDIUM: {by_priority.get('MEDIUM', 0)} · LOW: {by_priority.get('LOW', 0)}",
         "", "## Assigned (top 10)", ""]
    for agent, n in by_agent.most_common(10):
        L.append(f"- {agent}: {n}")
    L += ["", "## Top HIGH-priority tasks", ""]
    for t in high[:10]:
        L.append(f"- {t.get('company_name', '?')} ({t.get('city', '')}, {t.get('state', '')}) — {t.get('task_type', '')} → {t.get('assigned_to') or 'unassigned'}")
    open(path, "w").write("\n".join(L))

    summary = f"{total} tasks | {by_priority.get('HIGH', 0)} HIGH · {by_priority.get('MEDIUM', 0)} MEDIUM"
    return {"total": total, "high": by_priority.get("HIGH", 0), "summary": summary}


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
