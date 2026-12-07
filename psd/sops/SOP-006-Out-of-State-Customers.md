# SOP-006 — Out-of-State Customer Policy

**KPI:** Every out-of-state order ships with correct destination tax, valid resale docs (where tax-exempt), and confirmed shipping — zero tax under/over-collection.

**Owner:** Miles (Sales) · **Related:** SOP-005 (Resale Certificate Management), SOP-002 (Quote Generation)

---

## 1. Scope

"Out-of-state" = any customer whose **ship-to** address is outside California (PSD's home/nexus state). Applies to orders received via SMS, phone, or email.

## 2. Tax — the rule (in-state vs out-of-state)

- **Out-of-state customers are NOT charged sales tax.** Period. We have nexus in **California only**, so we only collect/remit CA tax.
- **In-state (CA):** charge the CA rate. **Out-of-state (any other state):** $0 tax. The customer self-reports use tax to their own state.
- This is **channel-independent** — a TN customer is tax-exempt whether they order online, by phone, email, or SMS.
- The only thing that changes this: if our *remote sales volume* into a state crosses economic-nexus thresholds (~$100k / 200 transactions/yr), we must register there and start collecting. That's a volume trigger, not a channel rule.

### 2.1 Use vs. resale (distinct cases)

- **Buying for USE** (e.g. toilet paper they'll consume): normal taxable retail sale. No resale cert applies. Tax outcome = the rule above (CA taxable, out-of-state $0).
- **Buying for RESALE** (reseller): customer supplies a valid resale certificate from *their* state → tax-exempt regardless of state. → SOP-005.

### 2.2 ZIP verification on the desk

- The desk resolves the order's state from the `state` field, **falling back to ZIP** (`state_for_zip`) when state is missing.
- CA ZIP range **90001–96162** → in-state (taxable). Anything else → out-of-state ($0).
- If state is missing *and* ZIP is missing/unknown → default **$0** (never over-collect).
- Implemented in `order_processor.apply_state_tax()` / `resolve_tax_rate()` / `state_from_order()`.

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
