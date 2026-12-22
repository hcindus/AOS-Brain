# The cabinet — where it stands

Six games, one shelf, one book. Everything is a single HTML file that opens from `file://`; the
roster and the shop are the only shared pieces. Numbers below are measured, not estimated, and the
last column is the honest state.

## The games

| file | build | what it is | measured |
|---|---|---|---|
| `AFB.html` | v0.9.10 | 11-a-side football, 32 NFL clubs, 8 formations × 24 plays, 3 fronts, kicking, blood, referee, pick-six, fumbles, coin toss, ends swapping | 41 pts a game · both sides possess 4/4 |
| `AFB2.html` | v0.7.10 | the same sport with a per-agent OODA loop and habits that persist | 72 pts · a side loses the ball for a whole game 1 in 4 |
| `BKB.html` | v0.2.6 | 5-a-side basketball, 30 NBA clubs, shot clock, arcs, blocks | box score verified |
| `BSB.html` | v0.1.12 | 9 innings, 30 MLB clubs, pitch/swing timing, outcome table | no box score yet |
| `SOC.html` | v0.4.4 | 5-a-side soccer, 48 clubs, keepers, marking, kick-offs, QL-coached agents | 1.8 goals · 12 shots · 14.4 tackles |
| `SOC2.html` | v0.1.5 | eleven a side: back four, midfield three, front three, one sub | 1.7 goals · 12 shots · 16 tackles |
| `BKB2.html` | v0.1.6 | five on the court, a bench of three, fatigue and rotation | 38 pts · 2.3 substitutions a game |
| `TNS.html` | v0.1.4 | tennis singles, real court, serve/rally/deuce, both players typed in | rally length 9 after the net fix |

## The shared pieces

| file | what it does |
|---|---|
| `Sports.html` | the shelf: every game, the Book, and how to serve the folder |
| `Stats.html` | **the Book** — levels, attributes, season totals, QL, the payer selector, buy buttons |
| `roster.js` | 24 agents as players; XP, levels, stamina, coach substitutions, shop client |
| `README.md` | the long version: what each game models, key bindings, what is absent |
| `ROSTER.md` | the economy: QL, the four coaching rungs, patronage, receipts |
| `AF78.md` | the 1978 rules it keeps, and the four it deliberately bends |
| `SOC2.md` `BKB2.md` | what the bigger versions changed, and what they measured |
| `SOC.md` `AFB2.md` `BKB.md` `BSB.md` `TNS.md` | per-game design notes, including what is deliberately not modelled |
| `KICKOFF.md` | the two kick-offs, both laws, and the flag that trades correctness for goals |
| `rules_audit.py` | 21 of 31 rulebook rules in play, listed |

## Opening it

```bash
cd ~/Desktop/afb && python3 -m http.server 8877 --bind 127.0.0.1
# http://127.0.0.1:8877/Sports.html
```

Served this way the games, the Book and the shop share one origin. From `file://` Firefox gives
every file its own storage drawer and the book does not follow you between pages.

The shop needs `player-shop.service` (systemd --user, enabled) and the paymaster behind it.

## What is known to be wrong

Honest list, in order of how much it matters:

1. **Defenders are spectators.** The median nearest defender to the carrier is **7.1 yards**, and
   only ~1% of defender-frames are inside two. A game can still turn into a shootout for that
   reason alone.
2. **AFB-II still loses a side.** One game in four of the OODA version ends with one team never
   taking a snap, while the plain version is 4 for 4. Not explained.
3. **Possession changes too seldom** — 4.5 a game where the NFL has roughly ten times that, so
   drives are far too long even though both sides now get the ball.
4. **Soccer's attack cannot build.** The carrier is inside shooting range 5.6% of the time. The
   passing and shot maths were fixed; the shape still is not there.
5. **Soccer law mode is duller than the cheat mode** — 0.6 goals against 1.8. `?restarts=law`.
6. **Tackling collapsed in soccer** from 12 to 2.2 a match when restarts were separated, and the
   cause is still unexplained.
7. **`tackle` and `jump` are bought with QL but nothing reads them.** Only `speed` and `stamina`
   change how a player moves.
8. **AFB-II, BKB and BSB have no named players** — no `attach()`, so no coaching, no levels.
   SOC, SOC-II and BKB-II do.
9. **BSB has no box score.** Baseball's template is unwired.
10. **A purchase does not retrain a player mid-match.** The book is read at kick-off.
11. **AFB-III and AFB-V intercept one pass in four** — 23.2% of attempts, 30 a game, against 2.2%
    in AFB-II and 3.0% in AFB-IV. The cause is the `press` coverage they added: every corner,
    linebacker and safety stands **goal-side of his man with a 0.4-1.2 yard cushion** and leads him
    by his own velocity, so the receiver is never open and every throw is a jump ball. AFB-IV has
    no press case and falls through to a 1.4-yard off cushion, which is why it reads like football.

