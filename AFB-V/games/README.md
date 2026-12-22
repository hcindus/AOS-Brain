# AFB — American Football

An homage to the 1978 arcade cabinet that put football on a screen you could stand at. The
game, the code and the name are ours: **AFB**.

`AFB.html` — one self-contained file, no assets, no build step. Open it from the
desktop and it plays.

```
file:///home/myl0n/Desktop/afb/AFB.html
```

Team data comes from Captain's own `Team-Colours.html`: the 32 NFL teams with their real primary
and secondary colours, extracted programmatically rather than typed. The picker only ever offers
**football** teams — a basketball club cannot line up here, by construction.

## Modes

* **1 player vs CPU** — you control your team on both sides of the ball.
* **2 players, this keyboard** — P1 arrows, P2 WASD.
* **CPU vs CPU — watch** — no input at all; both sides run their own AI. Also the cleanest test
  that the AI can play a whole game unaided.

## Playbook

Seven offensive plays and three defensive calls, chosen by situation — third and long is a pass,
short yardage is a dive — so the CPU stops running the same play forever.

| | |
|---|---|
| **Offence** | DIVE · SWEEP · QUICK OUT · SLANT · GO · CROSS · SCREEN |
| **Defence** | MAN · ZONE · BLITZ |

Routes are per man ("go", "post", "cross", "out", "slant", "flat", "sweep", "dive"), and the HUD shows
`CALL: SLANT · DEFENCE: MAN` before every snap.

**As a player:** `1`–`7` call your play, `8` `9` `0` call MAN / ZONE / BLITZ. The CPU calls its own.

Verified across one game: `DIVE 17 · SLANT 14 · SWEEP 8 · GO 8 · QUICK OUT 8 · CROSS 6`, and
`MAN 33 · BLITZ 18 · ZONE 10`.

## Controls

| | move | snap / pass / dive | sprint | 4th down |
|---|---|---|---|---|
| P1 | arrows | Space | Shift | **K** field goal · **B** punt |
| P2 | W A S D | F | G | same keys on their turn |

`P` pause · `M` mute · `?auto=1&home=12&away=29&era=modern` skips the menu (demos, screenshots).

## What is in the game (v0.1)

- 5-on-5, top-down, camera follows the ball, sprites scaled to the field.
- **Downs and distance**: four downs, ten yards, turnover on downs.
- **Scoring**: touchdown 6, extra point, field goal by distance (18–62 yd with a real falloff),
  safety 2, overtime.
- **Era toggle**, as asked:
  - *Modern* — two-point conversions, 10-minute overtime.
  - *1980* — no two-point conversion (it did not exist until 1994), 15-minute overtime.
- **Blocking**: the centre engages the nearest rusher and slows him. Without it the defensive line
  reached the quarterback on every snap and the game could not be played.
- **Blood**: a tackle whose closing speed exceeds 7.6 spawns a fading spatter that gravity pulls
  down over about a second. Purely cosmetic, as requested.
- Clock: live plays count 3.2× real time and the huddle costs five more seconds, because a play
  takes two seconds and real football burns its clock between the whistles.

## Tested, not asserted

The simulation is separated from rendering and driven headlessly (`window.FOOTBALL`):

```
ticks 31930 · snaps 241 · phases: presnap, live, dead, xp, kickoff, over
Q4 0:00 · over · winner 0 · non-finite positions 0
```

Bugs this harness caught, each of which would have shipped:

1. **The quarter never ended.** The clock was only checked in the `dead` phase, so a drive ending
   in a score left the game at 0:00 in Q1 forever — 1,346 snaps in one game.
2. **Overtime could not close** — `'OT' >= 4` compares false, so the string quarter never ended.
3. **Touchdowns counted for nothing**: no play, no yards, so the stat line read 56 yards and 180
   points.
4. **Player one was on offence every snap** — control followed the ball, not the team.
5. **The keyboard produced no actions at all.** `readInput()` returned direction and sprint only;
   the `act` field the sim waits for (`snap`/`pass`/`two`) was supplied by the test harness and
   never by a human, so Space did nothing. Captain found this in ten seconds of play. Fixed with an
   edge-triggered action queue — one press, one action, consumed on the next tick.
6. **No punt existed**, so every drive either scored or turned over: 63–56 games.
8. **The CPU never threw a pass.** The AI's throw branch was gated on `!carrier`, but the
   quarterback *is* the carrier while he holds the ball — so that branch was unreachable and the
   machine ran into its own line every snap. CPU-vs-CPU surfaced it as 0–0 with **negative** yards.
9. **Nobody moved but the ball carrier.** Every receiver, back and lineman stood frozen at the
   snap, because their route branch was gated on `!carrier` — and the quarterback *is* the carrier.
   This is the bug Captain reported as "ball snapped and no other player moved".
