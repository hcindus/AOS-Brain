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
    _telegram(f"🗓️ Daily standup — {owner}. Prioritizing PENDING_TASKS, defining KPIs, flagging blockers.")
    return f"daily standup: {owner}"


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
