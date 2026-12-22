# Beets Task — NFL Roster + Ratings Scrape

**Assigned to:** Beets
**From:** Miles, on Captain's directive (2026-12-22)
**Purpose:** Real-player dataset for the fantasy-football build of AFB-IV.

## Assignment (from Captain)
"Import [players] from news and games." — scrape real NFL player data so the game rosters
real players with real stats instead of our agent names.

## Scope (Beets-style — read-only, verified, no fluff)

1. **The 32 NFL clubs** — we already hold team names + colours; confirm nothing is stale.
2. **Current rosters** — for each club, the notable players by position:
   - name, position (QB/RB/WR/TE/OL/DL/LB/CB/S), jersey number.
   - Priority: the ~22 players who would actually see the field (starters + key depth),
     not 53-deep. Target ≈ 700–800 players total.
3. **Per-player stat line** from the most recent completed season (and/or 2026 in-season):
   - passing: completions / attempts / yards / TDs / INTs (QBs)
   - rushing: carries / yards / TDs / fumbles (RBs, and rushing QBs)
   - receiving: receptions / yards / TDs (WR/TE/RB)
   - defence: tackles / sacks / INTs / passes defended (DL/LB/CB/S)
   - kicking: FGM / FGA / XP (K), punt yards (P) — if cheap to include.
4. **Source discipline** — cite where each number came from (a stat site, team page, a
   box-score aggregator). Prefer one canonical source per stat; mark anything unverified.
5. **No invented numbers.** A player with no discoverable stat line is listed with
   `stats: null`, not a guess.

## Output

- `AFB-V/nfl/players.json` — one array, one object per player:
  ```json
  { "name": "...", "team": "KC", "pos": "QB", "num": 15,
    "stats": { "pass_yards": 0, "pass_td": 0, "rush_yards": 0, ... } }
  ```
- `AFB-V/nfl/README.md` — the source list, the coverage gaps, and what is unverified.

## Non-goals

- Do NOT model injuries, contracts, or fantasy points — names + positions + one stat line
  is the whole ask.
- Do NOT scrape anything behind a login/paywall. Public pages only.
