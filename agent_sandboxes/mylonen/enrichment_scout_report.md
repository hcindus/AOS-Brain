# Lead Enrichment — Scout Operations Report

**Prepared for:** Agent Mylonen
**Date:** 2026-12-12
**Grounded in:** `/root/.openclaw/workspace/DepotChaos/` and `/root/.openclaw/workspace/aocros/performance_supply_depot/leads/`

---

## 0. The actual gap (from the DB)

`DepotChaos/depot_chaos.db` → `vendors` table, **41,169 rows**:

| Field | Missing | Pct |
|-------|---------|-----|
| phone | 39,392 | ~96% |
| email | 40,353 | ~98% |

`data_class` split: `real` = 2,191 rows, `unknown` = 38,978 rows. The 2,191 `real` rows are the priority enrichment target; the `unknown` pool is mostly junk/dupes.

---

## 1. Data sources already wired

| Source | File | Status | Notes |
|--------|------|--------|-------|
| **Yelp Fusion** | `DepotChaos/yelp_enrichment.py` | ✅ wired, key **hardcoded** | Real key baked into source. Caches to `yelp_cache.json` (2.2 MB). Fills phone/address/city/state/zip/rating. |
| **Yelp Fusion (env)** | `scripts/enrich_depotchaos_real_contacts.py` | ⚠️ key from env, **not set** | Same Yelp call but reads `YELP_API_KEY` from env — currently no-op. |
| **Google Places** | `scripts/enrich_depotchaos_real_contacts.py` | ⚠️ key from env, **not set** | Text-search + place-details (phone/website/address). Needs `GOOGLE_PLACES_API_KEY`. |
| **DDG free web scraper** | `DepotChaos/cheap_enrich.py` | ✅ working, **no key** | `ddgs` search → find own website (skip-list of directory hosts) → scrape contact pages → extract email/phone. This is the *only* currently-running free path. |
| **Auto daemon** | `DepotChaos/auto_enrichment_daemon.py` | ⚠️ stub | Loops calling Yelp, but its `update_record` writes a `website` column that doesn't exist in the schema. |
| **Full pipeline (stubs)** | `aocros/.../leads/enrich_leads.py` | ⚠️ key-gated, **none configured** | Hunter.io, Clearbit, **Brave Search**, Serper all coded but every key is empty → all silently no-op. Reads Excel county files. |
| **CA SOS scraper** | `scripts/ca_sos_scraper.js` + `aocros/.../enrichment/ca_sos_scraper*.js` | ❌ **MOCK** | `generateCALeads()` produces *random fake* leads, not real SOS data. State-registry wiring is currently fake. |

**Key takeaway:** a lot of plumbing exists, but only Yelp (hardcoded key) + DDG free scraper are actually producing data. Brave/Serper/Hunter/Clearbit are dead code waiting on keys.

---

## 2. New low-cost enrichment sources (recommended)

### A. Brave Search API — top pick (already stubbed)
- **Provides:** Web results (title/url/description) via `/res/v1/web/search`, AND a **Local search endpoint** `/res/v1/local/search` (accepts `X-Loc-Lat`/`X-Loc-Lon` or `X-Loc-City`) that returns structured business fields: **phone, address, rating, hours, website, categories** — ideal for POS lead lookup.
- **Cost:** Free tier ~2,000 queries/mo; then ~$3 per 1,000 web queries (Local queries counted separately/cheaper). The old "data_holes_analysis.md" figure of $0.01/query is outdated.
- **Effort:** Low — `enrich_leads.py` already has `enrich_with_brave()` written; just add the key + a Local-search variant.

### B. OpenCorporates API
- **Provides:** Registered legal entity data — company name, status, officers/directors, registered address, filing history, jurisdiction. Good for confirming a business is real and finding a legal contact/address.
- **Cost:** Free for light use (rate-limited anonymous); paid API plans for volume. No key needed for low-volume probing.
- **Effort:** Low — plain REST JSON (`api.opencorporates.com/v0.6/companies/search?q=...`). Host already reaches it (returned HTTP 400 on a probe, i.e. egress is open, just needs a valid query).