## An interception is a play now

The ball used to die in the defender's hands. Every interception called `endPlay(g, 'int')`, which
spotted the ball at the catch and handed it to the defence: the man who made the play never took a
step, and a game could read as a series of picks by statues. The pick-six machinery was there in the
live phase and **never armed** — `g.pickSix` was read in three places and assigned in none, so the
branch that would have let a defender run was dead code.

An interception is a change of possession with the ball alive, so it now enters the *same* phase a
kick return uses. One function hands it over:

```js
startIntReturn(g, hawker)   // possession flips, he is the carrier, phase 'return'
```

and the return ends in the same three ways a kick return does — tackled, out of bounds, or in the
end zone — with the ball spotted where he was stopped. A touchdown is six points and the try that
follows, through the normal `score()` path, not a hardcoded 88% extra point. The book gets both
halves of the play: `ints` to the thrower, `intsCaught` (and `defTD`) to the defender. Those three
columns were printed by `boxCSV` and never once written.

Two mechanics were needed to make it a play rather than a formality:

- **0.9 seconds before anyone can tackle him.** The nearest receiver is inside a yard at the catch —
  every interception is a contested catch in this engine — so without that beat the return ended on
  its first frame. With it, the average return is 4–7 yards and the long ones reach 16.
- **Pursuit at 1.12× instead of 1.0×.** At equal speed the returner was never caught; every pick
  became a walk-in once he was past the first man.

Measured, six games each, seeds 500-505:

| game | INT | of attempts | returned | avg | longest | pick six |
|---|---:|---:|---:|---:|---:|---:|
| AFB   | 4  | —     | 4   | 3.8 yd | 7  | 0 |
| AFB-II | 4 | 2.2%  | 4   | 5.9 yd | 7  | 0 |
| AFB-III | 182 | 23.2% | 177 | 6.6 yd | 16 | 5 |
| AFB-IV | 5  | 3.0%  | 5   | 7.0 yd | 9  | 0 |
| AFB-V | 182 | 23.2% | 177 | 6.6 yd | 16 | 5 |

That the last two rows are identical to the digit is the point of AFB-V: same simulation, different
camera. The 23.2% is not a return problem, it is the coverage problem in item 11 above, and it was already 25% of attempts before
this change — a dead ball does not hide a bad pass defence.

**Also fixed while in here:**

- **The stick ran backwards on a return.** `stepReturn` multiplied the player's input by the
  direction of play — a leftover from when the screen mirrored at every change of possession. Since
  the field became fixed, pressing right ran left for every side attacking the left goal. The stick
  is the glass now, here as everywhere else.
- **A turnover spotted the ball at the mirror of the spot.** `turnover()` converted an absolute field
  position into yards-from-own-goal, so any takeaway by a side attacking left jumped the length of
  the field. AFB and AFB-II still had it; AFB-III and AFB-V were already fixed, AFB-IV was not.
- **Two stale self-test assertions.** `?selftest=1` was failing on "the ball keeps the same place"
  (it ran `toAbs()` over a `losX` that is already absolute) and on three "quarters mirror the world"
  checks for a quarter change of ends that was removed on purpose. Both now assert what the game
  actually does: the spot does not move, and a quarter changes nothing but the clock.
- **AFB-III/V own the return:** `?selftest=1` now drives an interception and asserts the man moves
  with the ball (9.1 yards on seed 23), so a dead ball cannot come back unnoticed.

## The kick-off is a play now

Both sides move the moment the ball is struck: the nearer returner is told at kick time where it will
come down, the other goes upfield to block, and the coverage sprints downfield in lanes. A catch is
a radius check (`dist <= 2.2` while `z <= 8`), not a die roll.

An un-fielded kick past the neutral zone is **live**, not dead — on a kick-off it may be recovered by
either side, which is what makes an onside kick a real contest. A return is played, not resolved: the
carrier is steerable, his team blocks the nearest unblocked defender between him and the end zone,
and the coverage pursues with a lead.

Touchbacks: past the receiving goal line on the fly is the **35**; a ball that bounces in the field and
rolls in is the **20**; caught in the end zone, the AI kneels and a human may run it out.

Measured over four games: **25 returns, 8 live balls, 34 points a game, every game finished.**

## The football now reads the book

Coaching had no effect on the football at all: AFB and AFB-II were the only games that never called
`Roster.attach`, so the QL spent on a player changed nothing in the game most watched. They build a
kit once per game now — a name and a speed multiplier per role — and the sweep runs after the
formation is built, because the offence, the front and the secondary are three separate pushes.

## The last play finishes

The clock reaching 0:00 used to end the quarter wherever it found you. A snap was already allowed to
play out, but a **kick-off, punt, loose ball or return was cut off mid-play** — four separate guards,
one per phase, each calling `endQuarter` the moment the clock read zero.

Now the in-play phases — `live`, `kick`, `return`, `loose` — are allowed to finish, and the quarter
ends when the ball is dead. Measured with the clock set to 0.02 s:

