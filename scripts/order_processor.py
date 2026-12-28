#!/usr/bin/env python3
"""
PSD Order Processor — my own pipeline (separate from the Google form).
Computes subtotal + tax (flat 9%) + margin, and generates a vendor-format order
block, from a structured order (SKU + quantity).
"""
import json

CATALOG_PATH = "/root/.openclaw/workspace/datadepot/data/psdepot_catalog.json"
ZIP_STATE_PATH = "/root/.openclaw/workspace/datadepot/data/zip_to_state.json"

def load_catalog():
    return json.load(open(CATALOG_PATH))

def process_order(items):
    """items = list of {sku, qty}. Returns full order summary."""
    cat = load_catalog()
    tax_rate = cat["tax_rate"]
    lines = []
    subtotal = 0.0
    cost = 0.0
    for it in items:
        p = next((x for x in cat["products"] if x["sku"] == it["sku"]), None)
        if not p:
            continue
        qty = it["qty"]
        sell = round(p["sell"] * qty, 2)
        c = round(p["cost"] * qty, 2) if p.get("cost") is not None else 0.0
        subtotal += sell
        cost += c
        lines.append({
            "sku": p["sku"], "name": p["name"], "spec": p["spec"], "pack": p.get("pack",""),
            "qty": qty, "sell": sell, "cost": c, "vendor": p.get("vendor"),
        })
    tax = round(subtotal * tax_rate, 2)
    shipping = shipping_for(items)
    total = round(subtotal + tax + shipping, 2)
    margin = round(subtotal - cost, 2)
    return {
        "lines": lines, "subtotal": round(subtotal, 2), "tax": tax,
        "shipping": shipping, "total": total, "cost": round(cost, 2), "margin": margin,
        "margin_pct": round((margin / cost * 100), 1) if cost else 0,
        "tax_rate": tax_rate,
    }

# --- in-state vs out-of-state tax determination (Captain, 2026-12-07) ---
# Out-of-state customers are NOT charged sales tax (no nexus). In-state (CA) pays
# the catalog rate. State is read from the order's `state` field, falling back to
# the ZIP code when state is missing/ambiguous. CA is the only nexus state today.

_ZIP_STATE = None

# Abbreviation -> full name, for natural spoken read-backs.
STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}

def state_name(abbr):
    """Full state name for an abbreviation (for spoken read-back), else the input."""
    a = (abbr or "").strip().upper()
    return STATE_NAMES.get(a, abbr)

def _load_zip_state():
    """Lazy-load the full 50-state ZIP -> state map (bundled JSON)."""
    global _ZIP_STATE
    if _ZIP_STATE is None:
        try:
            _ZIP_STATE = json.load(open(ZIP_STATE_PATH))
        except Exception:
            _ZIP_STATE = {}
    return _ZIP_STATE

def state_for_zip(zip_):
    """Return the 2-letter state for a US ZIP (full 50-state map, bundled).
    Falls back to a CA-range heuristic if the map file is unavailable."""
    z = (zip_ or "").strip()
    z = z.split("-")[0]
    z = z.rstrip(".,;:!? \t")  # strip trailing punctuation/space from STT ("94534." -> "94534")
    if len(z) != 5 or not z.isdigit():
        return ""
    st = _load_zip_state().get(z)
    if st:
        return st
    n = int(z)
    if 90001 <= n <= 96162:
        return "CA"
    return ""

def state_from_order(order):
    """Resolve the 2-letter state from the order (state field, then ZIP fallback)."""
    st = (order.get("state") or "").strip().upper()
    if len(st) == 2 and st.isalpha():
        return st
    return state_for_zip(order.get("zip") or "")

def is_california(order):
    return state_from_order(order) == "CA"

def resolve_tax_rate(order):
    """CA in-state -> catalog tax rate; out-of-state -> 0%; unknown -> CA (safe default)."""
    st = state_from_order(order)
    if st == "CA":
        return load_catalog()["tax_rate"]
    if st:  # a real, known out-of-state (NV, TX, ...) -> no nexus, 0%
        return 0.0
    # state could not be resolved -> default to CA (charge tax) rather than under-charge
    return load_catalog()["tax_rate"]

