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
import os, json, sqlite3, asyncio
import requests
from datetime import datetime, timezone
from fastapi import FastAPI, Request, Response
from xml.sax.saxutils import escape
from fastapi.responses import PlainTextResponse

app = FastAPI(title="PSD AI Receptionist (Miles)")

# --- config ---
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("RECEPTIONIST_MODEL", "qwen2.5:14b")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-6-sol")
FORWARD_NUMBER = os.environ.get("RECEPTIONIST_FORWARD", "+14155719724")
PERSONAL_NUMBER = os.environ.get("RECEPTIONIST_PERSONAL", "+14155326834")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
PUBLIC_URL = os.environ.get("RECEPTIONIST_PUBLIC_URL", "https://psdepot.com/receptionist")
DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"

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
    "Only thank them and say goodbye when the caller is clearly finished. "
    "Say 'Performance Supply Depot', never an abbreviation. "
    "Our website is psdepot.com — never invent a different URL."
)

# in-memory conversation history (CallSid -> list of messages)
HISTORY = {}
OUTBOUND_CALLS = set()  # CallSids that originated as outbound cold-calls
ANTONIO_ASKED = set()   # CallSids where we've asked "business or personal?"
PENDING = {}            # CallSid -> the finished LLM reply (two-phase)
POLL_BUDGET = int(os.environ.get("RECEPTIONIST_POLL_BUDGET", "25"))  # 25 polls * 2s = ~50s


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


def _ollama(messages):
    """Call the LLM backend (OpenAI GPT-6 if a key is set, else local Ollama)."""
    if OPENAI_API_KEY:
        try:
            r = requests.post(
                f"{OPENAI_BASE_URL}/chat/completions",
                json={"model": OPENAI_MODEL, "messages": messages, "max_completion_tokens": 300},
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                timeout=30,
            )
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass  # fall through to Ollama
    try:
        r = requests.post(
            f"{OLLAMA}/v1/chat/completions",
            json={"model": MODEL, "messages": messages, "temperature": 0.4, "max_tokens": 150},
            timeout=30,
        )
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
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
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=10,
        )
        return True
    except Exception:
        return False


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
    except Exception:
        return
    c = customer or {}
    q = dict(quote)
    q["business_name"] = c.get("business", "")
    q["manager_name"] = c.get("name", "")
    q["email"] = c.get("email", "")
    q["address"] = c.get("shipping_address", "") or ""
    q["city"] = q["state"] = q["zip"] = ""
    q["date"] = datetime.now().strftime("%m/%d/%Y")
    q["special_instructions"] = ""
    q["tax_rate"] = 0.09
    try:
        email = _op.order_email(q)
        _sc.send_order_email(f"New Customer Order Submitted — {q.get('po','')}", email)
    except Exception:
        pass
    # customer-facing courtesy PDF
    try:
        order_for_pdf = {"id": q.get("po", ""), "name": q.get("manager_name", ""),
                         "phone": from_number,
                         "items": [{"key": l["sku"], "name": l["name"], "qty": l["qty"],
                                    "unit_cents": int(round(l["sell"] / l["qty"] * 100))}
                                   for l in q.get("lines", []) if l.get("qty")]}
        _sc.generate_courtesy_invoice(customer, order_for_pdf, phone=from_number)
    except Exception:
        pass


