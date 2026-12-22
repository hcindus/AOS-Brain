# AFB-V — NFL Player Dataset

**Compiled by:** Beets (read-only research agent)
**Date:** 2026-12-22
**Season:** 2025 NFL regular season (most recent *completed* season as of compile date)

## Deliverables

- `players.json` — array of **817** real NFL players (24–26 per club, all 32 clubs).
- `scrape.py` / `rebuild.py` — the (re-runnable) scraper + roster-balancer.
- `checkpoint.jsonl` — full raw scrape (2,603 athletes incl. practice squad / IR).

## Source

**ESPN core API** (`https://sports.core.api.espn.com/v2/…`), public, no auth/login, no paywall.

- Team list + metadata: `…/leagues/nfl/seasons/2025/teams`
- Roster (per club): `…/leagues/nfl/seasons/2025/teams/{id}/athletes`
- Player identity (name, position, jersey #): `…/leagues/nfl/seasons/2025/athletes/{id}`
- Stat line: `…/leagues/nfl/seasons/2025/types/2/athletes/{id}/statistics`  (`types/2` = regular season)

All numbers come from ESPN's own published 2025 stat categories. No values were
invented; any field ESPN did not publish for a player is `null`.

## Data shape

```json
{ "name": "Patrick Mahomes", "team": "KC", "pos": "QB", "num": 15,
  "stats": {
    "pass_yards": 3587, "pass_td": 22, "rush_yards": 422,
    "rec_yards": -10, "rec_td": 0, "tackles": 1, "sacks": 0, "ints": 0,
    "games_played": 14
  } }
```

### Position normalisation

ESPN's fine-grained positions are collapsed to 9 fantasy groups plus specialists:

| ESPN | Output `pos` |
|------|--------------|
| QB | QB |
| RB / FB / HB | RB |
| WR | WR |
| TE | TE |
| OT / OG / G / C / T | OL |
| DE / DT / NT | DL |
| OLB / ILB / LB / MLB | LB |
| CB | CB |
| S / FS / SS | S |
| PK | K |
| P | P |
| LS | LS |

### Stat field mapping (ESPN category → stat)

| field | ESPN category | ESPN stat name |
|-------|---------------|----------------|
| `pass_yards` | passing | `passingYards` |
| `pass_td` | passing | `passingTouchdowns` |
| `rush_yards` | rushing | `rushingYards` |
| `rec_yards` | receiving | `receivingYards` |
| `rec_td` | receiving | `receivingTouchdowns` |
| `tackles` | defensive | `totalTackles` |
| `sacks` | defensive | `sacks` |
| `ints` | defensiveInterceptions | `interceptions` |
| `games_played` | general | `gamesPlayed` |

## Coverage (by position)

| pos | count | pos | count |
|-----|-------|-----|-------|
| OL | 160 | LB | 64 |
| DL | 96 | CB | 64 |
| WR | 95 | S | 64 |
| RB | 94 | TE | 63 |
| QB | 59 | K | 29 |
| P | 29 | | |

## Known gaps / caveats

1. **Kicking & punting stats not captured.** The requested 8-field stat block is
   offensive/defensive only. Kickers (K) and punters (P) are present with
   `games_played` but their `pass_/rush_/rec_/tackles/sacks/ints` fields are `null`
   (or occasional small tackle counts) — their real value (FGM/FGA, XP, punt yards)
   is **not** in the JSON. Available in the source if needed later.
2. **3 clubs lack a K and 3 lack a P** in the "actually played in 2025" set (a few
   teams cycled kickers/punters or listed them under practice-squad status). Not a
   blocker for fantasy scoring, but flag if the game requires a K/P on every roster.
3. **Practice-squad / non-contributor players excluded.** 758 of 2,603 scraped
   athletes had "No stats found" for 2025 (never saw the field) and are omitted.
   The final set is players who recorded ≥1 game in 2025.
4. **`games_played` can exceed 17** (2 players show 18): legitimately traded players
   who appear for two clubs across different bye weeks (e.g. Dre'Mont Jones → NE,
   Rashid Shaheed → SEA). Real ESPN values, not errors.
5. **Negative yardage values are real** (e.g. Mahomes `rec_yards` −10 from a
   backward-pass/lateral, punter Braden Mann `rush_yards` −34). Kept as-is.
6. **2025 in-season transactions reflected.** Rosters show 2025 opening-day + moves
   (e.g. Myles Garrett on LAR, Justin Tucker on KC, A.J. Brown on NE). These are the
   2025 club assignments, not necessarily 2026.

## Re-running

```bash
cd AFB-V/nfl
python3 scrape.py   # full scrape (checkpoint.jsonl)
python3 rebuild.py  # re-balance checkpoint -> players.json
```

`rebuild.py` re-selects the ~25-per-club "notable" set from `checkpoint.jsonl`
using per-position quotas (2 QB, 3 RB, 3 WR, 2 TE, 5 OL, 3 DL, 2 LB, 2 CB, 2 S, 1 K, 1 P),
sorted within each position by games played (starters first).
