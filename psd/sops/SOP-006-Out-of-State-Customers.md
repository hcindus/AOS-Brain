# SOP-006 — Out-of-State Customer Policy

**KPI:** Every out-of-state order ships with correct destination tax, valid resale docs (where tax-exempt), and confirmed shipping — zero tax under/over-collection.

**Owner:** Miles (Sales) · **Related:** SOP-005 (Resale Certificate Management), SOP-002 (Quote Generation)

---

## 1. Scope

"Out-of-state" = any customer whose **ship-to** address is outside California (PSD's home/nexus state). Applies to orders received via SMS, phone, or email.

## 2. Tax — destination-based (the rule)

- Sales tax follows the **ship-to** state, not PSD's location.
- PSD collects sales tax **only where it has nexus** (physical presence or economic nexus per state thresholds). Today that is effectively **California only**.
- For a non-nexus state (e.g. Tennessee), PSD does **not** collect sales tax — the customer self-reports use tax.
- **Do NOT apply a flat 9% to out-of-state shipments.** The flat 9% is a CA-only figure and is incorrect across state lines.
- **Target:** move to **Stripe Tax** (automatic per-destination rate) — pending (see 2026-12-05). Until then, out-of-state orders should default to **0% (no tax)** unless the state is CA or we've registered there.

## 3. Resale certificates (tax-exempt buyers)

- A reseller in **any** state buys tax-free by supplying a **valid resale certificate from their own state**.
- PSD accepts resale certificates from **all 50 states** (see `psdepot/resale-licenses.html` + `psdepot/data/resale-numbers.json`).
- Collection / verification / storage / renewal → follow **SOP-005**. Never ship tax-exempt without a current, verified certificate on file.

## 4. Seller's permit / registration (PSD side)

- PSD registers for a **seller's permit** only in states where **nexus** is triggered. We do **not** blanket-register in all 50 states.
- The customer's **resale certificate** is a document the *customer* holds — it is not something PSD "obtains" for all 50 states. (Avoid conflating "customer resale cert" with "PSD seller's permit.")

## 5. Shipping

- Out-of-state orders ship **drop-ship / freight** (no local delivery).
- Confirm carrier + tracking; send tracking to the customer on ship (per the courtesy-invoice promise).
- Shipping cost varies by destination — quote per order, do not assume the flat CA case rate.

## 6. Payment

- New out-of-state customers: **payment before ship** (existing rule for new accounts).
- Existing customers: normal terms.

## 7. Records

- Mark out-of-state accounts with ship-to state; log tax treatment (taxable / non-nexus / exempt).
- File customer resale certificates in the CRM, linked to the account (SOP-005).

---

*Created: 2026-12-07 · Status: DRAFT for Captain approval*
