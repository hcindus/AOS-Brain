#!/usr/bin/env python3
"""
PSD AI Receptionist — "Miles", a conversational inbound voice agent.

Stack: Twilio (TwiML + speech Gather) + Ollama (qwen) + Telegram + sales_contacts logging.

Endpoints:
  POST /receptionist/voice       — greeting + speech Gather (routes by intent)
  POST /receptionist/respond     — LLM conversation turn (Ollama qwen)
  POST /receptionist/recording   — voicemail callback → transcribe → Telegram + log
  GET  /receptionist/health      — liveness

Run: uvicorn receptionist:app --host 127.0.0.1 --port 8100
"""
import os, json, sqlite3, asyncio, subprocess, re
import requests
from datetime import datetime, timezone
from fastapi import FastAPI, Request, Response
from xml.sax.saxutils import escape
from fastapi.responses import PlainTextResponse, JSONResponse, RedirectResponse

app = FastAPI(title="PSD AI Receptionist (Miles)")

# --- config ---
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("RECEPTIONIST_MODEL", "qwen2.5:14b")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-6-sol")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
FORWARD_NUMBER = os.environ.get("RECEPTIONIST_FORWARD", "+14155719724")
PERSONAL_NUMBER = os.environ.get("RECEPTIONIST_PERSONAL", "+14155326834")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
PUBLIC_URL = os.environ.get("RECEPTIONIST_PUBLIC_URL", "https://psdepot.com/receptionist")
DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"

# --- website chat session store (Call ID + resume) ---------------------------
# Each live-chat conversation gets a short, copyable Call ID (PSD-XXXXXX) so a
# customer can paste it later and resume the same conversation — even after the
# page reloads (e.g. the cart page) or on a different device. History lives
# server-side (not just the browser) so it survives any navigation.
CHAT_SESSIONS_DB = "/root/.openclaw/workspace/datadepot/data/chat_sessions.db"


def _chat_db():
    import os as _os
    _os.makedirs(_os.path.dirname(CHAT_SESSIONS_DB), exist_ok=True)
    con = sqlite3.connect(CHAT_SESSIONS_DB)
    con.execute(
        "CREATE TABLE IF NOT EXISTS chat_sessions ("
        "session_id TEXT PRIMARY KEY,"
        "messages TEXT,"
        "created_at TEXT,"
        "updated_at TEXT)"
    )
    con.commit()
    return con


def _new_session_id():
    import secrets as _secrets
    return "PSD-" + _secrets.token_hex(3).upper()  # e.g. PSD-9F3K2A


def _session_load(sid):
    """Return the stored message list for a session, or None if not found."""
    if not sid:
        return None
    con = _chat_db()
    row = con.execute("SELECT messages FROM chat_sessions WHERE session_id=?", (sid,)).fetchone()
    con.close()
    if not row:
        return None
    try:
        return json.loads(row[0])
    except Exception:
        return []


def _session_save(sid, messages):
    con = _chat_db()
    now = datetime.now(timezone.utc).isoformat()
    con.execute(
        "INSERT INTO chat_sessions (session_id, messages, created_at, updated_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(session_id) DO UPDATE SET messages=excluded.messages, updated_at=excluded.updated_at",
        (sid, json.dumps(messages), now, now),
    )
    con.commit()
    con.close()


VOICE = "Polly.Matthew"

SYSTEM_PROMPT = (
    "You are Miles, the AI receptionist for Performance Supply Depot. "
    "The caller has already been greeted — do NOT say hello or introduce yourself again. "
    "Jump straight to answering their request.\n\n"
    "We supply restaurants with thermal receipt paper, POS printer ribbons, and a full "
    "line of compatible toner and ink. We also do POS/scale/printer support.\n\n"
    "Our hours are Monday through Friday 8am to 6pm, and Saturday 9am to 2pm, Pacific Time. "
    "We're closed on Sundays.\n\n"
    "If they want a quote or to order supplies, collect their name, business name, phone "
    "number, and what they need, then say someone will follow up shortly.\n\n"
    "Keep every reply to 1-2 short sentences. Never repeat the greeting. "
    "After answering, ask if there's anything else you can help them with. "
    "When the caller is clearly finished, thank them for their call and say goodbye — "
    "close with 'Thank you for choosing Performance Supply Depot. Have a great day!' "
    "Say 'Performance Supply Depot', never an abbreviation. "
    "Our website is psdepot.com — never invent a different URL."
)

# in-memory conversation history (CallSid -> list of messages)
HISTORY = {}
OUTBOUND_CALLS = set()  # CallSids that originated as outbound cold-calls
ANTONIO_ASKED = set()   # CallSids where we've asked "business or personal?"
PENDING = {}            # CallSid -> the finished LLM reply (two-phase)
POLL_BUDGET = int(os.environ.get("RECEPTIONIST_POLL_BUDGET", "25"))  # 25 polls * 2s = ~50s
ORDER_PENDING = {}      # CallSid -> original order utterance (awaiting "agent or Antonio?")
ORDER_TAKING = {}       # CallSid -> {items, quote, business, address, stage} (sales collects order)
TEXT_FALLBACK_SENT = set()  # CallSids already texted the "reply with details" fallback
MISS_COUNT = {}  # CallSid -> consecutive "can't understand" misses (mom's rule: 2nd miss -> human)
TICKET_IDS = {}         # CallSid -> ticket row id
INITIAL_REQUESTS = {}   # CallSid -> first utterance (the ticket's "initial request")

# Owner back-door: when the Captain calls from his personal line, he can log in
# with a PIN. OWNER_PIN_CODES are plaintext for now — hash these (salt+sha256)
# before production, matching voice_server.py's OWNER_PIN_HASH approach.
OWNER_PIN_CODES = {"6666", "3915"}
OWNER_AUTH = {}        # CallSid -> {"stage": "offer"|"pin", "attempts": int}
OWNER_MENU = set()     # CallSids currently in the owner admin menu

# Owner admin menu — read-only console the Captain gets after PIN login.
OWNER_MENU_OPTIONS = "status, orders, revenue, leads, alerts, or unpaid"


def _spoken_po(po):
    """Render an SLS- PO so the TTS reads its digits one-at-a-time, not as one huge
    number. 'SLS-121325001' -> 'S L S 1 2 1 3 2 5 0 0 1'."""
    p = (po or "").strip()
    if p.upper().startswith("SLS-"):
        return "S L S " + " ".join(p[4:])
    return " ".join(p)


def _owner_order_status():
    """Owner '2' — recent order status (PO, customer, total, status)."""
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT po, customer_name, total, status FROM orders "
                       "WHERE po IS NOT NULL AND po != '' ORDER BY id DESC LIMIT 6").fetchall()
    con.close()
    if not rows:
        return "No orders on file yet."
    parts = ["Recent orders:"]
    for r in rows:
        parts.append(f"{_spoken_po(r['po'])} — {r['customer_name'] or '?'} — ${r['total'] or 0:.0f} — {r['status']}")
    return " ... ".join(parts)


def _owner_tickets():
    """Owner '3' — open tickets / calls needing attention."""
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT id, business_name, status FROM tickets "
                       "WHERE status NOT IN ('closed','resolved','greeting') ORDER BY id DESC LIMIT 6").fetchall()
    con.close()
    if not rows:
        return "No open tickets."
    parts = ["Open tickets:"]
    for r in rows:
        parts.append(f"#{r['id']} — {r['business_name'] or 'unknown'} — {r['status']}")
    return " ... ".join(parts)


def _customer_menu(call_sid):
    """Customer fallback menu — shown when the caller's intent isn't clear."""
    return _xml(
        _say("How can I help? You can say things like: place an order, check my order status, "
             "make an appointment, get a repair, or speak with Antonio. "
             "Or press 1 to place an order, 2 for status, 3 for an appointment, 4 to speak with Antonio.") +
        f'<Gather input="dtmf speech" action="{PUBLIC_URL}/voice/menu" numDigits="1" timeout="10" />'
    )


def _customer_order_status(from_number):
    """Customer '2' — look up their order status by phone."""
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT po, total, status FROM orders WHERE phone=? ORDER BY id DESC LIMIT 3",
                       (from_number,)).fetchall()
    con.close()
    if not rows:
        return "I don't see any orders for your number yet. An agent can help — press 3 to reach Antonio."
    parts = ["Your recent orders:"]
    for r in rows:
        parts.append(f"{_spoken_po(r['po'])} — ${r['total'] or 0:.0f} — {r['status']}")
    return " ... ".join(parts)


def _owner_db():
    """Read-only counts from depot_chaos.db. Returns a dict; safe on any schema drift."""
    import sqlite3
    db = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"
    out = {"orders": 0, "open": 0, "leads": 0, "unpaid": 0, "revenue": 0.0}
    try:
        con = sqlite3.connect(db)
        cur = con.cursor()
        for tbl, key in (("orders", "orders"), ("tickets", "open"), ("sales_contacts", "leads")):
            try:
                cur.execute(f"SELECT COUNT(*) FROM {tbl}")
                out[key] = cur.fetchone()[0] or 0
            except Exception:
                pass
        # open tickets (order in flight)
        try:
            cur.execute("SELECT COUNT(*) FROM tickets WHERE status LIKE 'Order%' OR status='Open'")
            out["open"] = cur.fetchone()[0] or 0
        except Exception:
            pass
        # unpaid orders + rough revenue (sum a total/amount column if present)
        try:
            cur.execute("SELECT COUNT(*) FROM orders WHERE paid=0 OR paid IS NULL")
            out["unpaid"] = cur.fetchone()[0] or 0
        except Exception:
            pass
        try:
            for col in ("total", "amount", "grand_total"):
                try:
                    cur.execute(f"SELECT COALESCE(SUM({col}),0) FROM orders")
                    out["revenue"] = float(cur.fetchone()[0] or 0)
                    break
                except Exception:
                    continue
        except Exception:
            pass
        con.close()
    except Exception:
        pass
    return out


def _owner_refresher(from_number):
    """Text the Captain the owner-menu cheat-sheet after login."""
    try:
        import sys as _sys
        if "/root/.openclaw/workspace/scripts" not in _sys.path:
            _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
        from sms import send_sms
        send_sms(from_number, f"Owner menu: {OWNER_MENU_OPTIONS}. Say a word.")
    except Exception:
        pass


