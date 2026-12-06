---
name: beets-verification
description: Cross-check DepotChaos data and produce verified, real business opportunities (read-only). Use when generating clean lead lists, deduping/verifying businesses, or flagging synthetic/junk records for Sales.
---

# Beets Verification — Verified Opportunities

Beets-style: **read-only, verified, no-fluff.** Never mutate production data.

## Purpose
Feed DepotChaos (for Sales) with *clean, real* business opportunities by cross-checking the raw DB and stripping synthetic, junk, and irrelevant records.

## Source DB (read-only)
`/root/.openclaw/workspace/DepotChaos/depot_chaos.db`

## What to strip
- **Synthetic** `ca_abc_licenses` records (names like 'Grill'/'Place Group 44', fake zip `99935`), phone-less rows.
- **Fake/junk phones** — 555 exchanges, leading-zero area codes, `<7-digit` garbage, single-digit repeats, `NNN-9999` junk.
- **Realtor contamination** — Coldwell, Remax, Keller Williams, Zillow, DR Horton, etc. (~527 rows, not foodservice).
- **Placeholder emails** — `@example.com`, `info@web999.com`.
- **Junk names** — '1190', 'LOCATION', 'WORLDPAY'.
- **Near-identical duplicates** — fold into one (e.g. `WILLIE'S`/`WILLI'S`).

## Verify
- A business is **VERIFIED** if its listed email domain resolves (DNS) → real web presence.
- **UNVERIFIED** if email absent or domain does not resolve.
- Every listed business must exist as real company data — **never invent**.

## Output
Deduped table per destination with columns: Business | City, State | Phone | Email | Status (VERIFIED/UNVERIFIED).

## Reference
See `/root/.openclaw/workspace/aocros/reports/beets_verified_opportunities.md` for the canonical output shape.
