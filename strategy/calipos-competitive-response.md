# CaliPOS Competitive Response — 2026-12-14

## 1. Scraping Evidence (CONFIRMED)

CaliPOS (`cali-pos.com`) scraped Performance Supply Depot's catalog verbatim.
Their SKU scheme = our internal part number + slug. Prices and descriptions match exactly.

| Our part # | Their SKU | Price | Notes |
|---|---|---|---|
| 54-230 | 54-230-epson-thermal | $99.00 | description copied incl. "$99.00/case" tail |
| PF-230 | pf-230-phenol-free-thermal-paper | $124.10 | word-for-word |
| 62245 | 62245-erc-ribbons | $42.00 | word-for-word |
| 67240 | 67240-star-ribbons | $52.00 | word-for-word |
| 15-157 | 15-157-2-1-4-x-230-thermal | $82.00 | |
| 15-160 | 15-160-2-1-4-x-60-thermal | $39.00 | |
| 15-185 | 15-185-2-1-4-x-85-170-thermal | $39.00 | |
| 15-350 | 15-350-2-1-4-x-50-thermal | $22.95 | |
| 15-741 | 15-741-credit-card-paper | $39.00 | |

Additional tells:
- Fractional prices `$848.33`, `$898.33`, `$131.67`, `$196.67`, `$151.67`, `$478.33` appear on BOTH sites — these come from our wholesale × markup formula, not round retail pricing.
- `SPS-320` $848.33 on theirs vs our `ER-945 Dual-Station` $848.33 — same odd figure.
- SAM4S ER-180U $265 matches our price exactly.

**Legal posture options (not yet exercised):**
1. Cease-and-desist (DMCA-style / ToS scraping notice).
2. Check robots.txt + any anti-scraping language in our ToS.
3. Log the scrape (server access logs) to establish timestamped evidence.

---

## 2. Auto-Ship + Stripe Plan (counter the 10% subscription + frictionless checkout)

### Goal
Match/beat CaliPOS's "Auto-Ship save 10%" and their Stripe self-serve checkout.
We already do bulk discount — formalize as recurring auto-ship.

### Auto-Ship Program (subscription lock-in)
- **Offer:** 10% off every recurring order (match), OR 12% to one-up — decide margin.
- **Tiers:** Auto-Ship (10%), Auto-Ship + annual prepay (12%).
- **Frequency:** weekly / bi-weekly / monthly selectable per SKU.
- **Cadence engine:** re-use existing `psdepot_order_automation.js` + order history.
- **Churn defense:** "skip a shipment" instead of cancel; lock-in via predictability.
- **Copy anchor:** "Save 10% on every order, automatically. Pause or skip anytime."

### Stripe self-serve checkout
- We already have Stripe keys (`.env` + `payment_server.py` / `credit_card_server.py` / `checkout.html`).
- **Action:** wire catalog → cart → Stripe Checkout for supplies (commodity SKUs first: thermal paper, ribbons, till inserts).
- **Priority:** top 20 repeat SKUs get one-click reorder buttons.
- **Keep "call for quote" only for** custom cabling, large installs, integrated scales.

### Order of operations (this week)
1. Enable Stripe checkout on top-20 supplies SKUs.
2. Launch Auto-Ship 10% recurring.
3. Add "Auto-Ship" toggle to cart + product pages.

---

## 3. Homepage AI/Voice Messaging (own the story before "Alba" does)

### Problem
Our homepage has ZERO AI/automation story. CaliPOS leads with "24/7 AI Receptionist + review booster."
We have a full SI voice-agent stack + 19 years trust. We should not concede this.

### Proposed hero copy (draft)

> **Your store, never missing a call.**
> 24/7 AI receptionist answers every order, reservation, and rush-hour call — while
> our same-day Bay Area supply team keeps your counters stocked.
>
> **AI Receptionist from $249/mo · POS + AI Bundle from $399/mo**
> **Same-day Bay Area delivery · 500+ products · 19 years**

### Three pillars (match their clarity, flat pricing)
1. **Break/Fix** — depot repair from $95 · on-site from $195
2. **Supplies** — same-day Bay Area, 500+ products, auto-ship save 10%
3. **Automation** — AI receptionist $249/mo · review booster · POS+AI bundle $399/mo

### Why we win the AI story
- We have a real SI stack + voice agents (Miles, Alba's entire product category is our OS).
- They sell "one receptionist bot." We sell the operating system + the supplies + the service + the 19-year relationship.
- Position: "They answer calls. We run your front-of-house."

---

## 4. Strategic verdict (one-liner)
They scraped our catalog to undercut us on a commodity, then added checkout + a subscription discount + an AI bot. Counter with: (1) auto-ship 10%+ match, (2) Stripe one-click reorder, (3) front-and-center AI/voice offer. Consider a C&D for the scrape.