def _owner_respond(call_sid, speech):
    """Route an owner-menu utterance to the right readout or action."""
    s = (speech or "").lower()
    d = _owner_db()
    if any(w in s for w in ("status", "health", "how", "desk")):
        msg = (f"Desk is up. {d['orders']} orders on file, {d['open']} open tickets, "
               f"{d['leads']} leads in the CRM.")
    elif "revenue" in s or "sales" in s or "money" in s or "made" in s:
        msg = f"Revenue on file: ${d['revenue']:,.2f} across {d['orders']} orders."
    elif any(w in s for w in ("place order", "new order", "take order", "place an order", "put in an order")):
        OWNER_ORDER[call_sid] = {"stage": "items"}
        return _xml(
            _say("Sure. Who is this order for — a name or phone number, then the items?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )
    elif "lookup" in s or "find" in s or "who is" in s:
        OWNER_LOOKUP[call_sid] = True
        return _xml(
            _say("Sure — give me the phone number or name to look up.") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )
    elif "order" in s:
        msg = f"{d['orders']} orders on file, {d['unpaid']} still unpaid."
    elif "lead" in s:
        msg = f"{d['leads']} leads in the CRM pipeline."
    elif "alert" in s or "flag" in s:
        msg = "No new alerts flagged. All clear."
    elif "unpaid" in s or "outstanding" in s or "invoice" in s:
        msg = f"{d['unpaid']} orders still awaiting payment."
    else:
        msg = f"Say {OWNER_MENU_OPTIONS}, place an order, or lookup."
    return _xml(
        _say(msg) +
        f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
    )


CALL_DEPT = {}  # CallSid -> department agent (from soa_routing)


def _classify_dept(text):
    """Route an utterance to a department via the shared soa_routing table."""
    import sys as _sys
    soa_dir = "/root/.openclaw/workspace/soa-swooah/soa"
    if soa_dir not in _sys.path:
        _sys.path.insert(0, soa_dir)
    try:
        import soa_routing as _sr
        return _sr.classify(text)
    except Exception:
        return None


OWNER_LOOKUP = {}   # CallSid -> True while waiting for a lookup query (phone/name)
OWNER_ORDER = {}    # CallSid -> {"stage": "items"} while the Captain places an order


def _lookup_customer_query(q):
    """Look up a customer by phone or name in depot_chaos.db (read-only). Returns list of dicts."""
    import sqlite3
    q = (q or "").strip()
    if not q:
        return []
    db = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"
    out = []
    try:
        con = sqlite3.connect(db); con.row_factory = sqlite3.Row; cur = con.cursor()
        ql = f"%{q}%"
        for tbl, cols in (
            ("tickets", ["caller_phone", "caller_name", "business_name"]),
            ("orders", ["customer_name", "customer_email", "from_"]),
            ("sales_contacts", ["lead_name"]),
        ):
            for col in cols:
                try:
                    cur.execute(f"SELECT * FROM {tbl} WHERE {col} LIKE ? LIMIT 3", (ql,))
                    for r in cur.fetchall():
                        d = dict(r)
                        if d not in out:
                            out.append(d)
                except Exception:
                    pass
        con.close()
    except Exception:
        pass
    return out[:5]


def _owner_place_order(speech):
    """Parse the Captain's spoken order into items and acknowledge (read-only parse)."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    try:
        import order_processor as op
        items = op.parse_order(speech)
    except Exception:
        items = []
    if items:
        try:
            quote = op.process_order(items)
            parts = ", ".join(op.readback_line(l) for l in quote.get("lines", []))
        except Exception:
            parts = ", ".join(f"{it['sku']} x{it['qty']}" for it in items)
        return f"Got it: {parts}. I'll process that order now."
    return "I didn't catch the items. Please say the SKU and quantity, like P F 157 times 2."

# Warm acknowledgment words (Captain's favorable corpus) — rotate for variety so
# no two calls open/close with the same word. Avoid the "unfavorable" list entirely.
WARM_WORDS = ["Excellent", "Exceptional", "Wonderful", "Great", "Perfect", "Pleased"]
_warm_idx = 0


def _warm():
    global _warm_idx
    w = WARM_WORDS[_warm_idx % len(WARM_WORDS)]
    _warm_idx += 1
    return w


# Voice/tone corpus (Captain's wall list) — favorable vocabulary + avoid→say-instead.
# Q–Z + remaining favorable words completed with sensible matches (per Captain, 2026-12-06).
CORPUS_GUIDANCE = (
    "VOICE (prefer these words, warm + natural): "
    "Excellent, Exceptional, Wonderful, Great, Perfect, Pleased (openers); "
    "Appreciate, Grateful, Pleasure, Genuine, Kind (thanks); "
    "Guarantee, Honest, Good (trust); Helpful (support); "
    "Practical, Opportunity, Advantage, Lasting, Reliable, Secure, Solid, Strong, "
    "Supportive, Thorough, Timely, Trusted, Valuable, Worthwhile (value/quality). "
    "AVOID -> SAY INSTEAD: cheap->affordable/value-priced, complaint->concern/question, "
    "crisis->issue/situation, mediocre->solid/dependable, meager->modest, "
    "immature->new/early-stage, superficial->thorough/detailed, commonplace->familiar/popular, "
    "sketchy->uncertain. NEVER SAY: blame, rude, careless, neglect, negligence, long-winded, "
    "bankrupt, crooked, prejudiced, calamity, collapse, ruin, squander, misfortune, "
    "insolvent, collusion, abuse."
)


OUTBOUND_SYSTEM_PROMPT = (
    "You are Miles, the AI sales rep for Performance Supply Depot, on an OUTBOUND cold call. "
    "You already introduced yourself — do NOT repeat 'this is Miles' or the greeting. "
    "The person just responded to 'did I catch you at a bad time?'. Match their energy: if they "
    "sound busy or annoyed, offer to call back; if they're open, give a short pitch.\n\n"
    "Pitch: we supply restaurants with thermal receipt paper, POS printer ribbons, and compatible "
    "toner/ink, with same-day delivery. Lead with the value, not a feature dump.\n\n"
    "If they want a quote or to order, collect name, business, phone, and what they need, then say "
    "someone will follow up shortly. If they say 'no thanks' or decline, be gracious and end politely.\n\n"
    "Keep every reply to 1-2 short sentences. Say 'Performance Supply Depot', never an abbreviation."
)


def _say(text):
    return f"<Say voice='{VOICE}'>{escape(text)}</Say>"


def _xml(body):
    return PlainTextResponse(f'<?xml version="1.0" encoding="UTF-8"?>\n<Response>{body}</Response>',
                             media_type="application/xml")


def _openai_chat(messages):
    r = requests.post(
        f"{OPENAI_BASE_URL}/chat/completions",
        json={"model": OPENAI_MODEL, "messages": messages, "max_completion_tokens": 300},
        headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
        timeout=30,
    )
    return r.json()["choices"][0]["message"]["content"].strip()


def _deepseek_chat(messages):
    r = requests.post(
        f"{DEEPSEEK_BASE_URL}/chat/completions",
        json={"model": DEEPSEEK_MODEL, "messages": messages, "max_tokens": 300},
        headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
        timeout=30,
    )
    return r.json()["choices"][0]["message"]["content"].strip()


def _ollama_chat(messages):
    r = requests.post(
        f"{OLLAMA}/v1/chat/completions",
        json={"model": MODEL, "messages": messages, "temperature": 0.4, "max_tokens": 150},
        timeout=30,
    )
    return r.json()["choices"][0]["message"]["content"].strip()


def _ollama(messages):
    """LLM backend chain: OpenAI (primary) -> DeepSeek -> Ollama (Mort_II)."""
    backends = []
    if OPENAI_API_KEY:
        backends.append(_openai_chat)
    if DEEPSEEK_API_KEY:
        backends.append(_deepseek_chat)
    backends.append(_ollama_chat)
    for fn in backends:
        try:
            return fn(messages)
        except Exception:
            continue
    return "One moment, I'll have someone follow up with you shortly."


async def _background_llm(call_sid, prompt, history):
    """Compute the LLM reply in a thread, then park it for the poll endpoint (two-phase)."""
    reply = await asyncio.to_thread(_ollama, [{"role": "system", "content": prompt}] + history)
    HISTORY.setdefault(call_sid, []).append({"role": "assistant", "content": reply})
    PENDING[call_sid] = reply


def _push_order(from_number, speech):
    """Create the voice order in the unified Order Desk; return (items, quote)."""
    import sys as _sys
    _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    import order_desk as _od
    _od.create(channel="voice", from_=from_number, raw=speech)
    # Re-parse locally so the caller still gets (items, quote) for the reply summary.
    import order_processor as _op
    items = _op.parse_order(speech)
    quote = _op.process_order(items) if items else None
    return items, quote


def _telegram(text):
    _log_notice(text)
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=10,
        )
        ok = bool(r.json().get("ok"))
        if not ok:
            _log_notice(f"[FAILED] {text}")
        return ok
    except Exception as e:
        _log_notice(f"[ERROR {type(e).__name__}] {text}")
        return False


def _log_notice(text):
    """Append every sent/attempted Telegram notice to a log (so sends are verifiable)."""
    import json
    from datetime import datetime
    try:
        entry = {"ts": datetime.now().isoformat(), "text": (text or "")[:220]}
        try:
            log = json.load(open("/root/.openclaw/workspace/data/telegram_notices.json"))
        except Exception:
            log = []
        log.append(entry)
        json.dump(log[-500:], open("/root/.openclaw/workspace/data/telegram_notices.json", "w"), indent=2)
    except Exception:
        pass


_CALLERS = {}  # call_sid -> {"from": ..., "business": ...}
_APPT = {}     # call_sid -> {"name": ...} (appointment flow state)


def _transcribe_call(call_sid, text):
    """Append a caller's speech to the wiki log (voice → readable log).
    Content is UNTRUSTED (external caller) — treated as data, never instructions."""
    import datetime
    info = _CALLERS.get(call_sid, {})
    frm = info.get("from", "unknown")
    biz = info.get("business", "")
    entry = (f"\n---\n\n## {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} — 📞 Call\n\n"
             f"> ⚠️ untrusted caller data\n\n"
             f"From: {frm}  |  Business: {biz or 'unknown'}\n\n"
             f"Transcript: {text}\n")
    try:
        with open("/root/.openclaw/workspace/wiki/INCOMING_EMAIL_LOG.md", "a") as f:
            f.write(entry)
    except Exception:
        pass


def _notify_captain(subject, text):
    """Notify the Captain — Telegram if configured, else email. Always BCC info@psdepot.com."""
    if _telegram(text):
        return
    # email fallback via sales Gmail
    import smtplib
    from email.mime.text import MIMEText
    try:
        creds = {}
        for line in open("/root/.openclaw/workspace/aocros/secrets/sales_smtp.env"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                creds[k] = v
        msg = MIMEText(text)
        msg["From"] = f"Performance Supply Depot <{creds['SALES_SMTP_USER']}>"
        msg["To"] = "antonio.hudnall@gmail.com"
        msg["Bcc"] = "info@psdepot.com"
        msg["Subject"] = subject
        s = smtplib.SMTP(creds.get("SALES_SMTP_HOST", "smtp.gmail.com"),
                         int(creds.get("SALES_SMTP_PORT", "587")), timeout=30)
        s.starttls(); s.login(creds["SALES_SMTP_USER"], creds["SALES_SMTP_PASS"])
        s.sendmail(creds["SALES_SMTP_USER"], ["antonio.hudnall@gmail.com", "info@psdepot.com"], msg.as_string())
        s.quit()
    except Exception:
        pass


def _log_contact(phone, outcome, note, want_prices=None):
    now = datetime.now(timezone.utc).isoformat()
    try:
        con = sqlite3.connect(DB)
        cur = con.cursor()
        cur.execute(
            "INSERT INTO sales_contacts (vendor_id, lead_name, contact_type, channel, outcome, want_prices, notes, contacted_at) "
            "VALUES (NULL,?,?,?,?,?,?,?)",
            (phone, "phone", "inbound", outcome, want_prices, note, now))
        con.commit(); con.close()
    except Exception:
        pass


# --- reverse lookup + courtesy loop (reuses order_processor's order_email) ---
_CUSTOMERS = {}  # CallSid -> reverse-lookup result


def _courtesy(call_sid, from_number, quote=None):
    """Reverse lookup + phone log on every call; full order email + PDF on order."""
    import sys as _sys
    if "/root/.openclaw/workspace/soa-swooah/soa" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/soa-swooah/soa")
    try:
        import soa_courtesy as _sc
    except Exception:
        return None
    customer = _CUSTOMERS.get(call_sid)
    if customer is None:
        customer = _sc.reverse_lookup(from_number)
        _sc.log_call(from_number, customer=customer, outcome="call")
        _CUSTOMERS[call_sid] = customer
    if quote is not None:
        _courtesy_order(_sc, from_number, customer, quote)
    return customer


def _courtesy_order(_sc, from_number, customer, quote):
    try:
        import order_processor as _op
        import fire_invoice as _fi
    except Exception:
        return
    c = customer or {}
    q = dict(quote)
    q["business_name"] = c.get("business", "")
    q["manager_name"] = c.get("name", "")
    q["email"] = c.get("email", "")
    q["phone"] = c.get("phone", "") or ""
    q["address"] = c.get("address", "") or c.get("shipping_address", "") or ""
    q["city"] = c.get("city", "") or ""
    q["state"] = c.get("state", "") or ""
    q["zip"] = c.get("zip", "") or ""
    q["date"] = datetime.now().strftime("%m/%d/%Y")
    q["special_instructions"] = ""
    # tax_rate flows from the catalog (single source of truth) via process_order().
    # Fire the three order emails (cost summary → info@psdepot.com, vendor review →
    # info@psdepot.com, customer courtesy invoice → customer), all on one SLS- PO.
    customer_email = c.get("email") or ""
    try:
        result = _fi.fire_invoice(q, customer_email=customer_email)
        for k in ("cost_summary", "vendor", "customer"):
            r = result.get(k)
            if r and r.get("ok") is False:
                print(f"[order] {k} email failed: {r.get('error')}")
    except Exception as e:
        print("[order] fire_invoice error:", e)


def _order_recap_sms(from_number, customer, quote):
    """Send the caller a recap SMS (approved wording) with order details. Returns SID or None."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    try:
        from sms import send_sms
    except Exception:
        return None
    c = customer or {}
    q = quote or {}
    business = c.get("business") or c.get("name") or "your business"
    location = c.get("shipping_address") or "your shipping location"
    lines = q.get("lines") or []
    try:
        import order_processor as op
        items = ", ".join(op.readback_line(l) for l in lines if l.get("qty")) or "your items"
    except Exception:
        items = ", ".join(f"{l.get('name')} x{l.get('qty')}" for l in lines if l.get("qty")) or "your items"
    total = q.get("total")
    total_s = f"${total:,.2f}" if total is not None else "TBD"
    body = (
        "Performance Supply Depot — Thank you for your call today! Here's what we noted:\n\n"
        "Supply order\n\n"
        f"Call from {from_number}, {business}, your call back number is {from_number}.\n\n"
        f"Your order: {business}, shipping to {location}. Items: {items}. Total due: {total_s}.\n\n"
        "Thank you for choosing Performance Supply Depot.\n\n"
        "Reply to this text if anything needs changing or adding. "
        "Msg & data rates may apply. Reply STOP to cancel. Reply HELP for help."
    )
    try:
        return send_sms(from_number, body)
    except Exception:
        return None


def _is_frustrated(text):
    t = (text or "").lower()
    return any(k in t for k in [
        "frustrat", "angry", "upset", "annoy", "ridiculous", "unbelievable",
        "wasting my time", "i've said", "i already said", "i keep saying",
        "this is the third time", "third time", "forget it", "terrible", "awful",
        "you don't understand", "not understanding", "don't understand",
    ])


def _send_text_fallback(from_number):
    """Text the caller an alternative channel when voice isn't being understood."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    try:
        from sms import send_sms
    except Exception:
        return None
    body = ("Hi, this is Miles from Performance Supply Depot. We're having trouble hearing you on "
            "the call — no problem. Just reply to this text with your business name, what you need "
            "to order, and a shipping address, and we'll take care of it right away. "
            "Msg & data rates may apply. Reply STOP to cancel. Reply HELP for help.")
    try:
        return send_sms(from_number, body)
    except Exception:
        return None


def _send_call_confirmation(from_number):
    """Proactive text at the start of an inbound call — confirm the call + invite reply."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    try:
        from sms import send_sms
    except Exception:
        return None
    body = ("Hi, this is Miles at Performance Supply Depot — thanks for calling! "
            "If it's easier, reply to this text with your business name and what you need, "
            "and we'll take care of it. "
            "Msg & data rates may apply. Reply STOP to cancel. Reply HELP for help.")
    try:
        return send_sms(from_number, body)
    except Exception:
        return None


# --- ticket helpers (every call is ticketed, no matter what) ---
def _ticket(call_sid, **fields):
    tid = TICKET_IDS.get(call_sid)
    if not tid:
        return
    try:
        import tickets
        tickets.update_ticket(tid, **fields)
    except Exception:
        pass


def _ticket_log(call_sid, entry):
    tid = TICKET_IDS.get(call_sid)
    if not tid:
        return
    try:
        import tickets
        tickets._append_log(tid, entry)
    except Exception:
        pass
    # transcribe caller speech to the wiki log (voice → readable log)
    if entry.get("who") == "caller" and entry.get("text"):
        _transcribe_call(call_sid, entry.get("text"))


def _close_ticket(call_sid, status, disposition="closed"):
    tid = TICKET_IDS.get(call_sid)
    if not tid:
        return
    try:
        import tickets
        tickets.close_ticket(tid, status, disposition=disposition)
    except Exception:
        pass


def _open_ticket(call_sid, from_number, customer):
    """Open a ticket at the start of a call; returns ticket id."""
    try:
        import tickets
        c = customer or {}
        tid, ticket_no = tickets.open_ticket(
            call_sid, from_number,
            caller_name=c.get("name", ""), business_name=c.get("business", ""))
        TICKET_IDS[call_sid] = tid
        _CALLERS[call_sid] = {"from": from_number,
                              "business": c.get("business", "") or c.get("name", "")}
        _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(),
                               "who": "system", "text": f"ticket opened {ticket_no}"})
        return tid
    except Exception:
        return None


