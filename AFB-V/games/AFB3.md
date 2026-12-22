# AFB-III — the league

`AFB3.html` — same field, same rules, same eleven agent brains as AFB-II. What changed is the
season, and the honesty of what each man learns.

## The season

AFB-II ended in an eight-club bracket drawn at random. That is a tournament, not a season.
AFB-III plays the league:

- **32 clubs**, real conferences and divisions.
- **16 games each** — six in the division, four against a rotating same-conference division,
  four cross-conference, two by rank. **256 games over 18 weeks**, and every club plays exactly
  sixteen: the audit reports `games/club 16-16` for any seed.
- **Standings** with the real tiebreak order: win percentage, division record, conference
  record, then point differential.
- **Seven seeds a conference**, one bye, reseeded every round:
  `WILDCARD:6 · DIVISIONAL:4 · CONFERENCE:2 · SUPER BOWL:1`.
- **A Super Bowl champion**, every time.

Open it with `L`, or `AFB3.html?league=1&sim=1` to have a whole season played before the screen
paints. A season simulates in **~90 ms**; the same run with the playoffs played by the engine
itself is `&real=1`.

Two ways a game gets played: a **quick** scoreline from a per-season ratings model for the
regular season (256 of them), and the **real engine** for the playoffs. Ratings are seeded, not
claimed as knowledge of the 2025 NFL — a new season reshuffles them.

## What a man learns

`review()` used to give every man on a side the same lesson from the team's result, so after a
hundred plays all eleven had drifted together and the "eleven minds" were one mind with noise.

Now each man is marked on **his own play**: how close he was to the ball when it died, and what
it cost. The man who made the tackle learns; the corner on the far side who was never tested
does not. The slow drift toward his seeded baseline keeps a long game from ratcheting everyone
to the end stops by the fourth quarter.

## Audit, on the screen

`&audit=1` prints what the season actually did:

```
32 clubs · 18 weeks · 256 games · games/club 16-16 · wins 256 losses 256
WILDCARD:6 · DIVISIONAL:4 · CONFERENCE:2 · SUPER BOWL:1 · champion Houston Texans
```

Verified on seeds 7, 21, 42 and 99: the same counts every time, a different champion.

## The blocking coordinator — measured, not claimed

Eleven blockers each choosing the nearest rusher is not a scheme: two take one man and somebody
comes free. `planBlocks()` now assigns the line like a line at every snap — each protector gets a
distinct defender by the gap he owns, the back takes whoever is left, and the assignment is obeyed
for the whole play on a run rather than for the first beat.

Proven with `?harness=1&games=3`, which plays real games headless and prints the arithmetic:

| | without the plan (`&noplan=1`) | with the plan |
|---|---:|---:|
| plays | 203 | 188 |
| yards per play | 5.91 | 5.10 |
| plays for a loss | **41.9%** | **33.0%** |
| runs for a loss | **69.2%** | **52.3%** |
| points per game | 47.7 | 39.7 |

The thing it was built to fix moved: losses down nine points overall, seventeen on runs. Yards
per play and points both fell, which is the same fact seen from the other side — no free rusher
means no broken play, and the old numbers were inflated by them.

**The first version of this patch was inert** — `planBlocks` was defined and never called, and the
harness returned identical numbers with and without it, to the digit. That is exactly the kind of
"improvement" a changelog would have claimed. The counter (`assigned 1520`) is what proved the
plan was reaching the field.

## The other three

**Pre-snap penalties.** False start and offside, five yards each, replaying the down. The roll is
weighted by the men involved: a line with low `discipline` jumps early, a front with high
`aggression` jumps the count. Flags never come in bunches — twelve seconds of quiet after one.
Delay of game was already there; now the clock has company.

**Jersey numbers on the chest**, from the same `JERSEY` table the box score uses, so two clubs
whose colours are close are still readable and a club playing itself is still two teams.

**The yards-per-play histogram**, drawn over the field when the game ends: red for the plays
behind the line, green for the ones in front. A four-yard average with a third of the plays
negative is not a four-yard offence, and one number cannot say that.

**Fast-forward and end-state.** `?fast=N` runs N sim steps per frame, `?finish=1` plays the game
out before the first paint, `?clock=N` shortens the quarters. Between them, a whole CPU-vs-CPU
game can be watched or photographed in seconds.

## The goalline bug

Captain: *"sometimes they get close to the endzone and don't go in."* He was right, and it was
measurable: a probe counting plays that ended inside the opponent's five **without** scoring
found **twelve in one game** — the offence was being stopped a body length short, every time.

Two causes, both fixed:

- the goal check read `g.pos` — whoever owned the down — instead of **the carrier's own side**, so
  a return was scored against the wrong end zone;
