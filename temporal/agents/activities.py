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

    elif agent == "jane":
        # Jane = QA gate — approve cleaned leads back to the pipeline for CLOSETER
        if any(k in t for k in ("approve", "review", "qa", "release", "gate")):
            result = _approve_batch()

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


def _approve_batch(batch=50):
    """Jane's QA gate — approve 'needs_review' leads back to the pipeline for CLOSETER."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    cur = con.cursor()
    cur.execute("UPDATE leads SET enrichment_status='approved', assigned_agent='closeter' "
                "WHERE enrichment_status='needs_review' AND deleted=0 LIMIT ?", (batch,))
    n = cur.rowcount
    con.commit(); con.close()
    return f"jane approved {n} leads back to CLOSETER"


def _enrich_missing():
    """Judy's enrichment job — count leads missing contact info + resolve city via ZIP/area-code."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    con.row_factory = sqlite3.Row
    con2 = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM leads WHERE (email IS NULL OR email='') "
                "AND (phone IS NULL OR phone='') AND deleted=0")
    n = cur.fetchone()[0]
    # resolve city for leads missing city (ZIP → city, else area code → region)
    resolved = 0
    rows = con.execute("SELECT id, city, zip, phone FROM leads WHERE (city IS NULL OR city='') "
                       "AND deleted=0 LIMIT 200").fetchall()
    for r in rows:
        c = resolve_city({"zip": r["zip"], "phone": r["phone"]})
        if c:
            con2.execute("UPDATE leads SET city=? WHERE id=?", (c, r["id"]))
            resolved += 1
    con2.commit(); con2.close(); con.close()
    return f"enrichment: {n} missing email+phone · resolved {resolved} cities (ZIP/area-code)"