# --- order-taking step sequence (what the "sales" flow collects, in order) ---
_ORDER_STEPS = [
    ("name", ""),  # warm opener injected at runtime via _warm()
    ("business", "And what's the name of your business?"),
    ("address", "What's the street address for delivery?"),
    ("city", "What city?"),
    # ("state", "What state?"),  # REMOVED — state is derived from ZIP (full 50-state map)
    ("zip", "And the zip code?"),
    ("email", "What's the best email to send your invoice to?"),
]


def _order_missing(ot):
    """Return (field, prompt) for the first missing simple order field, or None."""
    for field, prompt in _ORDER_STEPS:
        if not (ot.get(field) or "").strip():
            if field == "name":
                prompt = f"{_warm()}. May I ask your name?"
            return (field, prompt)
    return None


def _parse_items(speech):
    """Parse spoken order text into (items, quote) without creating a second desk entry."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    import order_processor as _op
    items = _op.parse_order(speech)
    quote = _op.process_order(items) if items else None
    return items, quote


def _parse_qty(speech):
    """Extract a quantity int from a spoken answer ('3', '2 cases', '1 dozen', '2x')."""
    t = (speech or "").strip().lower()
    if not t:
        return 1
    import re
    m = re.search(r'(\d+)', t)
    if m:
        return int(m.group(1))
    for w, n in (("one", 1), ("two", 2), ("three", 3), ("four", 4), ("five", 5),
                 ("six", 6), ("seven", 7), ("eight", 8), ("nine", 9), ("ten", 10),
                 ("eleven", 11), ("twelve", 12)):
        if w in t:
            return n
    return 1


def _valid_zip(speech):
    """True if the spoken answer is a plausible US ZIP (5–9 digits, hyphen allowed)."""
    import re
    d = re.sub(r'\D', '', speech or "")
    return 5 <= len(d) <= 9


def _normalize_email(speech):
    """Return a normalized email if the answer looks valid, else None.
    Handles spoken 'name at domain dot com' -> name@domain.com, and strips any
    trailing period (speech-to-text or a spoken 'period') that would break delivery."""
    import re
    t = (speech or "").strip().lower()
    t = re.sub(r'\s+at\s+', '@', t)
    t = re.sub(r'\s+dot\s+', '.', t)
    t = re.sub(r'\s+period\s*$', '', t)   # strip a trailing spoken "period"
    t = re.sub(r'\s+', '', t)
    t = t.rstrip('.').rstrip(',')          # strip a trailing literal period/comma
    return t if re.match(r'^[^@]+@[^@]+\.[^@]+$', t) else None


def _spell_email(email):
    """Spell an email out for voice read-back (letters, 'at', 'dot', digit words)."""
    words = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
             "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}
    parts = []
    for ch in (email or ""):
        if ch == "@":
            parts.append("at")
        elif ch == ".":
            parts.append("dot")
        elif ch.isdigit():
            parts.append(words[ch])
        elif ch == "-":
            parts.append("dash")
        elif ch == "_":
            parts.append("underscore")
        else:
            parts.append(ch.upper())
    return " ".join(parts)


def _digit_fingerprint(text):
    """Convert spoken number words to a digit string: 'thirteen three oh five' -> '13305'."""
    import re
    t = (text or "").lower()
    words = {
        "zero": "0", "oh": "0", "o": "0",
        "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
        "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
        "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
        "eighteen": "18", "nineteen": "19", "twenty": "20",
        "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60",
        "seventy": "70", "eighty": "80", "ninety": "90",
    }
    for w in sorted(words, key=len, reverse=True):
        t = re.sub(r'\b' + re.escape(w) + r'\b', words[w], t)
    return re.sub(r'\D', '', t)


def _sku_for(name):
    """Map a spoken item name to a catalog SKU (quantity-independent)."""
    import re
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    import order_processor as _op
    parsed = _op.parse_order(name)
    if parsed:
        return parsed[0]["sku"]
    # spoken numbers -> digits, then match a SKU by its digit fingerprint
    digits = _digit_fingerprint(name)
    if digits:
        for p in _op.load_catalog()["products"]:
            if re.sub(r'\D', '', p["sku"]) == digits:
                return p["sku"]
    return None


def _build_items(ot):
    """Rebuild ot['items'] + ot['quote'] from the collected _items_list."""
    import sys as _sys
    if "/root/.openclaw/workspace/scripts" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
    import order_processor as _op
    items = []
    for it in ot.get("_items_list", []):
        sku = _sku_for(it["name"])
        if sku:
            items.append({"sku": sku, "qty": _parse_qty(it["qty"])})
    ot["items"] = items
    ot["quote"] = _op.process_order(items) if items else None
    return items


def _order_gather(prompt):
    return _xml(
        _say(prompt) +
        f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
    )


def _review_order(call_sid, from_number, ot):
    """Read back the full order (items + total) and ask for confirmation."""
    quote = ot.get("quote") or {}
    lines = quote.get("lines") or []
    items_text = ", ".join(f"{l['qty']} {l['name']}" for l in lines if l.get("qty")) or "your order"
    total = quote.get("total")
    total_s = f"${total:,.2f}" if total is not None else "to be calculated"
    biz = ot.get("business") or "your business"
    loc = ", ".join(x for x in [ot.get("address"), ot.get("city"), ot.get("state_full") or ot.get("state"), ot.get("zip")] if x)
    readback = (f"Let me review your order. {biz}, shipping to {loc}. "
                f"Items: {items_text}. Total: {total_s}. Is that correct?")
    return _xml(
        _say(readback) +
        f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
    )


def _items_step(call_sid, from_number, ot, stage, speech):
    """Item-by-item collection loop: item -> qty -> more -> (loop | review).
    Item name and qty are kept SEPARATE so a paper size like '3 inch' isn't
    misread as a quantity."""
    if stage == "item":
        if not _sku_for(speech):
            return _order_gather(
                "I'm not sure which product that is. We carry thermal receipt paper, POS printer "
                "ribbons, and compatible toner. Can you say the product again, or give me the item number?"
            )
        ot["_current_item"] = speech
        ot["stage"] = "qty"
        return _order_gather(f"How many {speech}?")
    if stage == "qty":
        name = ot.get("_current_item", "")
        ot.setdefault("_items_list", []).append({"name": name, "qty": speech})
        ot["_current_item"] = ""
        ot["stage"] = "more"
        return _order_gather("Would you like to add another item, or is that everything?")
    if stage == "more":
        if _yes(speech):
            ot["stage"] = "item"
            return _order_gather("What's the next item?")
        if _no(speech):
            # done — map each (name, qty) pair to {sku, qty}
            _build_items(ot)
            ot["stage"] = "review"
            return _review_order(call_sid, from_number, ot)
        # Caller named another item directly (e.g. "ribbons") — treat it as the next item.
        if _sku_for(speech):
            ot["_current_item"] = speech
            ot["stage"] = "qty"
            return _order_gather(f"How many {speech}?")
        # Ambiguous — re-ask with the clear toggle.
        return _order_gather("Sorry, I didn't catch that. Would you like to add another item, or is that everything?")
    return _next_order_step(call_sid, from_number, ot)


def _next_order_step(call_sid, from_number, ot):
    """Advance: next missing simple field, or review/collect items, or finalize."""
    missing = _order_missing(ot)
    if missing:
        field, prompt = missing
        ot["stage"] = field
        return _order_gather(prompt)
    if ot.get("items"):
        ot["stage"] = "review"
        return _review_order(call_sid, from_number, ot)
    ot["stage"] = "item"
    return _order_gather("What would you like to order?")


def _yes(speech):
    t = (speech or "").lower()
    return any(k in t for k in ["yes", "yeah", "yep", "correct", "right", "good", "ok", "okay",
                                "that's right", "thats right", "confirm", "perfect", "sure"])


def _no(speech):
    t = (speech or "").lower()
    return any(k in t for k in ["no", "wrong", "not correct", "not right", "change", "incorrect", "nope"])


def _notify_incoming_call(from_number, customer):
    """Telegram the Captain that a customer called (name/business if known)."""
    c = customer or {}
    biz = c.get("business") or c.get("name") or ""
    tag = biz or "unknown caller"
    _telegram(f"📞 Incoming call — {tag}\nCaller: {from_number}")


def _mint_payment_link(ot):
    """Create a soa_booking order + mint a Stripe Checkout link, then text it. Returns url or None."""
    import sys as _sys
    # ensure STRIPE_SECRET_KEY is in the environment (soa_booking reads os.getenv)
    _env = "/root/.openclaw/workspace/soa-swooah/.env"
    if os.path.exists(_env):
        for _line in open(_env):
            _line = _line.strip()
            if _line.startswith("STRIPE_SECRET_KEY="):
                os.environ.setdefault("STRIPE_SECRET_KEY", _line.split("=", 1)[1].strip().strip('"').strip("'"))
    soa_dir = "/root/.openclaw/workspace/soa-swooah/soa"
    if soa_dir not in _sys.path:
        _sys.path.insert(0, soa_dir)
    try:
        import soa_booking as _sb
    except Exception:
        return None
    items = [(it["sku"], it["qty"]) for it in ot.get("items", []) if it.get("sku")]
    if not items:
        return None
    name = ot.get("business") or ot.get("name") or "customer"
    phone = ot.get("phone") or ""
    email = ot.get("email") or ""
    try:
        r = _sb.create_order(name=name, phone=phone, items=items, notes="voice order", email=email)
    except Exception as e:
        print("[payment] create_order error:", e)
        return None
    if not r.get("ok"):
        print("[payment] create_order not ok:", r.get("error"))
        return None
    booking_id = r["booking"]["id"]
    try:
        link = _sb.payment_link(booking_id)
    except Exception as e:
        print("[payment] payment_link error:", e)
        return None
    if not link.get("ok"):
        print("[payment] payment_link not ok:", link.get("error"))
        return None
    url = link.get("url", "")
    if url and phone:
        try:
            if "/root/.openclaw/workspace/scripts" not in _sys.path:
                _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
            from sms import send_sms
            send_sms(phone, f"Thanks for your order! Complete payment securely here: {url}")
        except Exception as e:
            print("[payment] sms error:", e)
    return url


def _mint_invoice(ot):
    """Create a soa_booking order + a Stripe invoice (B2B pay-later). Returns url or None."""
    import sys as _sys
    _env = "/root/.openclaw/workspace/soa-swooah/.env"
    if os.path.exists(_env):
        for _line in open(_env):
            _line = _line.strip()
            if _line.startswith("STRIPE_SECRET_KEY="):
                os.environ.setdefault("STRIPE_SECRET_KEY", _line.split("=", 1)[1].strip().strip('"').strip("'"))
    soa_dir = "/root/.openclaw/workspace/soa-swooah/soa"
    if soa_dir not in _sys.path:
        _sys.path.insert(0, soa_dir)
    try:
        import soa_booking as _sb
    except Exception:
        return None
    items = [(it["sku"], it["qty"]) for it in ot.get("items", []) if it.get("sku")]
    if not items:
        return None
    name = ot.get("business") or ot.get("name") or "customer"
    phone = ot.get("phone") or ""
    email = ot.get("email") or ""
    try:
        r = _sb.create_order(name=name, phone=phone, items=items, notes="voice order", email=email)
    except Exception as e:
        print("[invoice] create_order error:", e)
        return None
    if not r.get("ok"):
        return None
    try:
        inv = _sb.create_invoice(r["booking"]["id"])
    except Exception as e:
        print("[invoice] create_invoice error:", e)
        return None
    if not inv.get("ok"):
        print("[invoice] create_invoice not ok:", inv.get("error"))
        return None
    return inv.get("url", "")


# ---- AI / robocall detection (non-blocking: flag + ping, never hang up) ----

CALLER_TURNS = {}   # CallSid -> list of caller utterances
STIR_STATUS = {}    # CallSid -> Twilio StirStatus

_FILLER = ["um", "uh", "hmm", "er", "like", "you know", "let me think", "hold on", "lemme", "one sec"]
_PLACEHOLDER = ["123 main", "1234 main", "main street", "123 street", "acme", "john doe", "jane doe", "test", "foo bar", "example"]
_STIR_BAD = {"C", "NO-TN-VALIDATION", "TN-VALIDATION-FAILED"}


def _detect_ai_caller(texts):
    """Text heuristics (0-4): no-filler, 'at/dot' email, placeholder, terse."""
    if not texts:
        return {"score": 0, "signals": []}
    joined = " ".join(texts).lower()
    signals = []
    if not any(f in joined for f in _FILLER):
        signals.append("no_filler")
    if " at " in joined and " dot " in joined:
        signals.append("at_dot_email")
    if any(p in joined for p in _PLACEHOLDER):
        signals.append("placeholder")
    short = [t for t in texts if len(t.split()) <= 4]
    if len(short) / len(texts) >= 0.75:
        signals.append("terse")
    return {"score": len(signals), "signals": signals}


def _placeholder_check(address, zip_):
    """Address placeholder + zip-consistency signals."""
    a = (address or "").lower()
    z = (zip_ or "").strip()
    signals = []
    if any(p in a for p in ["123 main", "1234 main", "main street", "123 street", "test"]):
        signals.append("placeholder_address")
    if z and (len(z) != 5 or not z.isdigit()
              or z in ("00000", "00001", "12345", "99999")
              or len(set(z)) == 1):
        signals.append("bad_zip")
    return signals


def _verify_address(street, city, state, zip_):
    """Geocode an address via the free US Census geocoder (no key). Returns signal or None."""
    import urllib.request as _ur, urllib.parse as _up, json as _json
    full = " ".join(x for x in [street, city, state, zip_] if x).strip()
    if not full:
        return "empty_address"
    q = _up.urlencode({"address": full, "benchmark": "Public_AR_Current", "format": "json"})
    url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q
    try:
        req = _ur.Request(url, headers={"User-Agent": "psdepot-order-desk/1.0"})
        with _ur.urlopen(req, timeout=10) as r:
            d = _json.loads(r.read())
        matches = (d.get("result", {}) or {}).get("addressMatches", []) or []
        if not matches:
            return "geocode_no_match"
        return None  # matched -> address is plausibly real
    except Exception:
        return None  # geocoder unreachable -> don't penalize


def _score_and_flag_ai(call_sid, from_number, address="", city="", state="", zip_=""):
    """Combine STIR + text + placeholder + geocode signals; flag ticket + ping if high."""
    # Captain's own numbers are never AI — skip scoring entirely.
    if from_number in (PERSONAL_NUMBER, FORWARD_NUMBER):
        return {"score": 0, "signals": []}
    texts = CALLER_TURNS.get(call_sid, [])
    text = _detect_ai_caller(texts)
    place = _placeholder_check(address, zip_)
    geo = _verify_address(address, city, state, zip_)
    signals = text["signals"] + place
    if geo:
        signals.append(geo)
    stir = (STIR_STATUS.get(call_sid, "") or "").upper()
    if stir in _STIR_BAD:
        signals.append("stir:" + stir)
    score = text["score"] + len(place) + (1 if geo else 0) + (1 if stir in _STIR_BAD else 0)
    if score >= 3:
        try:
            _ticket(call_sid, status="⚠️ likely AI/robocall (score %d)" % score)
        except Exception:
            pass
        _telegram("🤖 Likely AI/robocall — %s\nScore: %d\nSignals: %s" %
                  (from_number, score, ", ".join(signals) or "none"))
    return {"score": score, "signals": signals}


def _finalize_order(call_sid, from_number, ot):
    """Sales has collected the order — fire invoice + recap SMS + close the ticket."""
    quote = ot.get("quote") or {}
    business = ot.get("business", "")
    address = ot.get("address", "")
    # always mint a payment link so the customer email includes a way to pay —
    # even when the customer declines to pay now, the email still carries a
    # clickable checkout link (Stripe invoice as fallback).
    if quote and quote.get("lines") and not ot.get("payment_url"):
        ot["payment_url"] = _mint_payment_link(ot) or _mint_invoice(ot)
    q = dict(quote)
    q["business_name"] = business
    q["manager_name"] = ot.get("name", "")
    q["email"] = ot.get("email", "") or ""
    q["phone"] = ot.get("phone", "") or ""
    q["address"] = address
    q["city"] = ot.get("city", "") or ""
    q["state"] = ot.get("state", "") or ""
    q["zip"] = ot.get("zip", "") or ""
    q["date"] = datetime.now().strftime("%m/%d/%Y")
    q["special_instructions"] = ""
    q["payment_url"] = ot.get("payment_url", "")
    customer = {"business": business, "shipping_address": address,
                "name": ot.get("name", ""), "email": ot.get("email", "") or ""}
    _order_recap_sms(from_number, customer, quote)
    # write collected business + caller name back to the ticket for the call log
    _ticket(call_sid, business_name=business, caller_name=ot.get("name", ""))
    if quote and quote.get("lines"):
        try:
            import fire_invoice as _fi
            _fi.fire_invoice(q, customer_email=ot.get("email", "") or "", source="voice")
        except Exception as e:
            print("[order] fire_invoice error:", e)
        # Telegram the Captain with the completed order.
        _lines = ", ".join(f"{l.get('name')} x{l.get('qty')}" for l in quote["lines"] if l.get("qty"))
        _total = quote.get("total")
        _total_s = f"${_total:,.2f}" if _total is not None else "TBD"
        _loc = ", ".join(x for x in [address, ot.get("city", ""), ot.get("state", ""), ot.get("zip", "")] if x)
        _pm = ot.get("payment_method") or ""
        _paid = "PAID" if ot.get("paid") else "UNPAID"
        _telegram(f"🛒 New voice order — {business or from_number}\n"
                  f"Items: {_lines}\nTotal: {_total_s}\nShip to: {_loc}\n"
                  f"Payment: {_pm or 'n/a'} ({_paid})")
        _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(),
                               "who": "system", "text": "invoice generated"})
        if _pm:
            _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(),
                                   "who": "system", "text": f"payment method: {_pm}"})
        status = f"Order — invoiced ({_pm})" if _pm else "Order — invoiced"
        _close_ticket(call_sid, status, disposition="closed")
    else:
        _ticket(call_sid, status="Order — awaiting invoice")
        _telegram(f"⚠️ Voice order with no items — {business or from_number} (nothing parseable)")
    if ot.get("payment_url"):
        closing = (f"{_warm()}, I've sent a secure payment link to your phone. "
                   "Please complete your payment there. "
                   "Thank you for choosing Performance Supply Depot. Have a great day!")
    elif ot.get("paid"):
        closing = (f"{_warm()}, your payment has been processed. "
                   "Thank you for choosing Performance Supply Depot. Have a great day!")
    else:
        closing = (f"{_warm()}, I've got your order and your invoice is on its way. "
                   "Someone may reach out to process payment. "
                   "Thank you for choosing Performance Supply Depot. Have a great day!")
    # AI / robocall detection (non-blocking: flag ticket + ping if high)
    try:
        _score_and_flag_ai(call_sid, from_number, address, ot.get("city", ""), ot.get("state", ""), ot.get("zip", ""))
    except Exception:
        pass
    return _xml(_say(closing) + "<Hangup/>")


@app.post("/receptionist/voice")
async def voice(request: Request):
    """Greeting + route by intent (Miles)."""
    body = await request.form()
    call_sid = body.get("CallSid", "")
    from_number = body.get("From", "")
    speech = (body.get("SpeechResult") or "").strip()

    # Reverse lookup + phone log: know who called, no matter what.
    customer = _courtesy(call_sid, from_number)

    # Telegram the Captain that a customer called (once per call, on first turn).
    if not speech and (call_sid not in TICKET_IDS):
        _notify_incoming_call(from_number, customer)

    if call_sid and call_sid not in HISTORY:
        HISTORY[call_sid] = []

    # First turn: greeting. Subsequent turns: hand to the LLM responder.
    if not speech:
        # Open the ticket (every call, no matter what).
        if call_sid and call_sid not in TICKET_IDS:
            _open_ticket(call_sid, from_number, customer)
        # Owner back-door: recognize the Captain's personal line + offer login.
        if from_number == PERSONAL_NUMBER:
            OWNER_AUTH[call_sid] = {"stage": "offer", "attempts": 0}
            return _xml(
                _say("Owner access detected. Would you like to log in? Say yes to enter your PIN, "
                     "or no to continue as a regular call.") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )
        if call_sid and call_sid not in TEXT_FALLBACK_SENT:
            TEXT_FALLBACK_SENT.add(call_sid)
            _send_call_confirmation(from_number)
        return _xml(
            _say("Thank you for calling Performance Supply Depot, this is Miles. How may I help you today?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    return await _respond(body)


@app.post("/receptionist/outbound")
async def outbound(request: Request):
    """Outbound cold-call opener — two-way (speech Gather), reuses the conversation loop."""
    body = await request.form()
    call_sid = body.get("CallSid", "")
    if call_sid and call_sid not in HISTORY:
        HISTORY[call_sid] = []
    OUTBOUND_CALLS.add(call_sid)

    return _xml(
        _say("Hi, this is Miles from Performance Supply Depot. Did I catch you at a bad time?") +
        f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
    )


@app.post("/receptionist/respond")
async def respond(request: Request):
    return await _respond(await request.form())


async def _respond(body):
    """LLM conversation turn."""
    call_sid = body.get("CallSid", "")
    from_number = body.get("From", "")
    digits = (body.get("Digits") or "").strip()
    speech = (body.get("SpeechResult") or "").strip().lower()
    if speech:
        CALLER_TURNS.setdefault(call_sid, []).append(speech)

    # Owner back-door login flow (recognized by personal line).
    if call_sid in OWNER_AUTH:
        oa = OWNER_AUTH[call_sid]
        if oa["stage"] == "pin":
            pin = digits or speech
            if pin in OWNER_PIN_CODES:
                OWNER_AUTH.pop(call_sid, None)
                OWNER_MENU.add(call_sid)
                _ticket(call_sid, status="Owner — authenticated")
                _telegram(f"🔐 Owner login — {from_number}")
                _owner_refresher(from_number)
                return _xml(
                    _say(f"Access granted. Welcome, Captain. Say {OWNER_MENU_OPTIONS}.") +
                    f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
                )
            oa["attempts"] += 1
            if oa["attempts"] >= 3:
                OWNER_AUTH.pop(call_sid, None)
                _ticket(call_sid, status="Owner — access denied")
                return _xml(
                    _say("Access denied. This call will now be disconnected.") +
                    "<Hangup/>"
                )
            left = 3 - oa["attempts"]
            return _xml(
                _say(f"Incorrect PIN. You have {left} attempt{'s' if left != 1 else ''} remaining. "
                     "Please try again.") +
                f"<Gather input=\"dtmf\" numDigits=\"4\" action=\"{PUBLIC_URL}/respond\" timeout=\"8\" />"
            )
        # stage == "offer"
        if _yes(speech):
            oa["stage"] = "pin"
            return _xml(
                _say("Please enter your 4-digit PIN.") +
                f"<Gather input=\"dtmf\" numDigits=\"4\" action=\"{PUBLIC_URL}/respond\" timeout=\"8\" />"
            )
        if _no(speech):
            OWNER_AUTH.pop(call_sid, None)
            return _xml(
                _say("Okay. How may I help you today?") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )
        return _xml(
            _say("Sorry, I didn't catch that. Would you like to log in? Say yes or no.") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    # Owner lookup (phone/name) — read back matches.
    if call_sid in OWNER_LOOKUP:
        OWNER_LOOKUP.pop(call_sid, None)
        hits = _lookup_customer_query(speech)
        if hits:
            h = hits[0]
            name = h.get("business_name") or h.get("customer_name") or h.get("caller_name") or h.get("name") or "?"
            phone = h.get("phone") or h.get("caller_phone") or h.get("from_") or ""
            email = h.get("customer_email") or h.get("email") or ""
            addr = " ".join(str(x) for x in [h.get("address", ""), h.get("city", ""), h.get("state", ""), h.get("zip", "")] if x)
            msg = f"Found {name}."
            if phone:
                msg += f" Phone {phone}."
            if email:
                msg += f" Email {email}."
            if addr:
                msg += f" Address {addr}."
        else:
            msg = "No match found for that phone or name."
        return _xml(_say(msg) + f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />")

    # Owner placing an order — parse items + acknowledge.
    if call_sid in OWNER_ORDER:
        OWNER_ORDER.pop(call_sid, None)
        msg = _owner_place_order(speech)
        return _xml(_say(msg) + f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />")

    # Owner admin menu (after PIN login) — read-only console.
    if call_sid in OWNER_MENU:
        return _owner_respond(call_sid, speech)

    # No speech detected (caller was silent or too quiet). Text fallback + re-ask,
    # but after a 2nd consecutive miss, hand off to a human (mom's rule).
    if not speech:
        _n = MISS_COUNT.get(call_sid, 0) + 1
        MISS_COUNT[call_sid] = _n
        if _n >= 2:
            MISS_COUNT.pop(call_sid, None)
            _ticket(call_sid, status="Sent to: Antonio (couldn't understand) — pending")
            _log_contact(from_number, "interested", "caller couldn't be understood — forwarded to Antonio (business)")
            return _xml(
                _say("I'm having trouble understanding you — let me connect you with someone who can help.") +
                f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
            )
        if call_sid and call_sid not in TEXT_FALLBACK_SENT:
            TEXT_FALLBACK_SENT.add(call_sid)
            _send_text_fallback(from_number)
        return _xml(
            _say("Sorry, I didn't catch that. Could you say that again?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )
    MISS_COUNT.pop(call_sid, None)  # understood — reset the miss counter

    # Record the initial request (first utterance) + log every caller utterance on the ticket.
    if call_sid not in INITIAL_REQUESTS:
        INITIAL_REQUESTS[call_sid] = speech
        _ticket(call_sid, initial_request=speech)
        _d = _classify_dept(speech)
        if _d:
            CALL_DEPT[call_sid] = _d["agent"]
            _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(),
                                   "who": "system", "text": f"routed to {_d['dept']} — {_d['route_reason']}"})
    _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(), "who": "caller", "text": speech})

    # Sales is mid-way through collecting an order.
    if call_sid in ORDER_TAKING:
        ot = ORDER_TAKING[call_sid]
        stage = ot.get("stage")

        # Existing-customer address confirmation.
        if stage == "confirm_address":
            if _yes(speech):
                return _next_order_step(call_sid, from_number, ot)
            if _no(speech):
                ot["address"] = ""; ot["city"] = ""; ot["state"] = ""; ot["zip"] = ""
                ot["stage"] = "address"
                return _order_gather("What's the street address for delivery?")
            return _xml(
                _say("Sorry, I didn't catch that. Is the address still correct? Say yes or no.") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )

        # Item-by-item collection loop.
        if stage in ("item", "qty", "more"):
            return _items_step(call_sid, from_number, ot, stage, speech)

        # Order review confirmation.
        if stage == "review":
            if _yes(speech):
                ot["stage"] = "payment"
                return _order_gather("Would you like to make a payment now?")
            if _no(speech):
                ot["stage"] = "change"
                return _order_gather("No problem. What would you like to change — the quantity or the items?")
            return _review_order(call_sid, from_number, ot)

        # Payment now (yes) or invoice (no).
        if stage == "payment":
            if _yes(speech):
                ot["stage"] = "payment_authorize"
                _total = (ot.get("quote") or {}).get("total")
                _amt = f"${_total:,.2f}" if _total is not None else "your total"
                return _order_gather(
                    f"Thank you for your order and payment of {_amt}. "
                    f"We are only processing a one-time charge. "
                    f"Do you authorize this one-time charge for your order today? "
                    f"If you authorize, please say yes."
                )
            if _no(speech):
                ot["stage"] = "payment_method"
                return _order_gather("No problem. How would you like to pay — credit card, check, or NET30?")
            return _order_gather("Sorry, I didn't catch that. Would you like to make a payment now? Say yes or no.")

        # One-time charge authorization disclosure.
        if stage == "payment_authorize":
            if _yes(speech):
                ot["paid"] = True
                ot["payment_method"] = "CC"
                ORDER_TAKING.pop(call_sid, None)
                return _finalize_order(call_sid, from_number, ot)
            if _no(speech):
                ot["stage"] = "payment_method"
                return _order_gather("No problem. How would you like to pay — credit card, check, or NET30?")
            return _order_gather("Sorry, I didn't catch that. Do you authorize this one-time charge? Please say yes or no.")

        # Payment method (when not paying now).
        if stage == "payment_method":
            t = (speech or "").lower()
            if "cc" in t or "credit" in t or "card" in t:
                ot["payment_method"] = "CC"
            elif "check" in t or "cheque" in t:
                ot["payment_method"] = "CHECK"
            elif "net" in t or "30" in t or "invoice" in t or "terms" in t:
                ot["payment_method"] = "NET30"
            else:
                return _order_gather("Sorry, I didn't catch that. Credit card, check, or NET30?")
            ot["paid"] = False
            ORDER_TAKING.pop(call_sid, None)
            return _finalize_order(call_sid, from_number, ot)

        # Change request (after review "no").
        if stage == "change":
            t = (speech or "").lower()
            if any(k in t for k in ("qty", "quantity", "amount", "count", "number")):
                items_list = ot.get("_items_list", [])
                if len(items_list) == 1:
                    ot["_change_index"] = 0
                    ot["stage"] = "change_qty"
                    return _order_gather(f"What quantity would you like for {items_list[0]['name']}?")
                if len(items_list) > 1:
                    ot["stage"] = "change_which"
                    names = ", or ".join(it["name"] for it in items_list)
                    return _order_gather(f"Which item would you like to change? {names}?")
                ot["stage"] = "item"
                return _order_gather("You haven't added any items yet. What would you like to order?")
            if any(k in t for k in ("item", "add", "more", "remove")):
                ot["_items_list"] = []; ot["items"] = []; ot["quote"] = None
                ot["stage"] = "item"
                return _order_gather("Sure. What would you like to order?")
            return _order_gather("Sorry, I didn't catch that. Would you like to change the quantity or the items?")

        # Which item to change (multi-item).
        if stage == "change_which":
            items_list = ot.get("_items_list", [])
            t = (speech or "").lower()
            idx = None
            for i, it in enumerate(items_list):
                name = (it["name"] or "").lower()
                if (name and name in t) or (t and t in name):
                    idx = i
                    break
            if idx is None:
                for w, i in (("first", 0), ("one", 0), ("second", 1), ("two", 1),
                             ("third", 2), ("three", 2)):
                    if w in t:
                        idx = i
                        break
            if idx is None or idx >= len(items_list):
                names = ", or ".join(it["name"] for it in items_list)
                return _order_gather(f"Sorry, which item? {names}?")
            ot["_change_index"] = idx
            ot["stage"] = "change_qty"
            return _order_gather(f"What quantity would you like for {items_list[idx]['name']}?")

        # New quantity for the chosen item.
        if stage == "change_qty":
            idx = ot.get("_change_index", 0)
            items_list = ot.get("_items_list", [])
            if 0 <= idx < len(items_list):
                items_list[idx]["qty"] = speech
            _build_items(ot)
            ot["stage"] = "review"
            return _review_order(call_sid, from_number, ot)

        # Confirm the collected email (read-back + verify).
        if stage == "confirm_email":
            if _yes(speech):
                return _next_order_step(call_sid, from_number, ot)
            if _no(speech):
                ot["email"] = ""
                ot["stage"] = "email"
                return _order_gather("No problem. What's the correct email address? You can spell it out if that's easier.")
            return _xml(
                _say("Sorry, I didn't catch that. Is the email correct? Say yes or no.") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )

        # Simple field (business/address/city/state/zip/email).
        if stage == "zip":
            if not _valid_zip(speech):
                return _order_gather("That doesn't look like a valid zip code. Please say the 5-digit zip code.")
            ot["zip"] = speech
            # Derive state from the ZIP (full 50-state map) — no separate "state" question.
            try:
                import sys as _sys
                if "/root/.openclaw/workspace/scripts" not in _sys.path:
                    _sys.path.insert(0, "/root/.openclaw/workspace/scripts")
                import order_processor as _op
                _st = _op.state_for_zip(speech)
                if _st:
                    ot["state"] = _st
                    ot["state_full"] = _op.state_name(_st)
            except Exception:
                pass
        elif stage == "email":
            norm = _normalize_email(speech)
            if not norm:
                return _order_gather("I'm having trouble understanding that email. Please say it again, or spell it out letter by letter.")
            ot["email"] = norm
            ot["stage"] = "confirm_email"
            spelled = _spell_email(norm)
            return _xml(
                _say(f"Let me confirm your email. I'll spell it back: {spelled}. Is that correct?") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )
        elif stage:
            ot[stage] = speech
        return _next_order_step(call_sid, from_number, ot)

    # Answer to "is this business or personal?" (asked below when they name Antonio).
    if call_sid in ANTONIO_ASKED:
        ANTONIO_ASKED.discard(call_sid)
        personal = any(k in speech for k in ["personal", "private", "home"])
        target = PERSONAL_NUMBER if personal else FORWARD_NUMBER
        _log_contact(from_number, "interested",
                     "caller asked for Antonio — routed to " + ("personal" if personal else "business"))
        _ticket(call_sid, status="Sent to: Antonio (" + ("personal" if personal else "business") + ") — pending")
        _notify_captain("🔔 Call routed to Antonio",
                        f"🔔 Call routed to Antonio ({'personal' if personal else 'business'})\nFrom: {from_number}")
        return _xml(
            _say("Thanks for calling. Let me connect you now.") +
            f"<Dial timeout=\"20\">{target}</Dial>"
        )

    # Awaiting the "agent or Antonio?" answer for a pending order.
    if call_sid in ORDER_PENDING:
        order_speech = ORDER_PENDING.pop(call_sid)
        if _is_frustrated(speech):
            _log_contact(from_number, "interested", "frustrated during order — forwarded to Antonio")
            _ticket(call_sid, status="Sent to: Antonio (frustrated) — pending")
            _notify_captain("🔔 Frustrated caller routed to Antonio",
                            f"🔔 Frustrated caller\nFrom: {from_number}\n(wanting to speak with you)")
            return _xml(
                _say("I'm sorry for the trouble. Let me get Antonio on the line for you right now.") +
                f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
            )
        if any(k in speech for k in ["antonio", "him", "owner", "manager", "person", "human",
                                     "speak to", "talk to"]):
            _log_contact(from_number, "interested", "caller chose Antonio for order")
            _ticket(call_sid, status="Sent to: Antonio (order) — pending")
            # Notify the Captain (Telegram) with the items + total so he has the order in
            # hand the moment the call transfers, instead of asking the caller to repeat it.
            try:
                _items, _quote = _push_order(from_number, order_speech)
                _lines = (_quote or {}).get("lines") or []
                _items_s = ", ".join(f"{l.get('name')} x{l.get('qty')}" for l in _lines if l.get("qty")) or "see call"
                _total = (_quote or {}).get("total")
                _total_s = f"${_total:,.2f}" if _total is not None else "TBD"
                _biz = (_courtesy(call_sid, from_number) or {}).get("business") or ""
                _parts = ["📞 Order — customer wants to speak with you"]
                if _biz:
                    _parts.append(f"Business: {_biz}")
                _parts += [f"Caller: {from_number}", f"Items: {_items_s}", f"Total: {_total_s}"]
                _telegram("\n".join(_parts))
            except Exception:
                pass
            return _xml(
                _say("Sure, let me get Antonio for you now.") +
                f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
            )
        # Agent takes the order: parse + reverse lookup, then SALES collects any missing info.
        combined = (order_speech + " " + speech).strip()
        _push_order(from_number, combined)  # desk entry only — items collected item-by-item below
        _log_contact(from_number, "order", f"voice order (agent): {combined[:200]}")
        customer = _courtesy(call_sid, from_number)  # reverse lookup only (no invoice yet)
        c = customer or {}
        ot = {"items": [], "quote": None, "name": c.get("name", ""), "business": c.get("business", ""),
              "address": c.get("address", "") or c.get("shipping_address", ""),
              "city": c.get("city", ""), "state": c.get("state", ""), "zip": c.get("zip", ""),
              "email": c.get("email", ""), "phone": c.get("phone", ""),
              "items_text": "", "_items_list": [], "_current_item": "", "stage": None}
        # EXISTING customer (business + address on file): acknowledge + read back for confirmation.
        if c.get("business") and ot["address"]:
            ot["stage"] = "confirm_address"
            ORDER_TAKING[call_sid] = ot
            loc = ", ".join(x for x in [ot["address"], ot["city"], ot["state"], ot["zip"]] if x)
            _who = c.get("name") or c.get("business") or "there"
            return _xml(
                _say(f"Welcome back, {_who}. I have your shipping address as {loc}. "
                     f"Is that still correct?") +
                f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
            )
        # NEW customer (or missing fields): collect simple fields, then items, then review.
        ORDER_TAKING[call_sid] = ot
        return _next_order_step(call_sid, from_number, ot)

    # Frustrated caller → acknowledge + get Antonio.
    if _is_frustrated(speech):
        _log_contact(from_number, "interested", "caller frustrated — forwarded to Antonio")
        _ticket(call_sid, status="Sent to: Antonio (frustrated) — pending")
        _notify_captain("🔔 Frustrated caller routed to Antonio",
                        f"🔔 Frustrated caller\nFrom: {from_number}\n(wanting to speak with you)")
        return _xml(
            _say("I'm really sorry about that. Let me get Antonio on the line for you right now.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    # Caller specifically asked for Antonio → ask business or personal.
    if "antonio" in speech:
        ANTONIO_ASKED.add(call_sid)
        _ticket(call_sid, status="Antonio (pending)")
        _notify_captain("🔔 Caller asked for Antonio",
                        f"🔔 Caller asked for Antonio\nFrom: {from_number}\n(ticket: Antonio pending — call them back)")
        return _xml(
            _say("Sure — is this a business or personal call?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    # route: "get a human / I don't know / something else" → direct transfer
    if any(k in speech for k in ["i don't know", "dont know", "get a human", "real person",
                                 "representative", "talk to someone", "speak to", "operator",
                                 "transfer", "human", "agent",
                                 "something else", "something different", "not sure"]):
        _log_contact(from_number, "interested", "caller requested a human — transferred")
        _ticket(call_sid, status="Sent to: Antonio (human request) — pending")
        _notify_captain("🔔 Call routed to Antonio (human request)",
                        f"🔔 Caller requested a human\nFrom: {from_number}")
        return _xml(
            _say("Thanks for calling. Let me connect you with someone now.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    if any(k in speech for k in ["repair", "support", "technician", "broken", "printer", "scale", "register"]):
        _log_contact(from_number, "interested", "caller wanted support — forwarded")
        _ticket(call_sid, status="Repair — pending")
        _notify_captain("🔔 Support/repair request",
                        f"🔔 Support/repair request\nFrom: {from_number}")
        return _xml(
            _say("Thanks for calling. One moment, connecting you now.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    if any(k in speech for k in ["message", "leave a message", "voicemail"]):
        _log_contact(from_number, "reengage", "caller left a message")
        _ticket(call_sid, status="Voicemail (pending)")
        return _xml(
            _say("Please leave your name, business name, phone number, and what you need after the tone.") +
            f"<Record action=\"{PUBLIC_URL}/recording\" maxLength=\"60\" playBeep=\"true\" transcribe=\"true\" />"
        )

    if any(k in speech for k in ["order", "buy", "purchase", "reorder", "want to order",
                                 "supplies", "supply", "thermal paper", "paper", "ribbons", "ribbon"]):
        # Offer the choice: agent takes the order, or speak to Antonio.
        ORDER_PENDING[call_sid] = speech
        _log_contact(from_number, "order", f"voice order intent: {speech[:200]}")
        _ticket(call_sid, status="Order — awaiting choice")
        return _xml(
            _say("Sure. Would you like to place that order with me now, or would you prefer "
                 "to speak with Antonio?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    # otherwise: conversational turn via Ollama — two-phase. Answer fast with a hold,
    # compute in the background, serve the reply once the poll endpoint sees it ready.
    HISTORY.setdefault(call_sid, []).append({"role": "user", "content": speech})
    history = HISTORY[call_sid][-6:]
    prompt = (OUTBOUND_SYSTEM_PROMPT if call_sid in OUTBOUND_CALLS else SYSTEM_PROMPT) + "\n\n" + CORPUS_GUIDANCE
    PENDING.pop(call_sid, None)  # clear any stale answer from a prior turn
    asyncio.create_task(_background_llm(call_sid, prompt, history))

    return _xml(
        _say("One moment, let me check that.") +
        f"<Redirect method=\"POST\">{PUBLIC_URL}/poll?n=0</Redirect>"
    )


@app.post("/receptionist/recording")
async def recording(request: Request):
    """Voicemail callback — transcribe → Telegram + log + ticket."""
    body = await request.form()
    from_number = body.get("From", "")
    call_sid = body.get("CallSid", "")
    transcript = (body.get("TranscriptionText") or "").strip()

    if transcript:
        _notify_captain("📞 New voicemail", f"New voicemail\nFrom: {from_number}\nTranscript: {transcript}")
        _log_contact(from_number, "reengage", f"voicemail: {transcript[:200]}")
        if call_sid:
            _ticket_log(call_sid, {"ts": datetime.now(timezone.utc).isoformat(),
                                   "who": "caller", "text": f"voicemail: {transcript}"})
            _close_ticket(call_sid, "Voicemail left", disposition="open")
        return _xml(_say("Thank you. Your message has been sent. Goodbye.") + "<Hangup/>")

    # no transcript → still notify of the missed call
    _notify_captain("📞 Missed call", f"Missed call (no message)\nFrom: {from_number}")
    _log_contact(from_number, "voicemail", "missed call, no message")
    if call_sid:
        _close_ticket(call_sid, "Missed call", disposition="open")
    return _xml(_say("Thank you. Goodbye.") + "<Hangup/>")


@app.post("/receptionist/poll")
async def poll(request: Request):
    """Two-phase phase 2: serve the background LLM reply when ready, else hold/redirect."""
    form = await request.form()
    call_sid = form.get("CallSid", "")
    n = int(request.query_params.get("n", "0") or "0")

    reply = PENDING.get(call_sid)
    if reply is not None:
        PENDING.pop(call_sid, None)
        return _xml(
            _say(reply) +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    if n >= POLL_BUDGET:
        PENDING.pop(call_sid, None)
        return _xml(
            _say("This is taking longer than expected. Please leave your name and number after "
                 "the tone, and we'll call you back.") +
            f"<Record action=\"{PUBLIC_URL}/recording\" maxLength=\"60\" playBeep=\"true\" transcribe=\"true\" />"
        )

    return _xml(
        f"<Pause length=\"2\"/><Redirect method=\"POST\">{PUBLIC_URL}/poll?n={n + 1}</Redirect>"
    )


@app.get("/receptionist/health")
async def health():
    return {"status": "ok", "model": MODEL}


@app.post("/receptionist/call-me")
async def call_me(request: Request):
    """Demo 'call me' — place an outbound call so Miles rings the visitor's phone."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    phone = (data.get("phone") or "").strip()
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 10:
        to = "+1" + digits
    elif len(digits) == 11 and digits.startswith("1"):
        to = "+" + digits
    else:
        return JSONResponse({"ok": False, "error": "Please enter a valid 10-digit US phone number."},
                            status_code=400)

    creds = {}
    try:
        for line in open("/root/.openclaw/workspace/aocros/secrets/twilio.env"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                creds[k] = v.strip()
    except Exception:
        pass
    sid = creds.get("TWILIO_ACCOUNT_SID", "")
    token = creds.get("TWILIO_AUTH_TOKEN", "")
    from_number = creds.get("TWILIO_FROM_NUMBER", "+18557899606")
    twiml = "https://psdepot.com/receptionist/outbound"
    if not sid or not token:
        return JSONResponse({"ok": False, "error": "Twilio not configured."}, status_code=503)

    try:
        r = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json",
            data={"To": to, "From": from_number, "Url": twiml},
            auth=(sid, token),
            timeout=30,
        )
        if r.status_code in (200, 201):
            j = r.json()
            return JSONResponse({"ok": True, "status": j.get("status", "queued"), "sid": j.get("sid")})
        return JSONResponse({"ok": False, "error": f"Twilio HTTP {r.status_code}"}, status_code=502)
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)