- the check ran **after** the tackle check in the same frame, so a man stopped on the line was a
  tackle instead of six points. The plane is now tested the moment he is across it.

And the rule itself: **the ball leads the man**, by 0.9 yards (`BALL_LEAD`). A carrier stopped with
the ball across the line has scored. That single constant took the goalline stops from twelve to
zero in the same fixture.

## QL — the agents buy coaching

Each man on the field is an agent with a QL balance earned by working: a tackle 6, a catch 5, a
score 18, a carry 2, playing at all 1. He spends it on coaching in one of four attributes, four
rungs each, dearer as they go — **60 / 140 / 320 / 700**, the same ladder The Book uses.

The engine reads the rungs at formation, so a coached man really is faster: `speed` is multiplied
by `1 + 0.055 × rung`. And the agent chooses by his own play, not at random:

| agent | earned | spent | bought | because |
|---|---:|---:|---|---|
| WR2·away | 184 | 60 | jump 1 | a receiver who never won the ball |
| RB·home | 144 | 60 | tackle 1 | a back who never made a tackle |
| DL1·away | 142 | 60 | stamina 1 | a lineman who faded |
| WR1·away | 130 | 60 | jump 1 | same as the first |

**Press `U`** for the squad, or `?ui=squad`. Balances are kept in `localStorage`, so a squad grows
across games.

## The record, and the self-test

**Replay.** A game *played* records every play as it happens — quarter, clock, team, call, yards, how it ended.
The last twenty games live in `localStorage`; **`H`** (or the Replay button on the league screen)
lists them, `Read it` opens the play-by-play, and `Download CSV` writes it out. `?ui=replay&open=0`
opens the most recent one directly.

**One game a week is played for real.** `Play week` runs the week's opener through the engine — 65
plays, its own histogram, its own record — and simulates the other fifteen on the ratings model. So
a season gives eighteen readable games instead of none, at about ten seconds of engine time each.
The replay list puts played games first; the simulated ones follow, marked `sim`.

A game the **league simulated** is kept too — all 256 of them — but as a score, not a play-by-play,
and it says so when opened. They cannot be replayed because they were never played: the league
runs on a ratings model, and only a single game (or the playoffs with `&real=1`) goes through the
engine.

**Self-test.** `?selftest=1` plays a whole game headless and asserts what must never be true:
something NaN on the field, a down outside 1–4, a clock below zero, a play that never reached the
record, a tally that disagrees with the log, a gain larger than the field, a score that is not a
football score, a finished game with no winner. On screen, not in a console:

```
selftest 10/10 PASS the game reaches a final whistle — 16953 steps · PASS nobody is NaN
· PASS every down is 1 to 4 — worst 4 · PASS the clock never runs below zero — min 0
· PASS the record has a play for every play — 51 recorded / 51 played · PASS the tally counts
what was played — 51 counted · PASS the score is a football score — 28-42 …
```

## Holding and pass interference

The last two flags, so the officiating is not just pre-snap:

- **Pass interference** — a defender within a yard with his hands on the man and not the ball, when
  the ball arrives: spot of the foul, automatic first down.
- **Holding** — on a play that dies in the backfield, one time in seven: ten yards from the previous
  spot and the down replayed.

## The performance work, and what it did not do

`observe()` now makes one pass over the field instead of two filtered arrays, keeps the nearest
opponent from that same pass, and the tackle test and `press()` compare squared distances instead
of taking roots. Thirty-seven `Math.hypot` calls became thirty-five and eighteen sorts became
seventeen.

**Measured: no gain.** Two headless games took 22.8 s before and 23.9 s after — inside the noise of
two different games. The micro-optimisation was the wrong target: at 2,800 sim steps a second for
twenty-two men, the cost is somewhere else, most likely `resolveBodies` (231 pairs a tick) and the
allocation the agent loop still does per decision. Profiling is the next step, not more guessing —
this is exactly the trap the blocking coordinator taught, in the other direction.

## Three bugs the eye found

**The ball jumped the length of the field.** `turnover()` converted the spot to yards-from-own-goal
and stored it as an absolute position, so a turnover at the 40 became the 60 for the other side. The
comment beside it said "the spot on the field does not move" and then moved it. Now it keeps the spot.

**The defence was not covering anyone.** Two faults, one behind the other:

- `orient()` issues a `press` job to every corner and linebacker, and `decide()` **had no case for
  `press`** — so they fell through to the default and chased the ball. The job was declared and never
  implemented.