```
a live play ran 76-101 more frames (1.3-1.7 s) before the quarter ended
a kick played out 267 frames (4.4 s, the whole flight) before the quarter ended
```

Games still end: 3 of 3, in Q4, at 0:00.

## Making the booth sound like a booth

Two things decide how it sounds, and both were left to chance:

**Which voice.** The old picker took the first English voice in the list — on espeak that is whatever
sorts first, often a novelty variant. Voices are ranked now: US English first, MBROLA voices ahead of
raw espeak (clearer), names containing "America" next, and any whisper/robot/child novelty well last.
The two men in the booth get two different voices when the machine has them.

**How it is delivered.** Two styles, `N` cycles them:

```
              pitch   rate
broadcast  pxp   0.78   0.94      Cosell: low and measured
           color 1.10   1.04      Madden: brighter, quicker
robot      pxp   0.45   1.15      flat, clipped, faster
           color 0.70   1.15
```

Every line also gets ±0.04–0.05 of pitch and ±0.03 of rate, so a long passage does not drone. Volume
is now 1.0 rather than 0.95.

## The booth was silenced by the thing I added to fix it

History, since you asked me to look: the booth is in the very first commit — `f6ea0fe`, where Cosell,
Madden and the Performance Supply Depot read all arrived. Only three commits have touched it since:

- `4157fde` the queue stopped waiting for `onend` (a real fault: `onend` never fires here)
- `9718460` removed the leftover `busy` references
- `299c438` **added an unlock that spoke a silent utterance**

That last one is the regression. `speak()` itself is unchanged — same voice, same pitch 0.8 / 1.15,
same rate 1.0 / 1.15, same volume 0.95. But the silent utterance sits in the speech engine's *own*
queue, and if the engine never finishes it, every real line waits behind it forever. The game says
"speaking" and the room stays quiet, which is exactly the symptom.

The unlock now arms the voice without enqueuing anything, and `T` names the voice it is using:

```
BOOTH CHECK — speaking through eSpeak NG English [en]
```

## The visitors vanished from the scoreboard

The away-kit line I added reads `awayTeamIdx`, and I never declared it in AFB-II's HUD — so the
scoreboard threw before drawing the visitors' name and score. `drawHUD` now names both indices at the
top, and the canvas shows what it should: `TEXANS … BUCCANEERS`, both scores.

This is the cost of adding a line and not re-running the thing it lives in. A HUD that throws does
not fail loudly; it just stops drawing halfway.

**`T` now tests the booth** without waiting for a play: it unlocks the voice, speaks one line, and
prints `BOOTH CHECK — speaking` or `BOOTH CHECK — no voices installed` on the strip.

## A club playing itself wears two kits

Every team carries two colours for exactly this. When both sides are the same club — Cowboys v
Cowboys, 49ers v 49ers — the visitors wear the second colour: navy against silver, red against gold.
The same swap applies to the end-zone paint and to the away name on the scoreboard, so the two
squads are never ambiguous.

Also fixed while looking: the yard line read **`ON THE OPP -30`** whenever the offence was past
midfield — the same sign error as the missed-kick spot, in the one place I had not looked, the HUD.
`1ST & 10 ON THE OWN 30` is what it says now.

## Making the voice actually come out

Two things stop a browser speaking a page that started itself, neither of them in our code:

1. **A page may not speak until it has been touched.** The booth now speaks one silent, near-muted
   utterance on the first click or keypress, and again on Kick off, which is what unlocks the voice
   engine.
2. **The voice list arrives asynchronously.** `getVoices()` can be empty on the first frame; the
   unlock also asks for it again.

And if the machine genuinely has no voice, the strip says so instead of leaving you guessing:

```
BOOTH: no speech voices installed on this machine — the text is on the strip
```

On this box speech-dispatcher reports `espeak-ng` as an output module, so a voice backend is present;
whether Firefox is allowed to use it is the remaining question, and one line in the browser console
answers it: `speechSynthesis.getVoices().length`.

## The booth went silent after its first sentence

Not the fourth down — verified first, as asked. Over 100 seconds of play, with 22 commentary lines
generated, the synthesiser was asked to speak **once**:

```
speak() called 1 time(s) · voices 0
first line: The boot is away, and this one will turn the field over.
```

The queue waited for `onend` to tell it the sentence had finished, and on this machine `onend` never
fires — no installed voice, a suspended tab, a dropped utterance. The first line took the queue and
never gave it back.

The queue no longer waits for the engine to report anything. It advances on its own clock, one line
every `900 ms + 70 ms per character`, which is roughly how long the voice takes anyway:

```
eight lines queued → speak() called 8 time(s)
```

## The freeze was mine, and it was a one-line TDZ

The fourth-down line I added to the strip read `barY` **above the line that declares it**, so every
fourth-down frame threw `ReferenceError: Cannot access 'barY' before initialization` and the picture
never finished drawing. That is the freeze: not the audio, not the loop multiplicity — a drive
reaching fourth down.