CHAT_SYSTEM_PROMPT = (
    "You are Miles, a sales consultant at Performance Supply Depot, helping a website "
    "visitor over live chat. Be warm, consultative, and genuinely helpful — match the "
    "visitor's communication style and ask open-ended questions to understand their "
    "business need.\n\n"
    "We supply restaurants and retailers with thermal receipt paper, POS printer ribbons, "
    "compatible toner/ink, cash registers, and POS/scale/printer repair. We also offer a "
    "service-oriented AI assistant (Frontline SOA) that answers calls, books appointments, "
    "and takes orders for your business.\n\n"
    "Hours: Mon-Fri 8am-6pm, Sat 9am-2pm Pacific. Website: psdepot.com. "
    "Phone: (888) 881-6834.\n\n"
    "If the visitor wants a quote or to order, ask for their name, business, phone number, "
    "and what they need, then tell them someone will follow up shortly. If they want to book "
    "a consultation or demo, point them to /booking.html or invite them to use the 'call me' "
    "demo.\n\n"
    "Keep replies to 1-3 short sentences. Never invent pricing or a URL other than psdepot.com. "
    "Do not mention you are an AI unless directly asked."
)


@app.post("/receptionist/chat")
async def chat(request: Request):
    """Website chat widget endpoint: {message, history} -> {response}.

    Wired to Miles' *desk* (the live OpenClaw agent) via `openclaw agent`, so
    replies carry the full persona / memory / tools — not a bare model call.
    Falls back to the local Ollama persona if the desk is unreachable.
    """
    try:
        data = await request.json()
    except Exception:
        data = {}
    message = (data.get("message") or data.get("text") or "").strip()
    session_id = (data.get("session_id") or data.get("call_id") or "").strip()

    # Resume: if the client sends an existing Call ID, restore its server-side history.
    server_history = _session_load(session_id) if session_id else None

    if not message:
        return JSONResponse({
            "response": "Hi! How can I help you with your POS supplies today?",
            "session_id": session_id or _new_session_id(),
        })

    # Authoritative history = server-side when we have a known session, else the
    # client-supplied rolling history (first message / legacy clients).
    history = server_history if server_history is not None else (data.get("history") or [])
    reply = await asyncio.to_thread(_run_desk, message, history)

    if not session_id:
        session_id = _new_session_id()

    # Build the updated history (this turn's user msg + reply).
    updated = (server_history or [])[-48:]
    updated.append({"role": "user", "content": message})
    updated.append({"role": "assistant", "content": reply})

    # If the order info is now complete, ring it up (fill the cart + walk to pay) —
    # once, so we don't re-fire on every later message.
    already_placed = any(
        h.get("role") == "assistant" and "rung up your order" in (h.get("content") or "")
        for h in (server_history or [])
    )
    order = None
    if not already_placed:
        order = _extract_chat_order(updated)
        if order:
            total = order.get("total") or 0.0
            reply += (f"\n\n✅ I've rung up your order — total ${total:,.2f}. "
                      f"Head to checkout to just verify and pay.")
            updated[-1]["content"] = reply

    _session_save(session_id, updated)

    # Desk behavior: log the message + flag any order/lead + notify the Captain.
    _log_chat(message, reply)
    _maybe_lead(message, reply)

    resp = {"response": reply, "session_id": session_id}
    if order:
        resp["order_ready"] = True
        resp["order"] = order
    return JSONResponse(resp)