def apply_state_tax(order):
    """Recompute tax + total from subtotal + shipping using the state-aware rate.
    Call AFTER the order's state/zip are populated. Mutates and returns `order`.

    Shipping may carry a courtesy credit (`shipping_credit`): list the raw freight,
    then credit it back so the customer's net shipping is the difference."""
    rate = resolve_tax_rate(order)
    tax = round(order.get("subtotal", 0.0) * rate, 2)
    order["tax_rate"] = rate
    order["tax"] = tax
    credit = order.get("shipping_credit", 0.0)
    net_ship = round(order.get("shipping", 0.0) - credit, 2)
    order["shipping_credit"] = round(credit, 2)
    order["shipping_net"] = net_ship
    order["total"] = round(order.get("subtotal", 0.0) + tax + net_ship, 2)
    return order


def vendor_lines(order):
    """Vendor copy-paste order block (vendor part # + qty + cost)."""
    out = []
    for l in order["lines"]:
        if l["vendor"]:
            out.append(f"{l['vendor']} {l['name'].upper()} ({l['spec']})\n{qty_str(l)}")
    return "\n".join(out)

def qty_str(l):
    return f"{l['qty']}.00 CT {l['cost']:.2f}"


def mint_payment_link(order):
    """Generate a Stripe Checkout link from the FINALIZED order dict so the charge
    always matches the invoice total (single source of truth — no menu drift).

    Builds line items from `order['lines']` (unit sell price × qty), net shipping
    (after courtesy credit) and tax directly from the order, then delegates to
    soa_booking.checkout_session. Returns the URL string, or None on failure."""
    import os as _os
    env = "/root/.openclaw/workspace/soa-swooah/.env"
    if _os.path.exists(env):
        for line in open(env):
            line = line.strip()
            if line.startswith("STRIPE_SECRET_KEY="):
                _os.environ.setdefault("STRIPE_SECRET_KEY",
                                        line.split("=", 1)[1].strip().strip('"').strip("'"))
    import sys as _sys
    soa_dir = "/root/.openclaw/workspace/soa-swooah/soa"
    if soa_dir not in _sys.path:
        _sys.path.insert(0, soa_dir)
    try:
        import soa_booking as _sb
    except Exception:
        return None

    lines = []
    for l in order.get("lines", []):
        qty = l.get("qty") or 1
        unit = round((l.get("sell", 0) or 0) / qty, 2)
        lines.append({
            "name": f"{l.get('name','')} {l.get('spec','')}".strip(),
            "unit_cents": int(round(unit * 100)),
            "qty": qty,
        })
    if not lines:
        return None

    net_ship = order.get("shipping_net", order.get("shipping", 0.0))
    tax = order.get("tax", 0.0)
    ref = order.get("po") or ""

    r = _sb.checkout_session(
        lines,
        shipping_cents=int(round(net_ship * 100)),
        tax_cents=int(round(tax * 100)),
        reference=ref,
    )
    if r.get("ok"):
        return r.get("url")
    return None

if __name__ == "__main__":
    o = process_order([{"sku": "62245", "qty": 1}, {"sku": "67240", "qty": 1}])
    print(json.dumps(o, indent=2))


# --- PO number + full email (matches the production form's output format) ---
import datetime as _dt

_PO_SEQ_FILE = "/root/.openclaw/workspace/datadepot/data/po_seq.txt"

def _next_po():
    """PO number = SLS- + MMDDYY + 3-digit sequence (sales orders, distinct from customer POs)."""
    today = _dt.datetime.now()
    mmddyy = today.strftime("%m%d%y")
    try:
        seq = int(open(_PO_SEQ_FILE).read().strip())
    except Exception:
        seq = 0
    seq += 1
    open(_PO_SEQ_FILE, "w").write(str(seq))
    return f"SLS-{mmddyy}{seq:03d}"

