# Beets Task — Enrich Existing DepotChaos Accounts + Verification Method

**Assigned:** Captain, 2026-12-06
**Scope:** Read-only enrichment + a verification method to guarantee real data.

## Goal
Go through existing DepotChaos records and **complete missing information** for accounts in our DB, so existing data gets enriched (not just new leads). **Also review INCOMING records** (new DataDepot licenses/leads as they arrive) — verify + clean them the same way, not just existing accounts.

## Tasks
1. **Enrichment** — for each account with missing fields, attempt to fill: business name, email, phone, street/city/state/zip, owner/contact. Use reverse-lookup (`beets-reverse-lookup`), search/enrich (`beets-search`), and the scrapers.
2. **Verification method** — build + apply a check that data is *real*: DNS-resolving email domain, valid phone format (no 555/leading-zero junk), real address geocode (US Census geocoder), no placeholder text.
3. **Entity resolution** — do NOT collapse businesses that merely share a name. Rules:
   - Same name + different city/state → **distinct records** (different people/owners).
   - Same name + same brand but different location/owner → **franchise**: keep separate, tag as franchise.
   - Only merge when name + address + owner all match.

## Output
- Enriched records (via the controlled ingest path — Beets stays read-only on the DB).
- A verification report: how many records enriched, how many flagged as fake/junk, how many disambiguated (franchise/same-name-different-location).
- No fluff, no invention — every fill must be traceable to a source.