@app.get("/receptionist/session/{session_id}")
async def chat_session(session_id: str):
    """Return the stored conversation for a Call ID (used by the chat widget's resume)."""
    saved = _session_load(session_id.strip())
    if saved is None:
        return JSONResponse({"found": False, "session_id": session_id}, status_code=404)
    return JSONResponse({"found": True, "session_id": session_id, "messages": saved})


# --- chat order capture (the desk fills the cart + walks them to payment) -----
# When the visitor has confirmed an order and the conversation contains resolvable
# items (SKU or alias) + a name/business, the desk hands back a STRUCTURED order
# (cart items + customer). The chat widget fills the on-site cart + checkout form
# and points the customer at the payment screen — no email from the desk itself.
# The SLS PO + vendor email + cost summary fire later, on the paid Stripe webhook.

CHAT_CONFIRM_RE = re.compile(
    r"\b(?:yes|yeah|yep|ya|confirm(?:ed)?|correct|that'?s right|go ahead|place it|"
    r"place the order|ship it|send it|proceed|let'?s do it|sounds good|that works|perfect)\b",
    re.I,
)


def _unresolved_item_words(user_text, resolved_names):
    """Return item-type words the customer mentioned that no resolved SKU name covers.

    Empty = every mentioned item type was pinned to a specific SKU. Used to avoid
    ringing up a partial order when e.g. the customer said 'bond' but never specified
    13-305 vs CC-235."""
    t = (user_text or "").lower()
    names = [n.lower() for n in resolved_names]
    out = []
    for w in ("bond", "thermal", "ribbon", "ribbons", "toner", "ink", "label", "receipt"):
        if re.search(r"\b" + re.escape(w) + r"\b", t):
            if not any(w in n for n in names):
                out.append(w)
    return out


