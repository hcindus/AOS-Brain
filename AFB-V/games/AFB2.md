# AFB-II — the agent loop

A copy of AFB with the team brain replaced by **eleven agent brains**. Same field, same rules, same
playbook — different minds, and they change.

```
file:///home/myl0n/Desktop/afb/AFB2.html
```

## The loop, per man

| phase | what happens |
|---|---|
| **Observe** | what he can see: the ball, its velocity, his nearest opponent, his assigned man, the distance to the goal he is attacking and the one he defends |
| **Orient** | the picture becomes a job — `carry`, `deliver`, `block`, `route`, `release` on offence; `press`, `contain`, `tackle`, `ball` on defence — weighted by his own habits |
| **Decide** | each job has a small playbook. A ball-hawk leaves his man; a disciplined man holds his cushion; an aggressive carrier takes the lane away from the nearest shirt |
| **Act** | the existing physics: acceleration, body collisions, contact friction |
| **Review** | after every play each man asks whether his assignment worked and nudges **one** weight |

Five habits carry the personality, seeded per man, per side, per role, and kept for the game:
`aggression`, `discipline`, `anticipation`, `pursuit`, `ballhawk`.

Press **O** in game for the readout: what the nearest man sees, how he reads it, what he chose, and
the habits that got him there.

## Measured against the old brain

```
AFB v0.3.5      60.4 points · 91.8 plays · 7.6 yards a play
AFB-II v0.1.0   35.0 points · 121.4 plays · 4.0 yards a play
```

Real football is about 5.2 yards a play and 44 points a game, so **AFB-II is the more honest game**
and the old one was arcade-inflated. What the loop bought: coverage that closes, a quarterback who
throws to the open man instead of the called one, carriers who take a lane instead of the middle of
the goal. What it cost: an offence that loses 36% of its plays behind the line, because eleven
individual brains do not block as a unit the way one team brain did.

That is the honest state: the defence learned faster than the offence.

## The three tiers

The DroidScript loop kept three histories and wrote every step into one of them: **observe and act
to `subcon`, orient to `uncon`, decide to `con`**. AFB-II does the same, one man sampled per tick,
capped at 400 entries each so the record stays readable:

```
final 12-19 | tiers: con 400 · subcon 400 · uncon 400
last conscious decision: {"t":324.23,"role":"DL1","x":0.76,"y":0.65,"sprint":true}
last orientation       : {"t":324.23,"role":"DL1","job":"press","urgency":1.18}
```

Press **O** for the readout; the tier counts are on the card.

## Rule audit

`./rules_audit.py` checks both games against the rulebook, statically and in play.

```
21 of 31 rules in play
```

**Absent:** hash marks · halftime · three timeouts per half · overtime with both teams possessing ·
laterals · interception return · fumble · defensive score · penalties beyond delay of game ·
challenges and reviews.

**Present and measured:** 11 a side · 120-yard field with two 10-yard end zones · 160 ft wide ·
four quarters · overtime · ten yards for a first down · four downs · punt, field goal and going for it ·
turnover on downs at the spot · one forward pass, thrown from behind the line · interception ·
touchdown 6, extra point 1, two-point try 2, field goal 3, safety 2 · delay of game (5 yards) ·
clock stopping on an incomplete.

## Numbers after the agent loop was tuned

```
AFB    60.4 points ·  91.8 plays · 7.6 yards a play
AFB-II 44.2 points · 118.8 plays · 5.2 yards a play      <- real NFL: 5.2 and about 44
```

Five games: **3 interceptions**, 238 catches, 81 incompletes. The interception branch works when a
defender is at the catch point — proven by hand-crafting an arrival against a corner — and now fires
about once a game, because the covering man breaks on the ball when it will land within seven yards.

## The people who are not playing