def order_email(order):
    """Full order email in the production format."""
    lines = order["lines"]
    po = order.get("po") or _next_po()
    order["po"] = po
    ship = f"{order.get('address','')}\n{order.get('city','')}, {order.get('state','')} {order.get('zip','')}"
    ordered_items = "\n".join(f"{l['sku']} {l['name']} ({l['pack']}): {l['qty']}" for l in lines)

    profit_blocks = []
    for l in lines:
        p = l["sell"] - l["cost"]                       # line profit
        unit_cost = l["cost"] / l["qty"] if l["qty"] else 0
        unit_sell = l["sell"] / l["qty"] if l["qty"] else 0
        pct = round(p / l["cost"] * 100, 1) if l["cost"] else 0   # markup %
        profit_blocks.append(
            f"{l['sku']} {l['name']} ({l['pack']})\nQty: {l['qty']}\nCost: ${unit_cost:.2f}\n"
            f"Sell: ${unit_sell:.2f}\nLine Profit: ${p:.2f} ({pct}%)"
        )
    profit = "\n\n".join(profit_blocks)

    vendor = "\n\n".join(
        f"{DESC_VENDOR.get(l['sku'], l['name'])}\n{l['qty']}.00 CT {l['cost'] / l['qty']:.2f}"
        for l in lines
    )

    tax_pct = f"{order['tax_rate'] * 100:g}%"
    credit = order.get("shipping_credit", 0.0)
    courtesy_block = f"Courtesy Credit: -${credit:.2f}\n" if credit else ""
    return f"""Performance Supply Depot LLC
psdepot.com • 888-881-6834 • info@psdepot.com

PO Number:
{po}

New Customer Order Submitted

Business Name:
{order.get('business_name','')}

Manager:
{order.get('manager_name','')}
{order.get('email','')} {order.get('phone','')}

Ship To:
{ship}

Order Date:
{order.get('date','')}

Ordered Items:
{ordered_items}

----------------------------------------
PROFIT SUMMARY (INTERNAL ONLY)
----------------------------------------

{profit}

----------------------------------------
TOTALS
----------------------------------------
Subtotal (Sell): ${order['subtotal']:.2f}
Shipping: ${order['shipping']:.2f}
{courtesy_block}Tax ({tax_pct}): ${order['tax']:.2f}
Grand Total: ${order['total']:.2f}

Total Cost: ${order['cost']:.2f}
Total Profit: ${order['margin']:.2f} ({order['margin_pct']}%)

Special Instructions:
{order.get('special_instructions','')}

----------------------------------------
VENDOR ORDER FORMAT (COPY & PASTE BELOW)
----------------------------------------

Ship To:
{order.get('business_name','')}
{ship}

Items:
{vendor}

Special Instructions: {order.get('special_instructions','') or 'None'}

Thank you,
Performance Supply Depot LLC"""


# --- free-text order parser -> structured items ---
import re as _re

# Plain-English product-name aliases -> canonical SKU.
# Order matters: list specific phrases before generic ones so a longer match
# (e.g. "star ribbons") consumes the phrase before "ribbons" can re-match it.
NAME_ALIASES = [
    # test item (Stripe / payment testing).
    (r'\btest\s+item\b', 'TEST-001'),
    # 2¼" / 57mm thermal — short 74' = credit card (PF-175), long 230' (PF-157).
    (r'\bcredit\s+card\s+paper\b', 'PF-175'),
    (r'\b(?:2\.25|2\s*1/4|2¼|57\s*mm)\s*(?:x|×|by)\s*74\b', 'PF-175'),
    (r'\b(?:2\.25|2\s*1/4|2¼|57\s*mm)\s*(?:x|×|by)\s*230\b', 'PF-157'),
    # 3⅛" / 80mm thermal (wide receipt roll).
    (r'\bthermal\s+paper\b', 'PF-230'),
    (r'\b(?:3\s*1/8|3\.125|3⅛|80\s*mm)\s*(?:x|×|by)\s*230\b', 'PF-230'),
    (r'\b80\s*mm\b', 'PF-230'),
    (r'\b57\s*mm\b', 'PF-175'),
    # multi-ply bond paper.
    (r'\b(?:three|3)[\s\-]?ply\b', '18-333'),
    (r'\b(?:two|2)[\s\-]?ply\b', 'CC-235'),
    (r'\b(?:one|1)[\s\-]?ply\b', '13-305'),
    # bond paper (single-ply impact bond default; multi-ply handled by ply aliases).
    (r'\bimpact\s+bond\b', '13-305'),
    (r'\bbond\s+(?:paper|rolls?)\b', '13-305'),
    # ribbons.
    (r'\bstar\s+(?:micronics\s+)?ribbons?\b', '67240'),
    # bare 'ribbons' -> default 62245, but NOT when preceded by a SKU number
    # (e.g. '67240 ribbons' — the SKU already captured the ribbon intent).
    (r'(?<!\d\s)\bribbons?\b', '62245'),
    # spoken SKU numbers ('pf 157', '157', '15-7', etc.)
    (r'\bpf\s*[- ]?\s*157\b|\b15[- ]?7\b', 'PF-157'),
    (r'\bpf\s*[- ]?\s*175\b', 'PF-175'),
    (r'\bpf\s*[- ]?\s*230\b', 'PF-230'),
    # '2 and a quarter' / 'two and a quarter' thermal (2.25") -> PF-157 (230')
    (r'\b(?:two|2)\s+and\s+a\s+quarter\b', 'PF-157'),
]