10. **Then the whole chain behind it**, each exposed by fixing the one before:
   - the defence kept *covering receivers* while the quarterback ran 75 yards, because "pocket"
     never ended when he crossed the line of scrimmage;
   - a non-zero input was normalised to **full speed**, so a pocket shuffle became a sprint that
     could never be tackled and the play never ended;
   - rushers only ever moved *forward* (`x: 1`) and sprinted past the passer to the end zone;
   - two defenders both covered the same receiver, because each picked his nearest rather than
     his assignment.
   With those fixed, yards came entirely after the catch until pursuit gained a closing gear.
16. **The keyboard could wedge itself permanently.** A press was ignored if the key was already
   in a held-set — so a single *missed keyup* (focus moving, a click during the celebration) left
   Space "held" forever and the ball could never be snapped again. Now the browser's own
   `e.repeat` decides, and the held-set is cleared on blur and on tab switch.
18. **After a score the other side has the ball** — mashing Space then looks like a broken game
   when it is simply not your snap. The HUD now says whose ball it is: `YOUR BALL — SPACE TO SNAP`
   or `CPU BALL — DEFEND (SPACE TO DIVE)`.
13. **The quarterback shuffled back and forth and never threw.** He was waiting for a receiver to
   be *wide* open, which never happens against man coverage, so he oscillated on a sine wave until
   the pocket collapsed — exactly what Captain saw in CPU-vs-CPU. He now drops back, sets up, and
   throws **under pressure**: a contested pass beats a sack.
14. **The pocket had one blocker for two rushers.** A blocker that drifted at `0.5·dt` lost
   contact instantly, and the second rusher arrived in 0.75 s — every play died inside a second.
   Protectors now take *distinct* rushers and hold them for the first beat of the play.
15. **Pursuit could not close on the ball carrier**, so every catch was a 60-yard touchdown and
   scores ran to 104–103. A ball carrier now loses a step (×0.88), and the closing gear applies
   only once the ball is actually loose — not to a pass rush inside the pocket.
17. **The keyboard could wedge itself permanently.** — each side defended a wall
   painted for the opposition. Found by sampling pixels rather than by eye.
10. Then, over-corrected: defenders faster than a sprinting back, **0–0 stalemates**, fixed by adding
   blocking rather than by slowing the defence again.

Input is now tested through the page's own handlers, not a harness shortcut:

```
Space          -> live            (snap)
Space again    -> ball in flight  (pass, holder null)
K on 4th, LOS62-> presnap         (55-yard attempt, missed, possession flipped)
B on 4th       -> punt to own 35  (45-yard punt from own 20)
```

Balance, measured in watch mode across seeds: **21–24, 31–13, 21–23** — about 30 plays and 300 yards
a side. That is football.

The build stamp sits in the bottom-right corner (`v0.1.9`). If it does not say that, the browser is
showing a cached copy and no amount of patching will appear.

## Sound

Synthesised at run time — no audio files, no downloads. Square and sine blips for events, filtered
noise for impacts, and a looping crowd bed that swells on a score. `M` mutes.

| game | cues |
|---|---|
| AFB | snap, tackle, big hit, touchdown/field goal fanfare, whistle on the kickoff, quarter buzzer, crowd |
| BKB | swish, rim clank, block, basket fanfare, quarter buzzer, crowd |
| BSB | bat crack, mitt pop, base hit, home run + cheer, strike, ball, innings buzzer, crowd |

The simulation never touches the audio graph: it queues cue names into `g.sfx` and the render loop
plays them, so the game still runs headless and cannot stall on a missing audio device.

## Commentary

Two announcers, in the manner of the booth of that era: a verbose play-by-play man and a folksy
colour man. Lines are drawn above the scoreboard strip and **spoken** with the browser's own speech
synthesis — no recordings, no downloads.

| | |
|---|---|
| **COSELL** | the play-by-play: deeper pitch, measured pace — "He is in! Touchdown, Cardinals!" |
| **MADDEN** | the colour: faster and brighter — "Now here is a guy who knows where the goal line is." |

- `V` turns the voice off and on. Text keeps coming either way.
- Only the significant moments are spoken (scores, turnovers, big hits, home runs, ends of
  periods) and the queue is capped at two lines so the booth never falls behind the action.
- No `speechSynthesis` — a headless browser, a locked-down system — means text only. The game
  never depends on a voice existing.

## Bodies are solid

Every game resolves player-to-player contact: two men cannot occupy the same yard. They push
apart, and **both lose speed while pressed together** — which is what turns the line of scrimmage
into a scrum instead of five men gliding through each other.

| game | body radius | measured closest approach |
|---|---|---|
| AFB | 0.95 yd | 0.94 |
| BKB | 1.7 ft | 1.65 |
| SOC | 0.9 yd | 0.78 |
| BSB | 3.0 ft | 6.71 (fielders rarely meet) |

Verified over a thousand samples per game: **zero deep overlaps**. In football, 36% of player
samples are in contact during a play and 92% of those are moving below their top speed — blockers
and rushers lean on each other for as long as the pocket lasts.

## Kicking

Field goals and punts are things you watch, not instant results: the ball leaves the foot, arcs, and
then the play settles. `K` for three points, `B` to punt, both on fourth down — and the hint line
tells you so on fourth down instead of leaving it to memory.