### C. Serper.dev (Google Search API)
- **Provides:** Google organic results + Knowledge Graph (often has phone/website/title). Good fallback when Brave misses.
- **Cost:** ~2,500 free credits, then ~$0.30/1,000 searches.
- **Effort:** Low — `enrich_with_serper()` already written in `enrich_leads.py`.

### D. OpenStreetMap / Nominatim (free, no key)
- **Provides:** Free geocoding + POI records; many POIs carry phone/website tags.
- **Cost:** $0 (rate-limited, ~1 req/sec, cache aggressively).
- **Effort:** Medium — needs a small new module; lower phone coverage than Yelp/Brave Local, but genuinely free and unlimited-ish.

### E. Real state SOS registries (fix the mock)
- **Provides:** New business filings → fresh leads (name, entity number, registered agent, filing date, status). CA `bizfileonline.sos.ca.gov`, OR `bizsearch.oregon.gov`, WA `ccfs.sos.wa.gov`.
- **Cost:** $0 (official), but **effort is High** — JS-rendered/CAPTCHA sites; the current `ca_sos_scraper.js` is fake and must be replaced with a real fetch (or proxied via OpenCorporates which aggregates state filings).

**Deprecation flag:** Clearbit's free company/enrich endpoints have been folded into HubSpot and are no longer self-serve — leave that stub dormant. Hunter.io free tier (25 searches/mo) is too small to matter at 40k-row scale.

---

## 3. Brave Search API — business lookup + gateway unblocking

**What Brave gives for business lookup:**
- `GET https://api.search.brave.com/res/v1/web/search?q=...` → organic results to mine emails/phones from snippets (already coded).
- `GET https://api.search.brave.com/res/v1/local/search` with a location header → **structured** business record (phone, address, rating, hours, website) — this is the money shot for filling `phone`/`address` and should be added.

**Auth:** header `X-Subscription-Token: <BRAVE_API_KEY>` (and `Accept: application/json`). Key from https://brave.com/search/api/ (free tier).

**What "gateway unblocking" actually requires (verified):**

1. **Network egress is NOT the blocker.** I probed from the host: `api.search.brave.com` returned HTTP 422 and `api.opencorporates.com` returned HTTP 400 — both *reachable* (422/400 = "bad/missing query or token", not a firewall/timeout). So no firewall/allowlist change is needed.
2. **The real blockers are config, not network:**
   - `/root/.openclaw/openclaw.json` → `tools.web.search.enabled: false` (the built-in OpenClaw web-search tool is off).
   - No `BRAVE_API_KEY` (or SERPER/HUNTER/CLEARBIT/YELP/GOOGLE_PLACES) is set in the environment — `env | grep -i brave` returns nothing.

**To unblock:** set `BRAVE_API_KEY` in the environment (and in `leads/.env` per the existing `.env.example`), then either (a) flip `tools.web.search.enabled` to `true` in `openclaw.json` and restart the gateway for the *built-in* search tool, or (b) — simpler and already-coded — just run the enrichment scripts directly on the host, which already have egress. The scripts don't need the gateway at all.

---

## 4. Next 3 actions

1. **Provision a Brave Search API key** (free tier 2,000/mo), drop it into `BRAVE_API_KEY` env + `leads/.env`, and extend `enrich_leads.py` (or `cheap_enrich.py`) with a `/res/v1/local/search` branch so it pulls **structured phone/address**, not just snippet-scraped emails. Enable `tools.web.search.enabled: true` + restart gateway only if the built-in search tool is wanted; otherwise skip it.

2. **Pilot on the 2,191 `data_class='real'` rows** (not the 38,978 `unknown`): run Yelp + Brave-Local + DDG scraper against a 100-row sample, measure email/phone fill-rate vs. the current ~96–98% gap, and decide whether Brave-Local alone is worth wiring to the `vendors` table.

3. **Replace the mock CA SOS scraper** with a real source (OpenCorporates API for CA filings, or a proper bizfile scraper) so new-lead intake stops fabricating records, and consolidate the three overlapping enrichment scripts (`enrich_depotchaos_real_contacts.py`, `cheap_enrich.py`, `yelp_enrichment.py`) into one pipeline with a shared cache and correct `vendors` schema columns (`website` column doesn't exist — store site in `notes`).