def _qty_before(text, pos):
    """Nearest quantity within ~24 chars before `pos` ('2x', '2 cases', '1cs', '1 dozen')."""
    prefix = text[max(0, pos - 24):pos].lower()
    # strip SKU-like tokens (e.g. "PF-157", "62245", "13-305", "54-230") so their
    # digits aren't read as qty. Covers letter-prefixed AND digit-dash-digit SKUs.
    prefix = _re.sub(r'\b(?:[a-z]{1,4}[- ]?\d{2,6}|\d{2,3}-\d{2,4}|\d{5,6})\b', ' ', prefix)
    # explicit units FIRST — "1cs" / "1 case" / "2 dozen" / "3 rolls" are unambiguous.
    m = _re.findall(r'(\d+)\s*(?:cases?|cs\b|dozen|rolls?|each|ea\b)', prefix)
    if m:
        return int(m[-1])
    # "Nx" / "N x" multiplier, but NOT a decimal fraction like "2.25" (the "25" of "2.25 x 74").
    m = _re.findall(r'(?<![\d.])(\d+)\s*x', prefix)
    if m:
        return int(m[-1])
    nums = _re.findall(r'\b(\d{1,3})\b', prefix)               # small standalone numbers only
    return int(nums[-1]) if nums else 1


def _qty_after(text, pos):
    """Quantity immediately AFTER the SKU ('x2', 'x 4', '2 cases'). Returns int or None."""
    after = text[pos:pos + 24].lower()
    m = _re.match(r'\s*x\s*(\d+)', after)
    if m:
        return int(m.group(1))
    m = _re.match(r'\s*(\d+)\s*(?:cases?|cs\b|dozen|rolls?|each|ea\b)', after)
    if m:
        return int(m.group(1))
    return None

def parse_order(text):
    """Parse free-text order (e.g. '2x thermal paper' or '1 dozen 62245 ribbons') -> [{sku, qty}]."""
    if not text:
        return []
    catalog = load_catalog()
    items = []
    seen = set()

    # 1) literal SKU matches (most precise) — e.g. '62245', 'PF-230'.
    for p in catalog["products"]:
        sku = p["sku"]
        pat = _re.compile(r'(?i)(?<![a-z0-9])' + _re.escape(sku) + r'(?![a-z0-9])')
        for m in pat.finditer(text):
            qty = _qty_after(text, m.end()) or _qty_before(text, m.start())
            if sku not in seen:
                items.append({"sku": sku, "qty": qty})
                seen.add(sku)

    # 2) plain-English aliases (fallback) — e.g. 'thermal paper', 'ribbons'.
    alias_re = _re.compile(
        '(?i)' + '|'.join(f'(?P<a{i}>{pat})' for i, (pat, _) in enumerate(NAME_ALIASES))
    )
    for m in alias_re.finditer(text):
        for i, (_, sku) in enumerate(NAME_ALIASES):
            if m.group(f'a{i}') is not None:
                if sku not in seen:
                    items.append({"sku": sku, "qty": _qty_after(text, m.end()) or _qty_before(text, m.start())})
                    seen.add(sku)
                break
    return items


def ribbon_needs_clarification(text):
    """True if the order mentions ribbon(s) without specifying Epson vs Star
    (i.e. no 'star', no explicit 62245/67240). Gates auto-invoicing so a bare
    'ribbons' triggers an Epson/Star question instead of guessing 62245."""
    t = (text or '').lower()
    if not _re.search(r'ribbon', t):
        return False
    if _re.search(r'star', t) or _re.search(r'\b67240\b', t) or _re.search(r'\b62245\b', t):
        return False
    return True


# --- shipping + customer-facing output ---
SHIPPING_RATE = 17.72   # base rate, applied per unit (paper = per case; ribbons = per 2 dozen)
RIBBON_SKUS = ("62245", "67240")
LABEL_DIVISIONS = ("Labels",)   # shelf tags / labels ship as ONE flat group, not per-roll

def _division_for(sku):
    try:
        for p in load_catalog()["products"]:
            if p["sku"] == sku:
                return p.get("division", "")
    except Exception:
        pass
    return ""