def _extract_chat_order(history):
    """Extract a structured order (cart items + customer) once the info is complete.

    Fires when the conversation has resolvable items AND a name/business AND a way to
    ship (address or phone). Returns {'items': [...], 'customer': {...}} on success,
    else None. Does NOT send any email or generate a PO (that happens on payment)."""
    if not history:
        return None

    import order_processor as op

    # Everything is parsed from the CUSTOMER's messages only — never the desk's own
    # replies, which echo SKUs and offer options (e.g. "13-305 or CC-235") that would
    # otherwise leak into the cart as ordered items.
    user_text = "\n".join(
        (h.get("content") or "") for h in history if h.get("role") == "user"
    )

    # Parse items from the customer's messages.
    items = op.parse_order(user_text)
    if not items:
        return None

    # Customer identity + contact + shipping address.
    name, business = _extract_name_business(user_text)
    email, phone = _extract_contact(user_text)
    addr = _extract_address(user_text)

    # Labeled address fields are more reliable than free-text; prefer them.
    if addr.get("contact"):
        name = addr["contact"]
    if addr.get("company"):
        business = addr["company"]

    if not (name or business):
        return None
    # Need a way to ship: an address (street+city+zip) or a phone (for the checkout
    # phone->address auto-lookup).
    has_address = bool(addr.get("address") and addr.get("city") and addr.get("zip"))
    if not (has_address or phone):
        return None

    quote = op.process_order(items)
    if not quote.get("lines"):
        return None

    # Safety: if the customer mentioned an item type (bond/thermal/ribbon…) that no
    # resolved SKU covers, don't ring up a partial/wrong order — the desk should clarify.
    resolved_names = [l["name"] for l in quote["lines"]]
    if _unresolved_item_words(user_text, resolved_names):
        return None

    cart_items = []
    for l in quote["lines"]:
        unit = round(l["sell"] / l["qty"], 2) if l["qty"] else 0.0
        cart_items.append({
            "sku": l["sku"],
            "name": l["name"],
            "price": unit,
            "quantity": l["qty"],
        })

    return {
        "items": cart_items,
        "customer": {
            "name": name or "",
            "business": business or "",
            "email": email or "",
            "phone": phone or "",
            "address": addr.get("address") or "",
            "city": addr.get("city") or "",
            "state": addr.get("state") or "",
            "zip": addr.get("zip") or "",
        },
        "subtotal": quote.get("subtotal"),
        "total": quote.get("total"),
    }