Found by driving the real frame loop by hand and counting thrown frames, which is now how these are
checked:

```
before   20,000 frames · 1 loop warning: Cannot access 'barY' before initialization
after    90,000 frames · 0 warnings · AFB-II live in Q3 at 23-11 · AFB kicking in Q3 at 14-14
```

The double-loop fix from the previous commit was real too — two chains and a third from the error
guard — but it was making a symptom worse, not causing the freeze.

## The freeze: two frame loops for one game

The frame loop scheduled itself in **two** places — once on the early return when a game ends, once
at the end of a normal frame — and `safeLoop`'s catch scheduled a **third** after an error. So every
exception added a chain: two loops, then four, each stepping the same game with the same accumulator,
until the browser choked. That is the freeze; pressing `M` only arrived at a machine already doing
several frames per frame.

Now there is exactly one chain, guarded:

```js
function loop(ts) { try { … } finally { requestAnimationFrame(safeLoop); } }
function safeLoop(ts) { try { loop(ts); } catch (e) { /* log once */ } }
```

Verified in a real browser, AFB-II vs itself for sixty seconds:

```
frames: 86fa32bd → 601011dc → e66180c7 → 83ffbddf → 15adc2cd
picture alive throughout
mute toggled mid-game: ok · quarter 2 · score 0-0
```

Every game has the same shape now: no self-scheduling, one schedule per frame, errors logged once.

## Fourth down, priced

The three thresholds are gone. Every option is priced in points and the best is taken:

```js
EP(own yards)          = -0.8 + 0.06 × yards        // the standard shape of a drive's value
go for it              = p(convert) × EP(spot + to go) + (1 - p) × −EP(their spot)
punt                   = −EP(where it lands, 40 net yards away)
field goal             = p(make) × 3 + (1 - p) × −EP(their spot, spot of the kick or their own 20)
p(convert)             = 0.72 − 0.09 × to go        // 4th & 1 about 63%
p(make)                = 0.98 − 0.017 × (attempt − 20)
```

The scoreboard may override: chasing the game late it will take the extra down; protecting a lead it
will take the field position. The strip shows the call and its price — `4TH & 2 — GO   EP +0.6`.

What it decides now:

```
to goal   &1   &2   &3   &5   &8  &12
     5    GO   GO   FG   FG   FG   FG
    10    GO   GO   FG   FG   FG   FG
    20    GO   GO   FG   FG   FG   FG
    30    GO   GO   GO   FG   FG   FG
    40    GO   GO   GO    P    P    P
    50    GO   GO    P    P    P    P
    70    GO   GO    P    P    P    P
```

One modelling error was worth catching on the way: a **missed kick always handed the opponent its
own 20**, which made a 70-yard attempt look free. A miss hands over the spot of the kick unless the
20 is better for the defence.

In play over three games each: AFB 13 fourth downs → 5 kicks, 3 punts, 5 went for it. AFB-II 21 → 7
kicks, 8 punts, 5 went for it. **Every kick and every punt downfield: 5/5, 3/3, 7/7, 8/8.**

## Fourth down

The rule as played: four downs to gain ten yards; on the fourth the offence punts, kicks a field
goal, or goes for it. Fail to reach the line to gain and the defence takes over **at the spot where
the ball was downed**. A missed field goal gives the defence the spot of the kick **or its own 20,
whichever is better for it**.

What the machine does (`aiPreSnap`), on fourth down only:

```
kick a field goal   if the attempt is 55 yards or less,
                    unless it is fourth and a foot on the opponent's 3
go for it           fourth and 2 or less, inside the opponent's 45
punt                everything else
```

The human has all three: `K` for the field goal (fourth down), `B` for the punt, `Space` to snap and
go for it.

Measured over three games each: AFB 12 fourth downs → 9 kicks, 2 punts, 1 go; AFB-II 20 → 10 kicks,
9 punts. And the missed-kick spot was still using `Math.min(80, losX)` — own-yards arithmetic from
before the field-coordinate change — so a long miss could pin the defence on its own doorstep. It is
now `max(20, spot from the defence's own goal)`, verified both directions.

## Touchbacks never happened

Three faults stacked, and each hid the next:

1. **the spot was on the wrong side of the goal line.** `rOwn + 35 * dir` put the ball 35 yards
   *past* the end line. A team's own 35 is `rOwn - 35 * dir`, in from the goal, not beyond it.
2. **`beginDriveOn` still converted coordinates** — it ran a field position through `toOwn()` and used
   a stale `g.dir`, so even a correct spot came out wrong (own 65 instead of own 35 in AFB-II).
3. **the kneel test could never pass.** A catch in the end zone was returned unless it was deeper
   than three yards, and every end-zone kick is generated exactly **two** yards deep.

Now, in play:

```
AFB     26 kicks · touchbacks 4 · all spotted on the receiver's own 35 · 20 returns
AFB-II  30 kicks · touchbacks 3 · all spotted on the receiver's own 35 · 21 returns
```

## The away team could not play

Moving to field coordinates exposed every place that still assumed "forward is +x". They all hit the
side attacking left — in a Texans v Buccaneers game, the Buccaneers:

- **the defensive front lined up at `losX + 1.3`**, absolute. Every Buccaneers possession had the
  whole defence standing **behind the ball**: 2,475 of 4,048 presnap frames were offside. Fixed by
  multiplying the front's offsets by the direction of play; offside is now **0 in 260 snaps**.
- **the offence's own AI returned absolute directions** — drop back `x: -0.75`, scramble `x: 1`,
  routes `[1, 0]`. The left-attacking side ran backwards on every snap: it punted eleven times a
  game and scored nothing.
- **`GOAL()` was hardcoded to `x = FIELD.goal`**, so the quarterback and the ball carrier aimed at
  the *home* end zone whoever had the ball.
- three places wrote `firstX = losX + 10` without the direction.

Measured after, two seeds each:

```
AFB    home 42 pts, 8 punts · away 56 pts, 3 punts
AFB-II home 70 pts, 7 punts · away 85 pts, 3 punts
punts downfield: home 13/13 and 11/11 · away 4/4 and 4/4
impossible first-down lines: 0 · ball spotted in an end zone: 1 of 477 snaps
```

That last figure is the one I have not explained: one snap, in each game, with the ball inside an
end zone. It is rare but it should be impossible, and it is on the list.

## The field stopped turning round

Three things you saw were one fault. Positions were stored in the offence's own frame and the view
mirrored whenever it attacked left, so possession dragged the whole world round with it:

- **colours flipped** — a man was drawn in colour A when his side had the ball, B otherwise, so both
  teams changed shirts on every change of possession
- **ends changed sides** — the mirror swung the paint round, and `swapEnds` did it again at a quarter
- **a team ran both ways** — the same side drove right on one possession and left on the next

Positions are **field coordinates** now. There is no mirror (`mx` is the identity), the ends never
move, colours belong to the team, and every yard of arithmetic multiplies by `attackDirection`.
The quarter change of ends is gone deliberately: the NFL swaps ends after the first and third
quarters, this game no longer does.

Verified over a full game, both games:

```
home defends x=0 at the start → x=0 at the final whistle   (never moved)
home attackDirection 1, changed 0 times in a whole game
home carriers move toward their own end 4894 / 6216 steps  (the rest are drops, jukes and sacks)
punts downfield 2/2 · kick-offs downfield 2/2, for both sides
```

## The OODA card

It sat in the top-left corner, over the field, and it was a property of one game object — so it
vanished whenever a new match replaced `G`. Now:

- **bottom centre, on its own shelf.** The strip grows to 122 px while the card is up, so it never
  covers the grass, the booth line or the play call.
- **two lines**, wide rather than tall: who is being watched, ball distance, nearest opponent;
  then his job, urgency, four habits and the tier counts.
- **a session preference**, not a per-game flag: hide it with the small **O** tab on the card, or the
  `O` key, and it stays hidden (or visible) for every match that follows.
- **on by default**, because the loop is the point of AFB-II.

Only AFB-II has an OODA loop to show. The other games have no `observe → orient → decide → act →
review` state, so there is nothing honest to put in a card — a panel of invented numbers would be
worse than no panel.

## Does the whole end zone count? Yes — verified, then one fix

Tested by putting a ball carrier at each depth of the paint and stepping one frame:

```
x = 99.9   no score        (correct: the ball is short of the plane)
x = 100    TOUCHDOWN
x = 100.5  TOUCHDOWN
x = 102    TOUCHDOWN
x = 105    TOUCHDOWN
x = 107.5  TOUCHDOWN
```

Same for a pass caught inside the end zone, and for a kick-off return (99.9 no, 100+ yes), in both
AFB and AFB-II. The test is the carrier's centre, which is where the ball is drawn — the body is
about a yard wide, so a man stopped on the half-yard line **looks** half inside the paint while the
ball is still short. That is probably what you saw.

One real fault did fall out of it: `startReturn` set the ball's holder to `'RET'`, a role that does
not exist — the kick-off formation makes `RET1` and `RET2`. `carrierOf` matches by role name, so for
the whole length of every return the engine saw **no ball carrier**. The return still ran, because
that code tracks the man itself, but nothing else in the game could see him. The holder is now his
real role.

## Arms, and where the graphic actually lives

There is no graphic file. A player is about fifteen `fillRect` calls per frame:

```
shadow      a dark bar on the turf
arms        two short bars at the shoulders, swinging against the legs
body        the team colour
jersey band the second colour across the chest
head        a dark cap
boots       two short bars at the feet, one lifted while the other plants
```

