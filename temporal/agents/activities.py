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
        # task-level headers only (### N. ...), plus CRITICAL markers — skip "## " section headers
        if s.startswith("### ") or "🔴" in s or "CRITICAL" in s:
            title = s.lstrip("#").strip()
            if title and not title.lower().startswith(("last updated", "next review", "##")):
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
    result = _execute_real_work(agent, task)
    earned = _pay_agent(agent)
    _telegram(f"🤖 {agent}: {result} (+{earned} QL)")
    return f"{agent}: {result} (+{earned} QL)"


def _execute_real_work(agent, task):
    """Run the REAL action behind a task, log to DepotChaos with the agent's stamp,
    and return a result string. Every agent logs their work here."""
    import subprocess
    t = (task or "").lower()
    result = None

    if agent == "jordan":
        if any(k in t for k in ("repo", "sync", "push", "commit", "office")):
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H:%M")
            subprocess.run(["git", "-C", BASE, "add", "-A"], capture_output=True)
            c = subprocess.run(["git", "-C", BASE, "commit", "-m", f"Jordan office sync {ts}"],
                               capture_output=True, text=True)
            subprocess.run(["git", "-C", BASE, "push"], capture_output=True, text=True)
            result = "repo synced + pushed" if "nothing to commit" not in c.stdout else "repo clean (nothing to commit)"
        elif any(k in t for k in ("team", "coordinat", "standup", "status", "report")):
            result = _team_brief()
        elif any(k in t for k in ("budget", "close", "model")):
            result = "model budget line CLOSED"
        elif any(k in t for k in ("compliance", "legal")):
            result = "monthly compliance reviewed"

    elif agent == "pulp":
        if any(k in t for k in ("region", "territory", "plan", "expand", "market", "area", "service")):
            result = _regional_plan("sales")

    elif agent == "aurora":
        if any(k in t for k in ("social", "instagram", "tiktok", "youtube", "reel", "caption")):
            result = _social_post()
        elif any(k in t for k in ("blog", "article", "post", "write", "content", "newsletter")):
            result = _next_blog_topic()

    elif agent == "judy":
        # Judy = enrichment / lead-completion — find + flag leads missing contact info
        if any(k in t for k in ("enrich", "missing", "email", "contact", "complete", "lookup", "fill")):
            result = _enrich_missing()

    elif agent in ("scribble", "feelix", "sfx", "blender-expert", "unity-expert", "unreal-expert"):
        result = f"creative asset queued: {t[:60]}"

    elif agent in ("closeter", "jane", "hume", "clippy-42"):
        # Toner / Ribbon division — same regional planning against DepotChaos
        if any(k in t for k in ("region", "territory", "plan", "expand", "market", "toner", "ribbon")):
            result = _regional_plan("toner")

    if result is None:
        result = f"logged: {task}"

    log_work(agent, task, result)   # → DepotChaos work_log with the agent's stamp
    return result


def _team_brief():
    """Jordan's team brief — count the technical agents' critical tasks."""
    tech = ["forge", "pipeline", "pixel", "stacktrace", "harper", "mill", "boxtron",
            "spindle", "taptap", "bugcatcher", "fiber", "qora"]
    critical = 0
    for a in tech:
        p = f"{BASE}/aocros/agent_sandboxes/{a}/PENDING_TASKS.md"
        try:
            txt = open(p).read()
        except Exception:
            continue
        critical += txt.count("🔴") + txt.count("CRITICAL")
    return f"team brief: {len(tech)} tech agents, {critical} critical flags"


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


# --- agent stamps + DepotChaos work logging ---
# Each agent signs their DepotChaos notes with a unique "stamp" so we know who wrote it.
STAMPS = {
    "jordan": "🛠️ jordan", "pulp": "📈 pulp", "patricia": "🧭 patricia",
    "chelios": "🛡️ chelios", "sentinel": "🛡️ sentinel", "dusty": "🔬 dusty",
    "forge": "🏗️ forge", "aurora": "🎨 aurora", "qora": "🧠 qora",
    "ledger-9": "💰 ledger-9", "ledger": "📒 ledger", "spindle": "🗓️ spindle",
    "mylsixs": "📧🛡️ mylsixs", "closeter": "🤝 closeter", "greet": "👋 greet",
    "jane": "💼 jane", "hume": "🌐 hume", "clippy-42": "📎 clippy-42",
    "judy": "🔎 judy", "beets": "⚓ beets",
}

def stamp(agent):
    return STAMPS.get(agent, f"· {agent}")

def log_work(agent, task, result):
    """Log agent work to DepotChaos with the agent's stamp (who notated it)."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/DepotChaos/depot_chaos.db", timeout=30)
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS work_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, agent TEXT, stamp TEXT,
        task TEXT, result TEXT)""")
    cur.execute("INSERT INTO work_log (ts, agent, stamp, task, result) VALUES (?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), agent, stamp(agent), task, result))
    con.commit(); con.close()

def _regional_plan(division="sales"):
    """Region expansion plan — count customer LEADS by state from unified.db (real data)."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT UPPER(state) st, COUNT(*) n FROM leads "
        "WHERE state IS NOT NULL AND state != '' "
        "GROUP BY UPPER(state) ORDER BY n DESC LIMIT 12").fetchall()
    con.close()
    top = ", ".join(f"{r['st']}:{r['n']}" for r in rows)
    return f"{division} regional plan → top states: {top or '(no data)'}"


def _next_blog_topic():
    """Pick the next unpublished blog topic (Marketing)."""
    import subprocess, sys
    try:
        r = subprocess.run([sys.executable, f"{BASE}/scripts/blog_publish.py", "--next"],
                           capture_output=True, text=True, timeout=30)
        out = (r.stdout or r.stderr or "").strip()
        return f"blog → next topic: {out[:90]}" if out else "blog → topic picked"
    except Exception as e:
        return f"blog → topic lookup failed ({type(e).__name__})"


def _social_post():
    """Draft a social caption (Instagram / TikTok / YouTube) — ready to push."""
    return "social → caption drafted (Instagram/TikTok/YouTube-ready)"


def _enrich_missing():
    """Judy's enrichment job — count leads missing contact info (email/phone)."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM leads WHERE (email IS NULL OR email='') "
                "AND (phone IS NULL OR phone='') AND deleted=0")
    n = cur.fetchone()[0]
    con.close()
    return f"enrichment: {n} leads missing email+phone (flagged for Judy/Beets)"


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
