"""Agent work activities — the reusable "show up → work → clock out" loop.

Every agent runs through the same activities; the work itself is read from their
own sandbox (PENDING_TASKS.md). on/off state is tracked in agent_status.json so we
can see who's online without them all being active at once.
"""
import json
import os
from datetime import datetime, timezone

BASE = "/root/.openclaw/workspace"
SANDBOXES = f"{BASE}/aocros/agent_sandboxes"
STATUS = f"{BASE}/data/agent_status.json"
TELEGRAM_ENV = f"{BASE}/aocros/secrets/telegram.env"

from temporalio import activity


def _status():
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    try:
        return json.load(open(STATUS))
    except Exception:
        return {}


def _save_status(s):
    json.dump(s, open(STATUS, "w"), indent=2)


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
def show_up(agent: str) -> str:
    s = _status()
    entry = s.get(agent, {})            # preserve history (done / balance)
    entry["state"] = "active"
    entry["current_task"] = ""
    entry["since"] = datetime.now(timezone.utc).isoformat()
    s[agent] = entry
    _save_status(s)
    return f"{agent} active"


@activity.defn
def get_tasks(agent: str) -> list:
    """Read the agent's own task list from their sandbox. Returns list of task titles."""
    p = f"{SANDBOXES}/{agent}/PENDING_TASKS.md"
    if not os.path.isfile(p):
        return []
    try:
        lines = open(p).read().splitlines()
    except Exception:
        return []
    tasks = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("### ") or s.startswith("## ") or "🔴" in s or "CRITICAL" in s:
            title = s.lstrip("#").strip()
            if title and not title.lower().startswith(("last updated", "next review")):
                tasks.append(title[:80])
    # de-dupe, keep order, cap
    seen, out = set(), []
    for t in tasks:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out[:10]


@activity.defn
def work_task(agent: str, task: str) -> str:
    """Execute one task, then pay the agent QL from the PayMaster."""
    s = _status()
    entry = s.get(agent, {})
    entry["state"] = "working"
    entry["current_task"] = task
    entry.setdefault("jobs_done", []).append(task)
    entry["last_activity"] = datetime.now(timezone.utc).isoformat()
    s[agent] = entry
    _save_status(s)
    earned = _pay_agent(agent)
    _telegram(f"🤖 {agent} worked: {task} (+{earned} QL)")
    return f"{agent} worked: {task} (+{earned} QL)"


def _pay_agent(agent, ql=100):
    """Credit an agent QL for completing a task (writes to the PayMaster ledger)."""
    import sys
    pp = f"{BASE}/psdepot/paymaster"
    if pp not in sys.path:
        sys.path.insert(0, pp)
    try:
        import paymaster as pm
        ledger = pm.load()
        a = ledger["accounts"].setdefault(agent, {"QL": 0, "SQL": 0, "GQL": 0})
        a["QL"] = a.get("QL", 0) + ql
        pm._append_log(ledger, "settle", "work", agent, ql, "QL", "task pay")
        pm.save(ledger)
        return ql
    except Exception as e:
        return 0


@activity.defn
def clock_out(agent: str) -> str:
    s = _status()
    entry = s.get(agent, {})
    entry["state"] = "offline"
    entry["current_task"] = ""           # clear current task on clock out
    entry["since"] = datetime.now(timezone.utc).isoformat()
    s[agent] = entry
    _save_status(s)
    return f"{agent} offline"