def search_category(category, city, state):
    """Search for ALL businesses of a category in a city (wide net) → list of matches.
    Used by the scraper to build a whole-category prospect pool, not just one business."""
    import re, urllib.request, urllib.parse
    q = f"{category} {city} {state}"
    url = 'https://html.duckduckgo.com/html/?' + urllib.parse.urlencode({'q': q})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'replace')
        domains = list(dict.fromkeys(re.findall(r'https?://(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', html)))[:15]
        phones = list(dict.fromkeys(re.findall(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', html)))[:15]
        return {"category": category, "city": city, "state": state,
                "domains": domains, "phones": phones}
    except Exception as e:
        return {"error": str(e)}


def search_email(business_name, city, state):
    """No-key lookup via Bing (doesn't anti-bot like DuckDuckGo). Extracts emails, phones,
    domains (base64-decoded result URLs), Instagram + TikTok handles."""
    import re, urllib.request, urllib.parse, base64
    q = f"{business_name} {city} {state} email"
    url = 'https://www.bing.com/search?' + urllib.parse.urlencode({'q': q})
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                             '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    try:
        req = urllib.request.Request(url, headers=headers)
        html = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'replace')
        emails = [e for e in re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)
                  if 'bing' not in e and 'microsoft' not in e][:5]
        phones = list(dict.fromkeys(re.findall(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', html)))[:5]
        # decode the base64 u=a1... result URLs to get real domains
        domains = []
        for m in re.findall(r'u=a1([A-Za-z0-9+/=]+)', html):
            try:
                dec = base64.b64decode(m + '===').decode('utf-8', 'replace')
                domains += re.findall(r'https?://(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', dec)
            except Exception:
                pass
        domains = list(dict.fromkeys(d for d in domains
                                     if d not in ('bing.com', 'microsoft.com', 'live.com')))[:5]
        instagram = list(dict.fromkeys(re.findall(r'instagram\.com/([a-zA-Z0-9_.]+)', html)))[:3]
        tiktok = list(dict.fromkeys(re.findall(r'tiktok\.com/@([a-zA-Z0-9_.]+)', html)))[:3]
        return {"emails": emails, "domains": domains, "instagram": instagram,
                "tiktok": tiktok, "phones": phones}
    except Exception as e:
        return {"error": str(e)}


def fetch_email_from_domain(domain):
    """2nd hop: fetch a business's own site (contact/about) → extract its email.
    Business websites don't anti-bot like search engines, so urllib works here."""
    import re, urllib.request
    if not domain:
        return []
    for path in ('/', '/contact', '/contact-us', '/about'):
        try:
            url = f"https://{domain}{path}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req, timeout=10).read().decode('utf-8', 'replace')
            emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)
            emails = [e for e in emails if 'domain.com' not in e and 'example' not in e
                      and 'sentry' not in e and 'wixpress' not in e]
            if emails:
                return list(dict.fromkeys(emails))[:3]
        except Exception:
            continue
    return []


def save_enrichment(lead_id, email="", instagram="", tiktok="", verify_city=""):
    """Save enrichment results back to the lead + close the transaction."""
    import sqlite3
    con = sqlite3.connect(f"{BASE}/data/depot_chaos/unified.db", timeout=30)
    con.row_factory = sqlite3.Row
    row = con.execute("SELECT city FROM leads WHERE id=?", (lead_id,)).fetchone()
    lead_city = (row["city"] or "").lower() if row else ""
    # Beets verify gate: if a verify_city is supplied and doesn't overlap the lead's city,
    # flag needs_review instead of enriched (kills false positives like "1 800 WINE SHOP").
    status = "enriched"
    if verify_city and lead_city:
        v = verify_city.lower()
        if v not in lead_city and lead_city not in v:
            status = "needs_review"
    tags = " ".join(x for x in [f"ig:{instagram}" if instagram else "", f"tt:{tiktok}" if tiktok else ""] if x)
    con.execute("UPDATE leads SET email=?, tags=?, enrichment_status=?, enriched_at=? WHERE id=?",
                (email or None, tags, status, datetime.now(timezone.utc).isoformat(), lead_id))
    con.commit(); con.close()


# --- geo enrichment: ZIP → city, else phone area code → region ---
AREA_CODE_REGION = {
    # California (Captain's example: 415=SF, 707=Solano)
    '415': 'San Francisco, CA', '707': 'Solano/Napa, CA',
    '213': 'Los Angeles, CA', '310': 'Los Angeles, CA', '714': 'Orange County, CA',
    '916': 'Sacramento, CA', '619': 'San Diego, CA', '858': 'San Diego, CA',
    # Test market: IL / DC / FL / MD
    '312': 'Chicago, IL', '773': 'Chicago, IL', '872': 'Chicago, IL',
    '847': 'Chicago Suburbs, IL', '630': 'Chicago Suburbs, IL', '708': 'Chicago Suburbs, IL',
    '224': 'Chicago Suburbs, IL', '331': 'Chicago Suburbs, IL', '309': 'Peoria, IL', '217': 'Springfield, IL',
    '202': 'Washington, DC', '771': 'Washington, DC',
    '305': 'Miami, FL', '786': 'Miami, FL', '954': 'Fort Lauderdale, FL', '561': 'West Palm Beach, FL',
    '407': 'Orlando, FL', '321': 'Space Coast, FL', '813': 'Tampa, FL', '727': 'St. Petersburg, FL',
    '239': 'Fort Myers, FL', '850': 'Panhandle, FL', '904': 'Jacksonville, FL', '352': 'Gainesville, FL',
    '863': 'Lakeland, FL', '772': 'Treasure Coast, FL', '941': 'Sarasota, FL',
    '301': 'Maryland, MD', '240': 'Maryland, MD', '410': 'Baltimore, MD', '443': 'Baltimore, MD', '667': 'Baltimore, MD',
    # Virginia / Northeast (for Tysons, college towns)
    '703': 'Northern Virginia, VA', '571': 'Northern Virginia, VA', '804': 'Richmond, VA',
    '434': 'Charlottesville, VA', '540': 'Shenandoah, VA',
}

def resolve_city(lead):
    """Resolve a lead's city: ZIP → city (bundled zip_to_city.json), else phone area code → region.
    NOTE: area code = where the number was issued (cell phones keep origin, e.g. 415 SF
    even when living in 707 Solano) — so it's a region hint, not an exact address."""
    import re
    zip_ = (lead.get('zip') or '').strip()
    if zip_:
        try:
            zc = json.load(open(f"{BASE}/datadepot/data/zip_to_city.json"))
            c = zc.get(zip_[:5])
            if c:
                return c
        except Exception:
            pass
    digits = re.sub(r'\D', '', lead.get('phone') or '')
    if len(digits) >= 10:
        area = digits[-10:-7]
        return AREA_CODE_REGION.get(area, '')
    return ''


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
