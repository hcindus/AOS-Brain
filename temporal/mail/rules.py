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
    "performancesupplydepotsales@gmail.com",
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
    r"\border|buy|purchase|case|roll|ribbon|paper|thermal|dozen"
    r"|\bqty\b|quantity",
    re.I,
)
# Strong order signal: part numbers + quantity units, so a Captain's drop-ship
# ("9078-0473 ... 50 RLS/CTN") routes as an order, not a flagged captain note.
_ORDER_STRONG = re.compile(
    r"\d+\s*(?:ctn|rls|case|roll|dozen)\b"   # "50 RLS", "2 cases"
    r"|\d{3,}-\d{3,}"                        # vendor part #s 9078-0473
    r"|\bpf-\d+\b",                          # SKUs PF-157
    re.I,
)
_QUESTION = re.compile(
    r"\?|how much|price|pricing|cost|shipping|tax|do you|what|which|available"
    r"|in stock|quote|lead time",
    re.I,
)
# Shipment / vendor confirmation emails (Domtar Receiptco, ACM) — create ticket + tracking.
_SHIPMENT = re.compile(
    r"shipment notification|order confirmation|order reference|tracking number|track package",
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

    # 1.5 Drop Ship — the Captain's explicit order signal, checked BEFORE questions
    #     so "Drop Ship ... ship to X" isn't mis-classified as a question.
    if "drop ship" in text or "dropship" in text:
        return "order", "HIGH"

    # 2. Questions — before order ("How much is thermal paper?").
    if _QUESTION.search(text):
        return "question", "NORMAL"

    # 2.5 Shipment notifications (Domtar Receiptco / ACM) — create ticket + tracking.
    if _SHIPMENT.search(text):
        return "shipment", "NORMAL"

    # 3. Orders — strong signal (part # + qty) checked BEFORE captain, so the
    #    Captain's drop-ship/order emails auto-route to the desk (process as order).
    if _ORDER_STRONG.search(text) or _ORDER.search(text):
        return "order", "HIGH"

    # 4. Direct from the Captain (non-order) — flag, never auto-handle.
    if any(a in frm for a in CAPTAIN_EMAILS):
        return "captain", "URGENT"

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
    return "miles"  # order / question / shipment / vendor / unknown → Miles