def shipping_for(items):
    """Shipping:
      - Paper (division 'Paper' / default): $17.72 per case (1 item = 1 case).
      - Ribbons (62245/67240): $17.72 per gross (144 ribbons = 12 dozen), rounded up.
      - Labels (division 'Labels'): ONE flat $17.72 per line regardless of qty
        (shelf tags are NOT per-roll freight)."""
    total = 0.0
    for it in items:
        sku = it["sku"]; qty = it["qty"]
        if sku in RIBBON_SKUS:
            total += SHIPPING_RATE * ((qty + 143) // 144)
        elif _division_for(sku) in LABEL_DIVISIONS:
            total += SHIPPING_RATE          # flat, one shipment
        else:
            total += SHIPPING_RATE * qty
    return round(total, 2)

def _fmt(n):
    return f"${n:,.2f}"


def _spoken_unit(sku, qty):
    """Sales unit for a spoken/SMS read-back. Paper -> case(s) (a case = 50 rolls),
    ribbon -> dozen, labels -> roll(s), everything else -> each."""
    if sku in RIBBON_SKUS:
        return "dozen"
    if _division_for(sku) in LABEL_DIVISIONS:
        return "roll" if qty == 1 else "rolls"
    if _division_for(sku) == "Paper":
        return "case" if qty == 1 else "cases"
    return "each"


def readback_line(l):
    """Spoken/SMS read-back of one line item: catalog description + correct sales unit.

    Paper is quoted in CASES (never rolls). e.g.
        "2 cases of Epson Thermal 3 1/8\" x 230', Phenol-Free"  (not "2x PF-230", not "100 rolls")
    """
    qty = int(l.get("qty") or 1)
    sku = (l.get("sku") or "").strip()
    name = (l.get("name") or "").strip()
    spec = (l.get("spec") or "").strip()
    # Paper names carry "Rolls" (e.g. "Epson Thermal Rolls") — strip it so we don't
    # say "Thermal Rolls ... cases" (Captain: paper is sold as cases, not rolls).
    if _division_for(sku) == "Paper":
        name = _re.sub(r"\s*rolls?$", "", name, flags=_re.IGNORECASE).strip()
    desc = " ".join(x for x in [name, spec] if x)
    unit = _spoken_unit(sku, qty)
    return f"{qty} {unit} of {desc}"


def spoken_po(po):
    """Render an SLS- PO for speech so the digits are read one-at-a-time, not as a
    giant number. 'SLS-121325001' -> 'S L S 1 2 1 3 2 5 0 0 1'."""
    p = (po or "").strip()
    if not p:
        return p
    if p.upper().startswith("SLS-"):
        return "S L S " + " ".join(p[4:])
    return " ".join(p)


def customer_email(order):
    """Customer thank-you email body (matches production wording)."""
    po = order.get("po")
    return (f"Thank you for your order!\n\n"
            f"Your order number is {po}. Please find a courtesy invoice attached.\n\n"
            f"We'll process your order and send tracking as soon as it ships.\n\n"
            f"Thank you,\nPerformance Supply Depot LLC")

def courtesy_invoice_html(order):
    """Courtesy invoice HTML (matches the production PDF layout)."""
    po = order.get("po")
    rows = "".join(
        f"<tr><td>{l['name']} {l['spec']} ({l['pack']})</td>"
        f"<td style='text-align:center'>{l['qty']}</td>"
        f"<td style='text-align:right'>{_fmt(l['sell']/l['qty'] if l['qty'] else l['sell'])}</td>"
        f"<td style='text-align:right'>{_fmt(l['sell'])}</td></tr>"
        for l in order["lines"]
    )
    ship = order.get("shipping", 0.0)
    credit = order.get("shipping_credit", 0.0)
    grand = order["total"]
    tax_pct = f"{order['tax_rate']*100:g}%"
    credit_line = f'<br>Courtesy Credit -{_fmt(credit)}' if credit else ""
    return f"""<html><body style="font-family:Arial,sans-serif;font-size:13px;color:#111">
<div style="text-align:center;font-size:16px;font-weight:bold">Performance Supply Depot LLC</div>
<div style="text-align:center">1880 Oak Point Court, Fairfield, CA 94534</div>
<div style="text-align:center">888-881-6834 &bull; info@psdepot.com</div>
<hr>
<p><em>Please find a courtesy invoice for your order. Thank you!</em></p>
<p><strong>PO Number:</strong> {po}<br><strong>Order Date:</strong> {order.get('date','')}</p>
<p><strong>Bill To / Ship To:</strong><br>
{order.get('business_name','')}<br>
{order.get('address','')}<br>
{order.get('city','')}, {order.get('state','')} {order.get('zip','')}</p>
<table width="100%" cellpadding="6" style="border-collapse:collapse">
<tr style="background:#eee">
<th style="text-align:left">Description</th><th>Qty</th>
<th style="text-align:right">Unit Price</th><th style="text-align:right">Line Total</th></tr>
{rows}
</table>
<p style="text-align:right">
Subtotal {_fmt(order['subtotal'])}<br>
Shipping {_fmt(ship)}{credit_line}<br>
Tax ({tax_pct}) {_fmt(order['tax'])}<br>
<strong>Total {_fmt(grand)}</strong>
</p>
</body></html>"""


def courtesy_invoice_pdf(order, path):
    """Generate a courtesy-invoice PDF (matches the production PDF layout) via reportlab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

    styles = getSampleStyleSheet()
    c = ParagraphStyle('c', parent=styles['Normal'], alignment=1, fontSize=9, leading=12)
    b = ParagraphStyle('b', parent=styles['Normal'], alignment=1, fontSize=14, leading=16)
    l = ParagraphStyle('l', parent=styles['Normal'], fontSize=9, leading=12)
    r = ParagraphStyle('r', parent=styles['Normal'], alignment=2, fontSize=9, leading=13)

    ship = order.get("shipping", 0.0)
    credit = order.get("shipping_credit", 0.0)
    tax_pct = f"{order['tax_rate']*100:g}%"
    po = order.get("po")

    story = [
        Paragraph("Performance Supply Depot LLC", b),
        Paragraph("1880 Oak Point Court, Fairfield, CA 94534", c),
        Paragraph("888-881-6834 &bull; info@psdepot.com", c),
        Spacer(1, 8),
        HRFlowable(width="100%", thickness=0.7, color=colors.black),
        Spacer(1, 8),
        Paragraph("<i>Please find a courtesy invoice for your order. Thank you!</i>", l),
        Spacer(1, 8),
        Paragraph(f"<b>PO Number:</b> {po}", l),
        Paragraph(f"<b>Order Date:</b> {order.get('date','')}", l),
        Spacer(1, 8),
        Paragraph("<b>Bill To / Ship To:</b>", l),
        Paragraph(order.get("business_name",""), l),
        Paragraph(order.get("address",""), l),
        Paragraph(f"{order.get('city','')}, {order.get('state','')} {order.get('zip','')}", l),
        Spacer(1, 12),
    ]

    # order details table
    data = [[Paragraph("<b>Description</b>", l), Paragraph("<b>Qty</b>", c), Paragraph("<b>Unit Price</b>", r), Paragraph("<b>Line Total</b>", r)]]
    for ln in order["lines"]:
        unit = ln["sell"] / ln["qty"] if ln["qty"] else ln["sell"]
        data.append([
            Paragraph(f"{ln['name']} {ln['spec']} ({ln['pack']})", l),
            Paragraph(str(ln["qty"]), c),
            Paragraph(_fmt(unit), r),
            Paragraph(_fmt(ln["sell"]), r),
        ])
    tbl = Table(data, colWidths=[3.4*inch, 0.7*inch, 1.2*inch, 1.2*inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eeeeee")),
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 6),
        ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    # totals
    story.append(Paragraph(f"Subtotal {_fmt(order['subtotal'])}", r))
    story.append(Paragraph(f"Shipping {_fmt(ship)}", r))
    if credit:
        story.append(Paragraph(f"Courtesy Credit -{_fmt(credit)}", r))
    story.append(Paragraph(f"Tax ({tax_pct}) {_fmt(order['tax'])}", r))
    story.append(Paragraph(f"<b>Total {_fmt(order['total'])}</b>", r))

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawCentredString(letter[0]/2, 0.5*inch,
            "Performance Supply Depot LLC \u2022 1880 Oak Point Court, Fairfield, CA 94534")
        canvas.drawCentredString(letter[0]/2, 0.35*inch,
            "888-881-6834 \u2022 info@psdepot.com \u2022 psdepot.com")
        canvas.drawCentredString(letter[0]/2, 0.2*inch,
            "Thank you for your business!")
        canvas.restoreState()

    doc = SimpleDocTemplate(path, pagesize=letter, topMargin=0.75*inch, bottomMargin=0.9*inch,
                            leftMargin=0.9*inch, rightMargin=0.9*inch)
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return path


# --- payment thank-you (post-collection) ---
from urllib.parse import urlencode as _urlencode

def payment_thank_you_link(date, ref, amount, method, name):
    """Build the thank-you-payment.html URL with the customer's fields pre-filled."""
    params = _urlencode({
        "date": date, "ref": ref, "amount": amount,
        "method": method, "name": name,
    })
    return f"https://psdepot.com/thank-you-payment.html?{params}"

def payment_thank_you_email_html(date, ref, amount, method, name):
    """HTML email body: thank-you + link to the pre-filled thank-you page."""
    link = payment_thank_you_link(date, ref, amount, method, name)
    amt = f"${float(amount):,.2f}" if amount else ""
    return f"""<html><body style="font-family:Arial,sans-serif;color:#111;font-size:14px">
<p>Dear {name},</p>
<p>Thank you for your payment of <strong>{amt}</strong> on {date}.</p>
<p>We truly appreciate your business. Your transaction is confirmed:</p>
<ul>
<li><strong>Reference:</strong> {ref}</li>
<li><strong>Amount:</strong> {amt}</li>
<li><strong>Method:</strong> {method}</li>
</ul>
<p style="margin:24px 0">
<a href="{link}" style="background:#2d5a87;color:#fff;padding:12px 24px;border-radius:8px;
text-decoration:none;font-weight:bold;display:inline-block">View Your Payment Receipt</a>
</p>
<p>Or copy this link:<br><a href="{link}">{link}</a></p>
<p>— Performance Supply Depot LLC<br>
psdepot.com &bull; 888-881-6834 &bull; info@psdepot.com</p>
</body></html>"""


# --- vendor order routing ---
VENDORS = {
    "DOMTAR": {"to": "customersupport.pos@domtar.com", "cc": "arlene.belarde@domtar.com"},
    "GODEX":  {"to": "insidesalesga@godexintl.com", "cc": "ordersga@godexintl.com"},
    "ACM":    {"to": "eorders@acmtech.com", "cc": "credit@acmtech.com"},
}

VENDOR_BY_SKU = {
    "PF-230": "DOMTAR", "PF-157": "DOMTAR", "18-333": "DOMTAR",
    "CC-235": "DOMTAR", "13-305": "DOMTAR", "PF-175": "DOMTAR",
    "15-350": "DOMTAR",
    "61-630": "GODEX",
    "62245": "ACM", "67240": "ACM",
}

DESC_VENDOR = {
    "PF-230": "9078-2489 3 1/8 X 230 48G NP 50RL/CTN",
    "PF-157": "9078-0473 2 1/4 X 230 48G NP 50RL/CTN",
    "18-333": "3-PLY 3\" 50RL/CTN",
    "CC-235": "9077-0047 3 X 90 MULTI PLY W/C 50 RLS/CTN",
    "13-305": "9074-0243 3 x 165' BOND 50 RL/CTN",
    "PF-175": "9078-0175 2 1/4 X 74 48G NP 50RL/CTN",
    "15-350": "9078-2491 2.25 X 50 48G NP 50RL/CTN",
    "61-630": "Shelf Tag - Godex 2.25 X 1.25 (per roll)",
    "62245": "38619ERC30BR EPSON COMPATIBLE RIBBON (ERC-30/34/38)",
    "67240": "51619RC700BR STAR SP700 COMPATIBLE RIBBON",
}

def vendor_order_email(order):
    """Build blind-drop vendor PO emails (Domtar for paper; ACM items flagged for API)."""
    po = order.get("po")
    business = order.get("business_name", "")
    addr = order.get("address", "")
    city = order.get("city", "")
    state = order.get("state", "")
    zip_ = order.get("zip", "")
    cityline = ", ".join(x for x in [city, (state + " " + zip_).strip()] if x)
    # full multi-line ship-to for the body; single-line for the subject
    ship_to_full = "\n".join(x for x in [business, addr, cityline] if x)
    ship_to_short = ", ".join(x for x in [business, addr, cityline] if x) or "PSD"
    attention = order.get("manager_name") or ""
    notes = order.get("special_instructions") or ""

    _cat = {p["sku"]: p for p in load_catalog()["products"]}
    domtar_lines = []
    godex_lines = []
    acm_lines = []
    for l in order["lines"]:
        sku = l["sku"]
        p = _cat.get(sku, {})
        v = p.get("vendor_name") or VENDOR_BY_SKU.get(sku, "DOMTAR")
        desc = DESC_VENDOR.get(sku, f"{p.get('vendor', l.get('vendor',''))} {p.get('name', l['name'])}")
        if v == "ACM":
            acm_lines.append((l, desc))
        elif v == "GODEX":
            godex_lines.append((l, desc))
        else:
            domtar_lines.append((l, desc))

    out = {"domtar": None, "godex": None, "acm": None}

    def _unit(l):
        if l["sku"] in ("62245", "67240"):
            return "dozen"
        if _division_for(l["sku"]) in LABEL_DIVISIONS:
            return "roll"
        return "case"

    if domtar_lines:
        items = "".join(f"{desc}\nQty: {l['qty']} {_unit(l)}\n\n" for l, desc in domtar_lines)
        body = (f"Please process the following blind drop order:\n\n"
                f"PO Number: {po}\n"
                f"Ship To: {ship_to_full}\n"
                f"Attention: {attention}\n\n"
                f"Items:\n------\n{items}"
                f"Special Instructions: {notes or 'None'}\n\n"
                f"Thank you,\nPerformance Supply Depot LLC")
        out["domtar"] = {
            "to": VENDORS["DOMTAR"]["to"], "cc": VENDORS["DOMTAR"]["cc"],
            "subject": f"Blind Drop PO {po} - {ship_to_short}",
            "body": body,
        }
    if godex_lines:
        items = "".join(f"{desc}\nQty: {l['qty']} {_unit(l)}\n\n" for l, desc in godex_lines)
        body = (f"Please process the following order:\n\n"
                f"PO Number: {po}\n"
                f"Ship To: {ship_to_full}\n"
                f"Attention: {attention}\n\n"
                f"Items:\n------\n{items}"
                f"Special Instructions: {notes or 'None'}\n\n"
                f"Thank you,\nPerformance Supply Depot LLC")
        out["godex"] = {
            "to": VENDORS["GODEX"]["to"], "cc": VENDORS["GODEX"]["cc"],
            "subject": f"Label Order {po} - {ship_to_short}",
            "body": body,
        }
    if acm_lines:
        items = "".join(f"{desc}\nQty: {l['qty']} {_unit(l)}\n\n" for l, desc in acm_lines)
        body = (f"Please process the following order:\n\n"
                f"PO Number: {po}\n"
                f"Ship To: {ship_to_full}\n"
                f"Attention: {attention}\n\n"
                f"Items:\n------\n{items}"
                f"Special Instructions: {notes or 'None'}\n\n"
                f"Thank you,\nPerformance Supply Depot LLC")
        out["acm"] = {
            "to": VENDORS["ACM"]["to"], "cc": VENDORS["ACM"]["cc"],
            "subject": f"Ribbon Order {po} - {ship_to_short}",
            "body": body,
        }
    return out


# --- owner CC routing (business owners who also receive the courtesy invoice) ---
# Keyed by a case-insensitive substring of the business_name. When an order's
# business matches, these owners are CC'd (and receive) the courtesy invoice
# alongside the location GM. Captain, 2026-12-07: all Tomatina accounts.
OWNER_CC = {
    "TOMATINA": [
        "Darwin_Mejia@tomatina.com",
        "Rogelio_Jacinto@tomatina.com",
    ],
}

def owner_cc_emails(order):
    """Owner emails to CC on the courtesy invoice, based on the business name."""
    biz = (order.get("business_name") or "").upper()
    out = []
    for key, emails in OWNER_CC.items():
        if key in biz:
            for e in emails:
                if e and e not in out:
                    out.append(e)
    return out


# --- vendor email switch (default OFF for safety) ---
import os as _os
_VENDOR_SWITCH = "/root/.openclaw/workspace/datadepot/data/vendor_email_switch.json"

def vendor_emails_enabled():
    """True only if the vendor-email switch is explicitly flipped on."""
    try:
        return bool(json.load(open(_VENDOR_SWITCH)).get("vendor_emails_enabled", False))
    except Exception:
        return False

def set_vendor_emails(enabled):
    json.dump({"vendor_emails_enabled": bool(enabled)}, open(_VENDOR_SWITCH, "w"), indent=2)
    return bool(enabled)