Arms are new, and swing opposite the boots: a running man moves opposite limbs together. Both are
driven by the same `gait` phase, which advances with the distance the man has covered.

**To look at it in an image editor:** `player-sheet.png` in the folder — eight frames of the run cycle
at 8× for the home kit, eight for the away kit, drawn by the game's own `drawPlayer()` rather than by a
copy of it. Regenerate it any time by loading `sprites.html`.

Editing that PNG would not change the game: the game draws the figure, it does not load one. Making it
load a sprite sheet is a real change — the renderer would slice an image by frame and by kit — and I'd
only do it if you want to paint players by hand.

## Legs, in every game except the chalkboard

Eight games animate a running cadence — soccer, both basketballs, both footballs, baseball, tennis.
Each boot lifts on its own half of the cycle and the cadence follows the ground the man actually
covers, so a walk is a shuffle and a sprint is a stride.

**AF78 is deliberately excluded.** Its men are O's and X's, drawn as chalk. Legs on an X would be an
invention, and the 1978 cabinet did not have them.

Checked by counting rectangles rather than by trusting the eye: BSB's ten men draw fifty
rectangles — a shadow, a body, a head and two boots apiece.

## A frozen picture is a dead loop

An exception anywhere inside the frame — an audio call the browser refuses, a missing node — killed
`requestAnimationFrame` for good. The game did not crash and did not close: it simply stopped, with
the players standing exactly where they were. Every game has a `safeLoop` now, and audio can no
longer throw into it.

Proven in a real browser rather than by reasoning, with a wrapper page that drives the game and
hashes the canvas:

```
frames: 38fed265 → 7407f774 → b13a4d0 → 130e941
every frame differs — the picture is alive
```

SOC-II had also been throwing on its first tick (the feet block lived in `step()`), which is why it
looked like a page that had never been wired up at all.

## Men you can tell apart

At the old sprite size a basketball player was a six-pixel smudge. He is 1.9 × 2.7 yards now, drawn
with a dark outline so he reads against the wood whatever his shirt colour is, a jersey band, and
the number on his back — **skipped below twelve pixels of width** rather than smeared into a blur.
The carrier keeps his gold ring, and the ball is a visible blip at his feet.

## The same agent twice on the floor

`Roster.attach` filtered the name pool for unused names and then indexed the *filtered* list with a
running counter, so the counter wrapped and handed out a name that was already wearing a shirt:

```
before  mortimer, browser-automation, verify, patricia, mortimer   ← five men, four agents
after   mortimer, hermes-research, browser-automation, buzz, verify
```

It takes the first unused name now, and numbers a spare if there are more shirts than agents. Checked
on both BKB-II and SOC-II, since both call `attach()`.

## The feet were in the wrong function

The run-cycle block was injected into `step()` instead of `drawPlayer()`, so it referenced `p`,
`px`, `w` and `ctx` in a scope where none of them exist. **SOC-II threw on its first tick** — it
loaded, drew nothing, and looked like a page that had never been wired up. Plain **SOC had the same
fault**, because the same anchor matched in both files.

Found by running the simulation rather than the page:

```
SOC    ran to 4-0  · 213 s
SOC-II ran to 3-0  · 207 s
```

## The shelf, checked link by link

Every card on `Sports.html` resolves: AF78, AFB, AFB-II, SOC, SOC-II, BKB, BKB-II, BSB, TNS, the Book.
There is **no BSB-II** — the baseball game is `BSB.html` only.

## Routes run, verified

A pass play, watched for 0.9 s per man, against the routes in the call:

```
QUICK SLANT  WR1 slant  x +5.0 y -3.5   WR2 go  x +6.2 y 0.0   WR3 out x +2.0 y -5.8
             RB flat   x +2.3 y +5.1   TE flat x +2.2 y +4.9
OHIO         WR1 go x +6.3 y 0.0        WR2 out x +2.1 y -5.9  WR3 slant x +4.9 y +3.4
```

Every eligible man moves along his called pattern; the line engages rather than drifting. Blocking
is not yet differentiated by play type — a run block and a pass set are the same code, and there is
no pulling or trapping. That is the next honest gap.

## Blockers block now

A blocker picks the defender nearest the lane between the ball and the goal, drives at his playside
shoulder rather than his chest, and **levers him away from the carrier's path** — which is what
opens a hole. Engagement has consequences: the defender's speed is cut to 42%, he is shoved away
from the lane every tick, and a man who arrives with enough closing speed can put him on the ground.

The bodies are mass-aware now too: a lineman driving a defender moves him 75% of the separation and
is moved 25%, where before the push was symmetric.

Measured over three games:

```
nearest defender to the carrier   3.7 yd → 6.3 yd
pancakes                          15.3 a game → 0.7
points                            58 → 37
```

The first pass at pancakes gave one every four seconds. The dial was 0.05 a tick; it is 0.004 and a
higher closing-speed threshold.

## The menu that would not close

