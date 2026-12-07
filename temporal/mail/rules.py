"""Mylsixs (📧🛡️ Mail Clerk) routing rules — the single source of truth for what
happens to every inbound email.

classify() → (category, priority)
route()    → destination ('miles' | 'captain' | 'discard')

The default is: route to Miles. She only short-circuits bounces (discard) and
direct-from-Captain mail (flag, never auto-handle). Everything else → Miles box.
"""
import re

# The Captain / owner — never auto-handle, always flag.
CAPTAIN_EMAILS = {
    "antonio.hudnall@gmail.com",
    "performacedepot@gmail.com",
    "info@psdepot.com",
}

# Known vendor/supplier domains (our AP vendors) — route to Miles for vendor comms.
VENDOR_DOMAINS = (
    "domtar.com", "acmtech", "iconex", "heartland", "labelsdirect", "hrtlp.com",
    "cas-usa", "impact paper", "flynnscale", "capton",
)

_BOUNCE = re.compile(
    r"mailer-daemon|postmaster|delivery status notification|undelivered mail"
    r"|delivery failure|returned mail|failure notice",
    re.I,
)
_ORDER = re.compile(
    r"\border|buy|purchase|need|want|case|roll|ribbon|paper|thermal|dozen"
    r"|\bqty\b|quantity|ship|invoice",
    re.I,
)
_QUESTION = re.compile(
    r"\?|how much|price|pricing|cost|shipping|tax|do you|what|which|available"
    r"|in stock|quote|lead time",
    re.I,
)


def classify(from_addr, subject, body):
    """Return (category, priority). Category ∈ {bounce, captain, order, question,
    vendor, unknown}; priority ∈ {URGENT, HIGH, NORMAL}."""
    frm = (from_addr or "").lower()
    subj = (subject or "").lower()
    text = f"{subj} {body or ''}"

    # 1. Bounces — discard.
    if _BOUNCE.search(frm) or _BOUNCE.search(subj):
        return "bounce", "NORMAL"

    # 2. Direct from the Captain — flag, never auto-handle.
    if any(a in frm for a in CAPTAIN_EMAILS):
        return "captain", "URGENT"

    # 3. Questions — route to Miles (answer/quote). Check BEFORE order so
    #    "How much is thermal paper?" isn't misread as an order.
    if _QUESTION.search(text):
        return "question", "NORMAL"

    # 4. Orders — route to Miles (the desk).
    if _ORDER.search(text):
        return "order", "HIGH"

    # 5. Vendor correspondence — route to Miles (vendor comms).
    if any(d in frm for d in VENDOR_DOMAINS):
        return "vendor", "NORMAL"

    # 6. Fallthrough.
    return "unknown", "NORMAL"


def route(category):
    """Destination for a classified email: 'miles' | 'captain' | 'discard'."""
    if category == "bounce":
        return "discard"
    if category == "captain":
        return "captain"
    return "miles"  # order / question / vendor / unknown → Miles