- even with a press case, coverage was assigned **by role name** (`CB1 → WR1`). Formations put men on
  arbitrary sides: CB1 often lined up twenty-seven yards from WR1. `planCoverage()` now assigns each
  defender the nearest unclaimed receiver **at the snap**, and every receiver gets a man.
  Median distance from a defender to his man: **19.3 → 9.9 yards**.

**The coaches were rolling dice.** `pickOffPlay` picked the situation's pool and then a uniform
random inside it; `pickDefCall` was *uniformly random every down* — MAN, ZONE, BLITZ at 1 in 3,
ignoring down, distance and everything the offence had done. Now each side has a coordinator with
three habits (aggression, discipline, anticipation) and a book of the other side's tendencies:

- the offence throws more when the defence has been loading up against the run;
- the defence calls MAN/BLITZ against a run-heavy offence and ZONE on long downs.

Measured: against an offence that had run 18 of its last 20 plays, the coordinator called
`MAN 105 · ZONE 42 · BLITZ 53` over 200 draws — 79% loading up, not 67% uniform.

## The scoreboard

Captain asked for three things on the header, and all three are in:

- **a gold frame** around each club's name and score, with a bright rule along the top edge so it
  catches the light;
- **a dark backing** behind the lettering and a ribbon of the club's own colour down the outer
  edge, so the two boxes are told apart without reading them;
- **a pennant beside the clock** in the colours of the side in possession, flying toward the end
  zone that side is attacking. The strip already says "CPU BALL" in words; the flag says it in the
  corner of the eye.

## The interception cue

There was no sound for an interception — the ball changed hands in silence while the score got
three rising notes and a cheer. Now the defence gets its own: **three falling notes** (G–F–E, then
down to C) over a soft noise-thud, like a hand going through the grass.

It is the mirror of the scoring cue on purpose: everything that goes up is the offence, everything
that comes down is the defence. A player can tell what happened with the screen turned away.

It fires from `endPlay(g, 'int')`, which every interception path runs through, and goes onto the
same `g.sfx` queue as the rest, so it plays with the play rather than a frame early. `M` mutes it
with everything else.

## A favourite club, a favourite man

QL used to be spent on yourself: the agent who earned it bought a rung for the role he happened to
play that night, and the rung lived in `agents[role·side]` — a bookkeeping key, not a football one.
Nothing an agent did survived the fixture.

Now the rung **belongs to the club**. `clubs[team|role][attribute]` is the store, so two agents who
both love the 49ers' running back are improving the same man, and the improvement is there the next
time that club takes the field, whoever is playing.

After every game each agent spends in the locker room:

1. his **favourite club**, or failing that the one he played for tonight;
2. a **man** in it — his favourite role, or the role he played;
3. the attribute his own night said he lacked: a receiver who never won the ball buys **jump**, a
   back who never made a tackle buys **tackle**, a man who faded buys **stamina**, a man who carried
   buys **speed**.

The Squad screen shows the favourites and every club being coached, and has a **spend on a club**
row — choose the agent who pays, the club, the man and the attribute, and the rung lands on that
club. `buyFor()` refuses when the purse is short and says how short.

**Speed is wired to the field** (×`1 + 0.055 × rung` at formation, verified ×1.110 after two rungs).
Tackle, jump and stamina are recorded and shown, but the physics does not read them yet — they are
traits in this game, not attributes, and connecting them is the next piece of work rather than a
thing I will claim now.

## All four attributes reach the field

Coaching used to move speed only. Now every rung an agent can buy changes the game:

| rung | what it does | where |
|---|---|---|
| **speed** | ×`1 + 0.055 × rung` at formation | `formation()` |
| **tackle** | widens the reach of a hit by 9% a rung | `tackleReach()` |
| **jump** | lifts a man 10% higher off the ground | `jumpLift()` |
| **stamina** | 4% more speed a rung, held all play | `staminaEdge()` |

Asserted in the selftest: `tackle 1.05→1.14 · jump 8.50→9.35 · stamina ×1.040` after one rung each.

## The Madden layer: a replay

A broadcast does not cut to the extra point without showing you what just happened. The game now
keeps a four-second tape — every man's position copied every other tick into a ring — and on a
**touchdown** or an **interception** it plays the last two seconds back at half speed while the
stadium holds still, with a gold `◉ REPLAY` stamp and the red band across the top.

It runs through `step()` rather than `draw()`: the frames are written back into the players and the
ball before the normal draw, so the replay cannot drift out of step with the camera, the field or the
HUD — it is the same picture, from an older tick.

`?replay=1` forces one for a photograph.

## The men have names

Every club now fields its own twenty-two with names and numbers, derived from the club's own name so
a man is the same man in week one and in the Super Bowl, and two clubs never field the same eleven.
`Roster.forClub(club)` builds it; jersey numbers follow position (a quarterback never wears 90), and
twenty-seven numbers are guaranteed distinct inside a club.