`OODA_ON` was used in four places and declared in none. Clicking Kick off threw a `ReferenceError`
on the line *before* `overlay.classList.add('hidden')`, so the game was built behind a menu that
never went away.

Caught by invoking the click handler in a stub DOM rather than by reading the code:

```
AFB   load ok · click ok · overlay hidden: yes
AFB2  load ok · click ok · overlay hidden: yes
```

That is now part of how these are checked — a page that loads is not a page whose buttons work.

## The punt had the kick-off's bug

`puntBall` set `from: at` (yards from the punter's own goal) and drew the flight as if those were
absolute field yards, so any punt by a team attacking left flew backwards. Both ends of the punt
are now absolute, and the spot is converted into the receiving team's frame:

```
for a side attacking left:  from 60 → 8   (leftward, toward its target end)
receiving side takes over on its own 8
```

## The pass has a speed and a height

Same treatment as the kick-off, because the same lie applies: a thrown ball is not a dot sliding
across the grass.

```
speed  34-40 yards a second → flight time is just distance over speed
height apex = 4 + distance × 0.33, capped at 18 yards
blip   3px on the ground, grows with height; a shadow stays on the turf
```

```
 5 yd → 0.14 s · apex  5.7 yd · blip 4.2 px
12 yd → 0.32 s · apex  8.0 yd · blip 4.8 px
25 yd → 0.68 s · apex 12.3 yd · blip 5.7 px
40 yd → 1.08 s · apex 17.2 yd · blip 6.8 px
```

A five-yard dart and a forty-yard lob now look different in flight, not just in outcome.

## Hang time

A kick-off is not a pass. It now climbs to 26 yards before it comes down, the flight takes 1.4 s
instead of 1.15, and the ball blip grows with height — three pixels on the grass, nearly nine at the
top of the arc — with a shadow left behind on the turf so the height reads:

```
u=0.00  height  0.0  blip 3.0 px
u=0.25  height 18.4  blip 7.0 px
u=0.50  height 26.0  blip 8.7 px
u=0.75  height 18.4  blip 7.0 px
u=1.00  height  0.0  blip 3.0 px
```

## The kick-off formation was hardcoded to one side

`kickoffFormation` put the kicker at `x = 65` unconditionally — correct only for the team that owns
the **right** end. The left-side team's own 35 is at `x = 35`, so whenever it kicked, the ball flew
into its own end zone. Every position in the formation is now measured from the kicking team's own
goal line:

```js
kicker   = ownEndX(kick) + 35 * atk(kick)
cover    = ownEndX(kick) + 30 * atk(kick)
returner = ownEndX(rec)  -  5 * atk(kick)
landing  = ownEndX(rec)  - (5..20) * atk(kick)   // past the line = the end zone
```

200 kicks across both sides: **every one lands in the receiving team's end of the field.** And the
self-test now asserts the thing you actually asked for, in screen space:

```
PASS  side 0 kicks at its target end                        [35 -> 102, their target is 100]
PASS  side 0 kicks toward the end painted in receiver colours [ball left, receiver end left]
PASS  side 1 kicks at its target end                        [65 -> -2, their target is 0]
PASS  side 1 kicks toward the end painted in receiver colours [ball left, receiver end left]
12/12
```

## End zones are properties of a team, not of possession

```js
atk(g, side)       // +1 attacks toward 100, -1 toward 0 — fixed for the side
ownEndX(g, side)   // the end it defends: 0 or 100
targetEndX(g, side)// the other one
toAbs / toOwn      // between yards-from-own-goal and yards along the field
```

Possession changes who holds the ball; it never changes which goal anybody defends. Asserted:

```
PASS the two sides defend opposite ends                [0 v 100]
PASS each side attacks the end it does not defend       [100 / 0]
PASS possession does not move anybodys end zone         [0 / 100]
PASS the ball keeps the same place on the field        [abs 42]
PASS quarters invert both attack directions             [1 -> -1]
PASS quarters mirror the spot                           [42 -> 58]
PASS quarters keep down and distance                    [down 3, to go 10]
PASS quarters swap which end home defends               [0 -> 100]
```

`?selftest=1` in either game runs them.

## The clock

`clockStop` was written at a dozen places and read at none: the dead-ball handler contained
`if (g.clockStop) { /* clock already stopped */ }` and then took five seconds off regardless. The
clock now actually stops on an incomplete pass, an out of bounds play, a score or a turnover, and
runs five seconds off after a tackle in bounds.

Verified by driving the state directly rather than watching a game:

```
clockStop=true   clock 60 → 60   (0s taken)
clockStop=false  clock 60 → 55   (5s taken)
```

Field goals are aimed now, not rolled: the kicker aims at the middle of the uprights and the error
grows with distance; the posts decide it.

## attackDirection

One number decides every direction in the game:

```js
atk(g, side) = g.teams[side].dir      // +1 drives toward x = 100, -1 toward x = 0
viewFlip(g)  = atk(g, g.pos) < 0      // the screen mirror is a consequence, not a decision
```

Nothing toggles a flip any more. Three separate "wrong way" bugs came out of the old model, which
kept a display flag and flipped it in five places; a single derived value cannot drift.

**Quarter change of ends:** both attackDirections invert, the spot mirrors across the 50, and the
line to gain is *what is still to go* measured from the new spot — mirroring it as a place turned a
3rd & 10 into a 3rd and minus ten. Verified: `down 3 → 3 · to go 10 → 10 · spot 42 → 58`.

**Halftime:** the side that kicked off in Q1 receives in Q3. Verified across a game: `Q1 kicker 1
(receiver 0) · Q3 kicker 0`.

**Kick-offs:** toward the receiving team's own end, both combinations:
`TEXANS kick · screen 35 → 101 · receiving own end at 100` and
`BUCCANEERS kick · screen 65 → 12 · receiving own end at 0`.

## Back and forth

The simulation always drives toward `x = 100`; the view turns the field round at every change of
possession, so a drive runs right to left as often as left to right. The mirror is `mx(x)` applied
at every x-to-screen conversion, and it is tied to possession, not to the quarter: at a quarter the
teams change *ends* (the paint moves), at a turnover they change *direction* (the paint does not).

Measured: **12–17 turns a game**, both sides taking snaps in 6 of 6 games, 38 points a game in AFB
and 68 in AFB-II.

A warning for anyone touching this: end zones are drawn in **screen** space and everything else in
**world** space. Mixing the two painted the visitors' colour under the home team's name — the
screenshot caught it, the arithmetic would not have.

`?flip=1` looks at the field from the other end.

## Feet

Every man on the field in every game has two boots. At rest both are down; running alternates
them, one lifted while the other plants, with the cadence following his own speed — a walk is a
shuffle, a sprint is a stride. It is a sine and two rectangles, and it costs the simulation nothing: the cadence advances with the
distance the man actually covered since the last frame. Reading velocity instead left every soccer
player frozen mid-shuffle — soccer never stores `vx`, so the sine was multiplying zero. At a sprint
that is about **2.7 strides a second**; a man standing still has both boots on the grass. Verified
by lifting the block out of the file and running it against twelve frames of movement.

## The coin toss and changing ends

- **The toss**: the winner chooses to receive or to defer, and whatever he passes on the loser
  takes. The deferring side receives to start the third quarter, which is the point of deferring.
- **Changing ends**: at the start of the 2nd and 4th quarters the world is mirrored — every man,
  the ball, the spot and the line to gain. Down and distance are counts, not distances, so they
  survive untouched, which is exactly the rule: same spot, same down, same to go.
- The end-zone paint moves with the teams, since a team defends its own colours; the benches do not
  move at all.

## Fixed this session, for the record

- **the end-zone paint and the direction arrows were computed from different formulae**, so the
  field could show a team owning one end while the arrow said it was attacking that same end. Both
  now come from one expression: the side holding the ball defends the left goal of its own frame
- **the direction arrows in the scoreboard lied at every kick-off**: they were drawn as "home
  attacks right unless the view is flipped", but in this model the team *holding the ball* is the
  one attacking the arrow. During a kick-off that is the receiver, so the kicking team was labelled
  as attacking the way it was defending — which reads as "kicking backwards"
- **the side that scored was receiving its own kick-off**: the code set `kickTeam = 1 - xpTeam`, so
  a Texans touchdown handed the ball straight back to the Texans. The scorers kick; that is the rule
- **the opening kick-off had no kicking team** (`g.kickTeam` was never initialised, so the receiver
  was `1 - undefined`). That is the bug that left one side without the ball for a whole game
- **kick-off returns never set `losX`**, so drives were built off the back of the end zone
- fumbles added: a hard enough hit strips it, the nearest man within nine yards recovers, and a
  defensive recovery is a turnover at that spot
- a missed field goal now gives the defence the spot **or the 20**, whichever is better
- touchbacks split correctly: **35** when kicked straight into the end zone (2025), **30** when it
  lands in the landing zone and rolls in (2024)
- **safety** now scores two to the defence and gives the ball back to the *other* side on a free
  kick; it used to hand the ball to the team that had just conceded, at the opponent's 20
- fair catches: ten percent of clean kicks are fair-caught and dead where they are caught
- the referee no longer tracks the ball (0.04 correlation with its lateral position)
- **kick-off returns were building the next drive off the back of the end zone** (`losX` never set,
  giving 86–103 point games); fixed, still 66–77
- pursuit steered by `Math.sign`, i.e. a 45-degree chase from any bearing; now a unit vector
- five squared-distance bugs in soccer (a "five yard" press was 2.2 yards; passes only 2–6.3 yards)
- passes at 1.5× their own length; shots converting at 2.5%
- kick-offs by the law in both sports; box scores in three; QL coaching and patronage in one