The CPU has a book, not a coin: inside **55 yards** it takes the points, fourth and short in enemy
territory it goes for it, and otherwise it punts. Verified both ways:

```
human  K at the opponent 30 -> 47-yard attempt -> made / missed
human  B at own 30          -> punt -> opponent takes over at his own 25
human  K on first down      -> refused: "GO FOR IT"
```

**What is still thin:** a full game only reaches two fourth downs, because drives convert far more
often than they should — a 15-yard catch moves the chains on second and four. The kicking book is
right; there simply are not enough fourth downs for it to show. Tightening the offence (shorter
completions, better coverage) would make kicking a real decision.

## On a phone

The drawing buffer is sized to the window instead of being nailed to 960×600, so the whole field
fits the screen it is on:

- **Landscape** — the game fills the width and the HUD, strip and commentary all stay legible at
  844×390.
- **Portrait** — these are widescreen games, so the page says *rotate your phone* rather than showing
  a ribbon of pitch in the middle of a black screen.
- **Tap** is a press, so a phone can play as well as watch, and the context menu is suppressed so a
  long press does not interrupt a game.
- `user-scalable=no` and `viewport-fit=cover` stop the browser zooming under a thumb, and the
  shelf page uses `clamp()` padding so it reads on a narrow screen.

## Concessions

The booth reads a concession line about every minute and a half — **fresh bagels, cold beer and
brats off the grill** — and only while the ball is dead, so it never talks over the action.

> "A word from the concourse: fresh bagels, cold beer, and brats off the grill, all game long."
> "Bagels, beer and brats. That is a balanced diet where I come from."


## Season (watch mode)

Choose **CPU vs CPU** and the game runs a bracket by itself: eight clubs drawn at random, three
rounds — quarter-finals, semi-finals, final — winners meeting winners. Between games the bracket is
drawn on screen with the scores; after the final it shows the champion and starts a new season.

Verified through the sim, one full bracket per sport:

```
AFB  7 games · champion  Indianapolis Colts
BKB  7 games · champion  Minnesota Timberwolves
SOC  7 games · champion  Vancouver Whitecaps
BSB  7 games · champion  Detroit Tigers
```

A tie is recorded for the home side so the bracket always advances; the game itself still reports
the tie.

### The sponsored read

The promo slot runs **in order, not at random**, so every game leads with the sponsor:

> "Today's game is brought to you by Performance Supply Depot — your source for supplies, when
> quality matters!"
> "Call Performance Supply Depot at 1-888-881-6834. That's one, five eights, one — six eight three four."

then the concession lines (bagels, beer, brats). A good hit gets its own line in football, soccer and
basketball: **"I know that had to hurt!"**


## The shelf

| | |
|---|---|
| **AFB** | American football · 11-a-side · 32 NFL clubs · playbook, kicking, collisions, season |
| **BKB** | Basketball · 5-a-side · 30 NBA clubs · shot clock, man defence, season |
| **BSB** | Baseball · 9 innings · 30 MLB clubs · pitch/swing, base runners, season |
| **SOC** | Soccer · 5-a-side · MLS + La Liga · marking, keeper distribution, season |
| **TNS** | Tennis · singles · serve, rally, 15-30-40, games to six |
| ~~SKI~~ | Skiing — **not built** |

## Tennis

`TNS.html` — 27 × 78 ft court, net at the middle, service boxes, a ball with height and gravity.
Real scoring (0/15/30/40, deuce, games to six) and names you type in yourself. A full match runs
about two and a half minutes.

## The booth speaks the game

The sayings are wired to the events that earn them, not sprinkled on a timer.

| saying | when it fires |
|---|---|
| "Any given Sunday" | kickoff, before the first snap |
| "Pay dirt" — "he took it to the house" | touchdown |
| "Picked off" | interception |
| "That is a pancake block" | a hit big enough to draw blood |
| "He heard footsteps… hospital pass" | an incompletion over the middle |
| "Row Z" | a shot that crosses the line wide of the goal |
| "Purple patch" | a goal, as the streak line |
| "In his pocket" — "a shift put in" | a tackle |
| "That was a sitter" | a save |

Not wired, because there is no event to hang them on **yet**: "pick-six" (no defensive score is
returned), "park the bus" (no defensive posture is modelled), "gunslinger" and "smashmouth"
(descriptions of a style, not moments).

## Not built yet — and what it needs from you

- **Two players on different machines.** Needs a signalling path, and there are three honest ways:
  1. **Copy/paste WebRTC codes** — no server at all; each player pastes one blob. Ugly, works offline.
  2. **Tiny signalling server** on this box, exposed through the existing ngrok tunnel — one room
     code, no pasting.
  3. **Same machine, two tabs** over `BroadcastChannel` — works today, tests the code, not the miles.
- **Punts and field goals chosen by the defence's AI** (the CPU currently only plays defence).
- **Basketball, soccer, baseball** — basketball next; the engine's field/clock/possession model
  already carries most of what basketball needs.
- **Season mode**: six-team mini-season with standings, as agreed, once exhibition is fun.