@app.post("/receptionist/voice")
async def voice(request: Request):
    """Greeting + route by intent (Miles)."""
    body = await request.form()
    call_sid = body.get("CallSid", "")
    from_number = body.get("From", "")
    speech = (body.get("SpeechResult") or "").strip()

    # Reverse lookup + phone log: know who called, no matter what.
    _courtesy(call_sid, from_number)

    if call_sid and call_sid not in HISTORY:
        HISTORY[call_sid] = []

    # First turn: greeting. Subsequent turns: hand to the LLM responder.
    if not speech:
        return _xml(
            _say("Thanks for calling Performance Supply Depot. This is Miles. Are you calling about "
                 "a repair, ordering supplies, or something else?") +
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
    speech = (body.get("SpeechResult") or "").strip().lower()

    # No speech detected (caller was silent or too quiet). Re-ask once, then transfer.
    if not speech:
        return _xml(
            _say("Sorry, I didn't catch that. Are you calling about a repair, ordering supplies, "
                 "or something else?") +
            f"<Gather input=\"speech\" action=\"{PUBLIC_URL}/respond\" speechTimeout=\"auto\" timeout=\"10\" />"
        )

    # Answer to "is this business or personal?" (asked below when they name Antonio).
    if call_sid in ANTONIO_ASKED:
        ANTONIO_ASKED.discard(call_sid)
        personal = any(k in speech for k in ["personal", "private", "home"])
        target = PERSONAL_NUMBER if personal else FORWARD_NUMBER
        _log_contact(from_number, "interested",
                     "caller asked for Antonio — routed to " + ("personal" if personal else "business"))
        return _xml(
            _say("Thanks for calling. Let me connect you now.") +
            f"<Dial timeout=\"20\">{target}</Dial>"
        )

    # Caller specifically asked for Antonio → ask business or personal.
    if "antonio" in speech:
        ANTONIO_ASKED.add(call_sid)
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
        return _xml(
            _say("Thanks for calling. Let me connect you with someone now.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    if any(k in speech for k in ["repair", "support", "technician", "broken", "printer", "scale", "register"]):
        _log_contact(from_number, "interested", "caller wanted support — forwarded")
        return _xml(
            _say("Thanks for calling. One moment, connecting you now.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    if any(k in speech for k in ["message", "leave a message", "voicemail"]):
        _log_contact(from_number, "reengage", "caller left a message")
        return _xml(
            _say("Please leave your name, business name, phone number, and what you need after the tone.") +
            f"<Record action=\"{PUBLIC_URL}/recording\" maxLength=\"60\" playBeep=\"true\" transcribe=\"true\" />"
        )

    if any(k in speech for k in ["order", "buy", "purchase", "reorder", "want to order",
                                 "supplies", "supply", "thermal paper", "paper", "ribbons", "ribbon"]):
        items, quote = _push_order(from_number, speech)
        _log_contact(from_number, "order", f"voice order: {speech[:200]}")
        # Full 'New Customer Order Submitted' email (cost + profit) + courtesy PDF.
        _courtesy(call_sid, from_number, quote)
        return _xml(
            _say("Thanks for calling. Let me connect you with Antonio to take your order.") +
            f"<Dial timeout=\"20\">{FORWARD_NUMBER}</Dial>"
        )

    # otherwise: conversational turn via Ollama — two-phase. Answer fast with a hold,
    # compute in the background, serve the reply once the poll endpoint sees it ready.
    HISTORY.setdefault(call_sid, []).append({"role": "user", "content": speech})
    history = HISTORY[call_sid][-6:]
    prompt = OUTBOUND_SYSTEM_PROMPT if call_sid in OUTBOUND_CALLS else SYSTEM_PROMPT
    PENDING.pop(call_sid, None)  # clear any stale answer from a prior turn
    asyncio.create_task(_background_llm(call_sid, prompt, history))

    return _xml(
        _say("One moment, let me check that.") +
        f"<Redirect method=\"POST\">{PUBLIC_URL}/poll?n=0</Redirect>"
    )


@app.post("/receptionist/recording")
async def recording(request: Request):
    """Voicemail callback — transcribe → Telegram + log."""
    body = await request.form()
    from_number = body.get("From", "")
    transcript = (body.get("TranscriptionText") or "").strip()

    if transcript:
        _notify_captain("📞 New voicemail", f"New voicemail\nFrom: {from_number}\nTranscript: {transcript}")
        _log_contact(from_number, "reengage", f"voicemail: {transcript[:200]}")
        return _xml(_say("Thank you. Your message has been sent. Goodbye.") + "<Hangup/>")

    # no transcript → still notify of the missed call
    _notify_captain("📞 Missed call", f"Missed call (no message)\nFrom: {from_number}")
    _log_contact(from_number, "voicemail", "missed call, no message")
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