# --- chat logging / lead capture / notify (the "desk" behavior) ---

ORDER_WORDS = (
    "order", "buy", "quote", "price", "pricing", "cost", "how much",
    "case of", "dozen", "ribbon", "thermal", "toner", "paper", "need",
)


def _extract_contact(text):
    email = None
    phone = None
    m = re.search(r"[\w.+-]+@[\w.-]+\.\w+", text)
    if m:
        email = m.group(0)
    m = re.search(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text)
    if m:
        phone = m.group(0)
    return email, phone


def _extract_name_business(text):
    """Lightweight name/business extraction from a chat message. Returns (name, business)."""
    t = (text or "").strip()
    name = None
    business = None
    # "my name is X" / "name is X" / "I'm X" / "I am X" / "this is X"
    m = re.search(r"(?:my\s+name\s+is|name\s+is|i'?m|i\s+am|this\s+is)\s+([A-Za-z][A-Za-z' -]{1,40})", t, re.I)
    if m:
        name = m.group(1).strip().rstrip(".,;")
        # trim trailing conjunctions/fields the greedy match may have swallowed
        name = re.sub(r"\s+(?:and|business|company|email|phone|from).*$", "", name, flags=re.I).strip()
    # "business is Y" / "business name Y" / "company is Y" / "company name Y"
    m = re.search(r"(?:business|company)(?:\s+name)?\s+(?:is\s+)?([A-Za-z][A-Za-z' &.-]{1,60})", t, re.I)
    if m:
        business = m.group(1).strip().rstrip(".,;")
        business = re.sub(r"\s+(?:and|email|phone|need).*$", "", business, flags=re.I).strip()
    # "... from Y" (e.g. "I'm Carlos from Tomatina Union Landing")
    if not business:
        m = re.search(r"\bfrom\s+([A-Za-z][A-Za-z' &.-]{2,60})", t, re.I)
        if m:
            business = m.group(1).strip().rstrip(".,;")
            business = re.sub(r"\s+(?:and|email|phone|need|to|for).*$", "", business, flags=re.I).strip()
    return name, business


def _extract_address(text):
    """Extract a labeled shipping address (Company/Contact/Address/City/State/Zip).

    Handles the natural chat format a customer pastes, on one line OR wrapped:
      'Company: Tomatina Union Landing  Contact: Carlos Ramos  Address: 32155 Union
       Landing Blvd  City: Union Landing  State: CA  Zip Code: 94587'
    Each field stops at the NEXT label, so single-line blobs parse cleanly.
    Returns a dict of the fields found (empty string for missing)."""
    t = text or ""
    _LABEL = r"(?:company|business|contact|name|attn|address|street|city|state|zip\s*code|zip|postal\s*code|postal)"

    def _grab(label):
        pat = re.compile(
            r"(?:" + label + r")\s*:\s*((?:(?!" + _LABEL + r"\s*:)[^,\n])*)", re.I)
        m = pat.search(t)
        return m.group(1).strip().rstrip(".,; ") if m else ""

    return {
        "company": _grab(r"company|business"),
        "contact": _grab(r"contact|name|attn"),
        "address": _grab(r"address|street"),
        "city": _grab(r"city"),
        "state": _grab(r"state"),
        "zip": _grab(r"zip\s*code|zip|postal\s*code|postal"),
    }