The agents are people too. Sixty-four of them, named once, and an agent who coaches a club's player
**puts his own name on him** - `QL.claim` writes it into the book beside the rungs, so the shirt keeps
it all season.

**The names live in the record, not on the field.** At four pixels a letter they are unreadable on a
diagram of a field, so every play in the play-by-play carries `man` and `num`, the roster is
inspectable, and the picture stays clean.

## Nobody coaches during a match

The book shuts at the kick-off and opens at the final whistle. `buyFor` refuses with a reason, and
because the kit is built once per game, anything bought after the whistle shows up in the **next**
match - a rung bought mid-drive cannot juice a man between snaps.

Asserted: the buy is refused during play, accepted after it, and the four rungs reach the field
(`tackle 1.05→1.14 · jump 8.50→9.35 · stamina ×1.040 · speed ×1.110 after two`).

## The Madden layer, complete

Three pieces, all of them facts the engine already had:

1. **The banner.** At the whistle a card slides in under the scoreboard: the call in gold, the result
   beneath it, a bar of the scoring club's colour down the edge. It leaves on its own after 2.8 s.
2. **The camera.** During a replay the world is pushed in on the ball, up to 16% over the two seconds
   of tape. It is a draw-time transform applied around the ball, so the scoreboard, banner and stamp
   stay outside it and never swim — nothing the simulation knows about changes because the camera
   moved.
3. **The booth.** A line per play, written from what happened: `Picked off. He read it all the way.`
   / `Through the gap for 11.` / `That is a loss of 4. They were waiting for it.` Short, because a
   colour man who will not stop talking is a reason to mute the television.

The replay also gets letterbox bars above and below the picture, so tape reads as tape.

## The clock, the ball, and the posts

**No time comes off between plays.** The huddle used to cost five seconds a snap, and with the men
walking back to the line that was most of a quarter spent watching a clock whose reason nobody could
see. The clock now runs only while the ball is alive.

**Quarter length is a choice**, in the menu's Rules row:

| option | quarters | two-point | OT |
|---|---|---|---|
| 1980 | 15:00 | no | 90 s |
| Modern | 15:00 | yes | 10:00 |
| Short | 5:00 | yes | 10:00 |
| Drill | 2:00 | yes | 10:00 |

The clock is compressed while the ball is alive at a rate set *from* the quarter length
(`QUARTER_SECONDS / 90`), so a 2-minute drill and a 15-minute quarter both play out in about a minute
and a half. `?q=1980|modern|5|2`, or `?clock=N` in seconds.

**The men are a little smaller** — 0.86 × 1.24 of the field scale instead of 1.05 × 1.5. Eleven a side
at full size made the line one black mass with the ball lost inside it.

**The ball is a bullet.** A thrown pass carries a tracer: the last eighteen frames of the ball's own
screen position, drawn as a thinning streak that cools from white-hot to orange, with a corona at the
head. It is the flight's real path, not an effect painted near it. A dart leaves a short streak, a
bomb a long one. Asserted in the selftest: 12 segments, 11 of 11 frames moved.

**Uprights at both ends.** Drawn with the small lateral skew the field already uses for depth —
dead flat on the goal line the two posts projected onto the same vertical and vanished into the
line. And the kick now travels to the goal it was aimed at: it used to fly at x = 100 whatever end it
was kicked from, so a kick at the left-hand posts sailed off the wrong side of the field.

## The field goal that could never be good

The uprights were drawn, the kick flew at them, and **no kick had ever gone through**: `FIELD` had no
`goalW`, so the test was `Math.abs(aim) < undefined / 2`, which is always false. The posts' width was
never in the geometry at all. It is now `goalW: 6.17` (18.5 feet), and the selftest kicks sixty times
from 55 yards and requires some to go through and some to miss — 52 of 60, which is about right for
that distance.

Caught by a note from another AI the Captain brought back from the library, which is a good reason to
read suggestions rather than apply them: its `swapEnds` patch would have moved the ball to the wrong
half of the field in this engine, because the spot is stored in the attacking side's own frame.

## Still to come

The other approved improvements are not in this build yet, and won't be claimed until they are:

- **touch controls** — two matches for `touchstart`; the game is keyboard-only
- **performance**: 37 `Math.hypot` calls and 18 `sort()`s per frame are untouched; squared
  distances and a single-pass nearest would cut real work at 11 brains × 60 Hz
- the QL ledger is local. The **player-shop on :8903** (The Book, `Stats.html`) is the shared
  ledger the other games use; wiring AFB-III to it would make one balance across the cabinet.