A referee in stripes who **jogs** — he is limited to 8.5 yards a second, measured at exactly
0.142 yards per frame during a live play, so he runs to the spot instead of flashing there when the
ball is thrown. At the whistle he **appears** at the tackle, which is allowed and looks right, and
he raises a flag only when there is a penalty to call (delay of game, 5 yards). He trails the ball
and stays out of the way of it, a coach pacing each
sideline, and six alternates standing along each bench in their own colours. None of them are in
the simulation: they cannot be tackled, cannot catch, and do not move a single yard. They exist so
the field looks like a game rather than a diagram — the sideline was widened to give them somewhere
to stand.

## The playbook, on the taxonomy

Sixteen plays in four formations and three fronts, aligned on the field rather than named in a menu:

| offence | |
|---|---|
| formations | SINGLEBACK · SHOTGUN · PISTOL · I-FORM · **WING-T** (wing back) · **DOUBLE-WING** (two wing backs) · **PRO SET** (two backs, tight end) · **SPREAD** (four wide) |
| runs | ZONE RUN · POWER · COUNTER · JET SWEEP · TOSS · REVERSE · BUCK SWEEP · POWER TOSS · WEDGE · SUPER POWER · PRO STRETCH |
| passes | QUICK SLANT · OHIO · POST-CORNER · SMASH · TE SEAM · SCREEN · HAIL MARY · PRO PA · FOUR VERTS · MESH |
| deception | PLAY ACTION · BOOTLEG · FLEA FLICKER |

| defence | |
|---|---|
| fronts | 4-3 · 3-4 · NICKEL — 11 men in every one, verified |
| schemes | MAN · ZONE · BLITZ |

`,` `.` call the play, `[` `]` cycle the front, `;` `'` cycle the scheme. The strip shows the call and
the front together, e.g. `CALL: PLAY ACTION I-FORM   DEF: MAN 4-3`.

Twenty-four plays across eight formations, and **every one fields eleven a side** — checked play by
play, not assumed, because a formation that quietly lines up ten men is a rule broken in the paint.

**Special teams are not formations here.** A punt and a field goal are flights with a probability
attached, not alignments with gunners and a shield. That is the next honest gap.

**Known consequence, and it is not fixed:** the agent defence in AFB-II was taught coverage
assignments against the old single 4-3 alignment. With the new fronts it has not been retaught, and
the numbers say so — **10.5 yards a play and 67.8 points**, against 5.2 and 44 before the change.
AFB's team brain is unaffected: still 23-16 at 7.6.

## The box score

Every event that has a name in the stats template is written down against the man who did it — a
completion when the ball is caught, a tackle when the tackle lands, a sack when the passer goes down
behind the line. Nothing is inferred afterwards.

Four tables in the template's own columns, exported with **X** as `afb-box-score.csv`:

```
PASSING                  Comp Att Comp% PassYds Yds/Att PassTD INT Sacks
RUSHING AND RECEIVING    RushAtt RushYds Yds/Carry RushTD Targets Rec RecYds Yds/Rec RecTD FumblesLost
DEFENCE                  Tackles INT PassDef DefTD
SPECIAL TEAMS            FGM/FGA LongFG XPM/XPA Punts PuntYds PuntAvg
```

Rosters carry jersey numbers by role — 7 under centre, 22 at running back, 91 and 99 on the ends,
24 and 31 at corner — generated from the position, so a new formation's backfield is numbered the
moment it appears.

A snapshot lives at `~/mortimer/projects/afb-stats/box-score.csv`.

**What it says honestly:** the 49ers completed 18 of 18 for 506 yards and five scores, while the
Cowboys ran 19 times for **minus 44 yards**. The box score did not create that problem, it reported
one — the agent offence cannot run the ball, and now there is a column that proves it.

## Not built yet

- The offence needs a line that blocks as a *unit* — the current men block their nearest rusher.
- Habits reset every game; they are not yet persisted between sessions.
- The review signal is one number (yards). A real review would ask whether the man did his job,
  not whether the play gained.