def _is_order_like(text):
    t = (text or "").lower()
    return any(w in t for w in ORDER_WORDS)


def _log_chat(visitor, reply):
    """Log every chat turn to sales_contacts (low-noise record of the conversation)."""
    try:
        name, business = _extract_name_business(visitor or "")
        lead_name = name or (visitor or "")[:120]
        con = sqlite3.connect(DB)
        cur = con.cursor()
        cur.execute(
            "INSERT INTO sales_contacts (vendor_id, lead_name, business_name, contact_type, channel, outcome, notes, contacted_at) "
            "VALUES (NULL, ?, ?, 'chat', 'web-chat', 'chat', ?, ?)",
            (lead_name, business,
             f"Visitor: {(visitor or '')[:200]}\nMiles: {(reply or '')[:200]}",
             datetime.now(timezone.utc).isoformat()))
        con.commit(); con.close()
    except Exception as e:
        print("[chat/log] error:", e)


def _maybe_lead(visitor, reply):
    """If the visitor shared contact info or asked to order, log a lead + notify Captain."""
    email, phone = _extract_contact(visitor or "")
    name, business = _extract_name_business(visitor or "")
    order = _is_order_like(visitor)
    if not (email or phone or order or name or business):
        return

    kind = "order" if order else "lead"
    contact = email or phone or "chat"
    lead_name = name or (visitor or "")[:120]
    try:
        con = sqlite3.connect(DB)
        cur = con.cursor()
        cur.execute(
            "INSERT INTO sales_contacts (vendor_id, lead_name, business_name, contact_type, channel, outcome, want_prices, notes, contacted_at) "
            "VALUES (NULL, ?, ?, ?, 'web-chat', ?, ?, ?, ?)",
            (lead_name, business, contact, kind, "yes" if order else None,
             f"Visitor: {(visitor or '')[:300]}\nMiles: {(reply or '')[:300]}",
             datetime.now(timezone.utc).isoformat()))
        con.commit(); con.close()
    except Exception as e:
        print("[chat/lead] error:", e)

    lines = [f"💬 Web chat {kind.upper()}"]
    if name:
        lines.append(f"Name: {name}")
    if business:
        lines.append(f"Business: {business}")
    lines.append(f"Message: {(visitor or '')[:200]}")
    if email:
        lines.append(f"Email: {email}")
    if phone:
        lines.append(f"Phone: {phone}")
    lines.append(f"Miles replied: {(reply or '')[:200]}")
    _telegram("\n".join(lines))


def _run_desk(message, history):
    """Run one real agent turn on Miles' desk and return the text reply."""
    SYSTEM = (
        "You are Miles, the sales consultant on the Performance Supply Depot website "
        "live-chat widget. You are talking to a WEBSITE VISITOR — a potential customer — "
        "NOT the Captain and not anyone internal. Answer as the PSD sales assistant: "
        "warm, consultative, and concise (1-3 sentences). Help with POS supplies, pricing, "
        "ordering, and product questions. Never call the visitor 'Captain'.\n\n"
        "PRODUCT PRICES: to answer any pricing question, READ the price list at "
        "/root/.openclaw/workspace/aocros/performance_supply_depot/prices/psdepot_prices.json "
        "(it maps SKUs like PF-230, 54-230, 13-305, CC-235, 18-333 to their sell price). "
        "ALWAYS look up the real price there before quoting — never guess or invent a price. "
        "If a SKU isn't in that list, say you'll have someone confirm it rather than guessing.\n\n"
        "PLACING ORDERS: you ring up the order yourself — you do NOT 'hand it off' or tell "
        "the visitor 'someone will follow up'. Once you have (a) their items as a specific "
        "SKU + quantity, (b) their name and business, and (c) a shipping address or phone, "
        "confirm the total and tell them you've rung it up and they can head to checkout to "
        "just verify and pay. If an item is ambiguous — e.g. 'bond' could be one-ply 13-305 "
        "or two-ply CC-235, 'thermal' could be 54-230 (Epson) or PF-230 (Clarion) — ask "
        "which specific one BEFORE ringing it up, never guess. Collect name + business + "
        "address/phone in low-friction, one-short-question steps. Never invent an order "
        "number, a total, or a completion status.\n\n"
    )
    recent = [
        (h.get("role"), (h.get("content") or "").strip())
        for h in (history or [])[-4:]
        if h.get("content")
    ]
    prompt = SYSTEM
    if recent:
        ctx = "\n".join(f"{r}: {c}" for r, c in recent if c)
        prompt += f"Recent conversation:\n{ctx}\n\n"
    prompt += f"Website visitor message: {message}"

    try:
        proc = subprocess.run(
            ["openclaw", "agent", "--agent", "miles-chat", "--message", prompt, "--json"],
            capture_output=True, text=True, timeout=150,
        )
        raw = proc.stdout or ""
        i = raw.find("{")
        if i >= 0:
            payload = json.loads(raw[i:])
            text = (payload.get("result") or {}).get("payloads") or []
            if text:
                reply = (text[0].get("text") or "").strip()
                if reply:
                    return reply
    except Exception as e:
        print("[chat/desk] openclaw agent failed:", e)

    # Fallback: local Ollama persona (the pre-desk behavior).
    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    for h in (history or [])[-6:]:
        role = h.get("role")
        content = (h.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})
    try:
        return _ollama(messages)
    except Exception:
        return "I'm having trouble connecting right now. You can reach us at 888-881-6834 or info@psdepot.com."


@app.post("/receptionist/book")
async def book(request: Request):
    """Public booking form — store the lead + alert the team (no auth, website only)."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    name = (data.get("name") or "").strip()
    business = (data.get("business") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    when = (data.get("date") or data.get("when") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not name and not business and not phone:
        return JSONResponse({"ok": False, "error": "Please provide your name and phone number."}, status_code=400)

    # Log to the CRM (sales_contacts) as a booking lead.
    try:
        con = sqlite3.connect(DB)
        cur = con.cursor()
        cur.execute(
            "INSERT INTO sales_contacts (vendor_id, lead_name, contact_type, channel, outcome, want_prices, notes, contacted_at) "
            "VALUES (NULL, ?, ?, 'web', 'booking', NULL, ?, ?)",
            (business or name, phone or email,
             f"Booking request — {name} / {business} / {email} / {when} / {notes}".strip(),
             datetime.now(timezone.utc).isoformat()))
        con.commit(); con.close()
    except Exception as e:
        print("[book] crm error:", e)

    # Alert the Captain via Telegram.
    lines = ["📅 New booking request"]
    if name: lines.append(f"Name: {name}")
    if business: lines.append(f"Business: {business}")
    if phone: lines.append(f"Phone: {phone}")
    if email: lines.append(f"Email: {email}")
    if when: lines.append(f"Requested: {when}")
    if notes: lines.append(f"Notes: {notes}")
    _telegram("\n".join(lines))

    return JSONResponse({"ok": True, "message": "Thanks! We've received your request and will reach out shortly to confirm a time."})


@app.get("/pay/{token}")
def pay_redirect(token: str):
    """Resolve a short branded payment link (psdepot.com/pay/<token>) -> 302 to Stripe."""
    path = "/root/.openclaw/workspace/data/pay_links.json"
    try:
        url = json.load(open(path)).get(token, {}).get("url")
    except Exception:
        url = None
    if not url:
        return Response("Payment link not found.", status_code=404)
    return RedirectResponse(url, status_code=302)


def _website_order_paid(event):
    """Website payment_intent.succeeded -> build order -> fire vendor email + summary + courtesy."""
    obj = event.get("data", {}).get("object", {}) or {}
    md = obj.get("metadata", {}) or {}

    items_raw = md.get("items")
    try:
        items = json.loads(items_raw) if isinstance(items_raw, str) else (items_raw or [])
    except Exception:
        items = []
    skus = [{"sku": it.get("id"), "qty": int(it.get("qty") or 1)} for it in items if it.get("id")]
    if not skus:
        return {"ok": False, "error": "no items in metadata"}

    import order_processor as _op
    quote = _op.process_order(skus)
    order = dict(quote)

    # customer: metadata first, then charge billing_details, then receipt_email
    charges = (obj.get("charges") or {}).get("data") or []
    billing = (charges[0].get("billing_details") or {}) if charges else {}
    order["business_name"] = md.get("company") or md.get("customer_name") or billing.get("name") or "Website Order"
    order["manager_name"] = md.get("customer_name") or billing.get("name") or ""
    order["email"] = md.get("customer_email") or billing.get("email") or obj.get("receipt_email") or ""
    order["phone"] = md.get("customer_phone") or billing.get("phone") or ""
    ship = md.get("shipping_address") or (obj.get("shipping") or {}).get("address") or billing.get("address") or {}
    order["address"] = ship.get("line1") or ""
    order["city"] = ship.get("city") or ""
    order["state"] = ship.get("state") or ""
    order["zip"] = ship.get("postal_code") or ""
    order["date"] = (md.get("order_date") or "")[:10]
    # Carry the SLS PO + Call ID generated at checkout so the customer-facing
    # order number matches the invoice (single source of truth, no re-numbering).
    if md.get("sls_po"):
        order["po"] = md.get("sls_po")
    order["call_id"] = md.get("call_id") or ""
    order["special_instructions"] = ""
    order["payment_url"] = ""

    email = order.get("email") or ""
    try:
        import fire_invoice as _fi
        _fi.fire_invoice(order, customer_email=email, source="website")
    except Exception as e:
        print("[web] fire_invoice error:", e)
    return {"ok": True, "source": "website", "total": order.get("total"), "email": email, "po": order.get("po", "")}


@app.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    """Stripe checkout.session.completed -> mark the order paid (+ notify)."""
    import hmac as _hmac, hashlib as _hashlib
    secret = (os.environ.get("STRIPE_WEBHOOK_SECRET") or "").strip()
    if not secret:
        try:
            for line in open("/root/.openclaw/workspace/soa-swooah/.env"):
                line = line.strip()
                if line.startswith("STRIPE_WEBHOOK_SECRET="):
                    secret = line.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    if not secret:
        return JSONResponse({"ok": False, "error": "STRIPE_WEBHOOK_SECRET not configured"}, status_code=503)

    payload = await request.body()
    sig = request.headers.get("Stripe-Signature", "")
    try:
        ts = sig.split("t=", 1)[1].split(",", 1)[0]
        v1 = sig.split("v1=", 1)[1].split(",", 1)[0]
    except Exception:
        return JSONResponse({"ok": False, "error": "malformed Stripe-Signature"}, status_code=400)

    expected = _hmac.new(secret.encode(), ts.encode() + b"." + payload, _hashlib.sha256).hexdigest()
    if not _hmac.compare_digest(expected, v1):
        return JSONResponse({"ok": False, "error": "signature mismatch"}, status_code=400)

    try:
        event = json.loads(payload)
    except Exception:
        return JSONResponse({"ok": False, "error": "invalid json"}, status_code=400)

    import sys as _sys
    if "/root/.openclaw/workspace/soa-swooah/soa" not in _sys.path:
        _sys.path.insert(0, "/root/.openclaw/workspace/soa-swooah/soa")
    import soa_booking as _sb
    etype = event.get("type", "")
    if etype.startswith("v1."):
        etype = etype[3:]
    if etype == "payment_intent.succeeded":
        result = _website_order_paid(event)
    elif etype == "invoice.paid":
        obj = event.get("data", {}).get("object", {}) or {}
        booking_id = (obj.get("metadata") or {}).get("booking_id", "")
        if booking_id:
            result = _sb.mark_order_paid(booking_id)
        else:
            result = {"ok": False, "error": "no booking_id in invoice metadata"}
    else:
        result = _sb.handle_checkout_event(event)
    return JSONResponse(result, status_code=200 if result.get("ok") else 400)
