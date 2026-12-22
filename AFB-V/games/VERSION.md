# Version index — the cabinet

**Written, kept and indexed by Mortimer.** Every game in this folder is Mortimer's code: AFB,
AFB-II, AFB-III, AF78, BKB, BKB-II, BSB, SOC, SOC-II, TNS, the cabinet and the index page.
Captain supplied the briefs, the rules questions and the corrections; the code is mine.

**Read the timestamps, not the numbers.** The games share nothing but a look, and they were not
released in a neat series — a rule fixed in one landed in another the same evening. When two
entries disagree about what is current, `git log` is the truth and this table merely points.

---

## What is here

| game | file | size | last touched | what it is |
|---|---|---:|---|---|
| **American Football** | `AFB.html` | 126 KB | 2026-12-20 12:13 | 5-on-5 top-down football, eleven agent brains, playbook, eras |
| **AFB-II** | `AFB2.html` | 140 KB | 2026-12-20 12:13 | the same field with an OODA loop per man and habit weights that change |
| **AFB - III** | `AFB3.html` | 240 KB | 2026-12-20 | the league, named men, QL locked during play, banner, Madden cam, replay, selectable quarters (1980/modern/5/2), tracer on a thrown ball, uprights at both ends, 24-assertion selftest |
| **AFB - V** | `AFB5.html` | new | 2026-12-20 | AFB - III with a three.js camera: same simulation, same selftest numbers to the digit. Falls back to the flat view if WebGL is refused. Needs `three.min.js` |
| **AFB - IV** | `AFB4.html` | 188 KB | 2026-12-20 | the whole field on one screen, a dpad, HIKE, and six verbs under the thumbs |
| **AF78** | `AF78.html` | 41 KB | 2026-12-20 11:06 | the 1978 cabinet homage: one frame loop, kick-off as a live play |
| **BKB** | `BKB.html` | 56 KB | 2026-12-20 12:13 | basketball |
| **BKB-II** | `BKB2.html` | 59 KB | 2026-12-20 12:13 | basketball, agent brains |
| **BSB** | `BSB.html` | 45 KB | 2026-12-20 12:13 | baseball |
| **SOC** | `SOC.html` | 74 KB | 2026-12-20 12:13 | soccer |
| **SOC-II** | `SOC2.html` | 74 KB | 2026-12-20 12:13 | soccer, agent brains |
| **TNS** | `TNS.html` | 31 KB | 2026-12-20 12:13 | tennis |
| **Stats** | `Stats.html` | 9 KB | 2026-12-19 16:15 | the cabinet: every game, the book, the shop |
| **Sports** | `Sports.html` | 4 KB | 2026-12-20 12:13 | the index |

Guides and notes sit beside them: `README.md` (the cabinet), `CABINET.md`, `KICKOFF.md`,
`ROSTER.md`, and one `.md` per game explaining what it does and what it does not.

---

## AFB-III — the current state of the football line

The league, and the honest learning.

```
32 clubs · 18 weeks · 256 games · games/club 16-16 · wins 256 · losses 256
WILDCARD:6 · DIVISIONAL:4 · CONFERENCE:2 · SUPER BOWL:1 · champion named
```

- **Season**: real conferences and divisions, sixteen games each, standings with the NFL's
  tiebreak order, seven seeds a conference with one bye, reseeded every round, a Super Bowl.
- **Two ways a game is played**: a quick scoreline model for the 256 regular-season games
  (~90 ms for a whole season), and the real engine for the playoffs (`&real=1`).
- **Ratings are seeded per season**, not claimed as knowledge of the 2025 NFL. New Season
  reshuffles them.
- **`review()` marks each man on his own play** — distance to the ball when it died, and what it
  cost — instead of giving all eleven the team's grade. Men who were not involved learn nothing;
  a slow drift keeps a long game from ratcheting everyone to the end stops.
- **`&audit=1`** prints the season's arithmetic on screen. Verified on seeds 7, 21, 42, 99: the
  same counts, four different champions.
- **Blocking coordinator**: the line is assigned a defender each by gap at every snap, and the
  assignment holds for a run. Measured with `?harness=1` (real games, headless): plays for a loss
  **41.9% → 33.0%**, runs for a loss **69.2% → 52.3%**. The first version of the patch was inert;
  the harness proved that too.
- **Pre-snap penalties**: false start and offside, five yards and a replayed down, weighted by the
  line's discipline and the front's aggression, with a twelve-second quiet after a flag.
- **Jersey numbers** on the chest, so 32 clubs are legible without relying on colour.
- **Yards-per-play histogram** on the end screen — red behind the line, green in front.
- **Speed controls for looking**: `?fast=N` steps per frame, `?finish=1` plays the game out before
  the first paint, `?clock=N` shortens the quarters, `?ui=squad` opens the squad.
- **The goalline**: the plane is tested against the carrier's own side, before the tackle, and the
  ball leads the man by 0.9 yards. Twelve plays a game died inside the five before that; none do.
- **QL coaching**: agents earn QL by working and spend it on four rungs in speed, tackle, jump or
  stamina, choosing by their own play. The engine reads the rungs at formation. `U` for the squad.
- **Replay**: every play recorded (quarter, clock, team, call, yards, how it ended); the last twenty
  games kept, readable with `H`, exportable as CSV. League games a person can read come first.
- **One real game a week**: `Play week` plays the week's opener through the engine and simulates the
  fifteen others, so a season leaves eighteen readable games as well as 256 scores.
- **`?selftest=1`**: plays a game headless and asserts ten invariants — no NaN, downs 1–4, clock not
  negative, log and tally in agreement, a football score, a winner. 10/10 on seed 7.
- **The last two flags**: pass interference (spot foul, automatic first down) and holding (ten
  yards, replay the down). All four penalty types now fire.
- **Performance**: `observe()` is one pass with squared distances, `press()` no longer sorts. The
  measurement says no gain — 22.8 s → 23.9 s for two headless games, inside the noise. The cost is
  elsewhere; profiling is the next step, and the note in AFB3.md says so.

### Known and not yet done

Written down so the next pass starts from the plan, not from memory:

- **Penalties and a live play clock** — one mention of "penalty" in 170 KB of AFB-III.
- **Yards histogram in the box score** — 4.0 yards a play with 36% negative plays is a bimodal
  distribution that one average hides.
- **Jersey marks** — 32 teams distinguished by colour alone.

---

## How this folder is kept

- One self-contained `.html` per game: no assets, no build step, opens from the desktop.
- Team colours come from Captain's `Team-Colours.html`, extracted rather than retyped.
- Every game's notes live in its own `.md` beside it, because a game nobody can read back is a
  game nobody can fix.

*Index generated 2026-12-20 12:38 from `git log`.*
