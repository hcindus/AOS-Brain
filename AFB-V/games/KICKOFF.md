# The kick-off, properly

Two sports, two laws, one word. Both now do the thing the rulebook describes rather than hand the
ball to somebody and start the clock.

## American football — the dynamic kick-off

Formation, verified by counting men on a frozen frame:

```
11 kicking vs 11 receiving
kicking men on the receiving team's 40 ....... 10   (law: ten)
kicker ........................................ x = 65, his own 35
receiving men in the setup zone (30–40) ....... 9
returners in the landing zone (0–20) .......... 2
```

The ball leaves the kicker's foot and flies (`phase 'kick'`, 1.15 s), lands in the landing zone or
the end zone, and then:

| outcome | next spot |
|---|---|
| kicked straight into the end zone | receiving team's **35** — the March 2025 adjustment |
| landed in the landing zone and rolled in | receiving team's **30** — the 2024 spot, unchanged |
| fair catch | dead where he catches it, no return |
| safety free kick | receiving team near its own **40** |
| returned | landing spot + 8–42 yards |
| onside, recovered by the kicking team (12%) | kicking team keeps it near midfield |
| onside, lost | receiving team at its 45 |

An onside kick is only attempted when it is the fourth quarter, under two minutes, and the kicking
side is behind. Every outcome is announced on the commentary line: `TOUCHBACK — 35 YARD LINE`,
`RETURNED TO THE 46`, `ONSIDE RECOVERED`.

Measured over a full game: 15 kick-offs, each with a visible flight, 11 v 11 on the field.

### Safety

A man tackled with the ball inside his own end zone is two points to the defence, and the side that
was tackled must free-kick it away. The game gave the ball to the team that had just conceded, at
the opponent's 20 — the wrong team at the wrong spot. Now: two points to the defence, free kick
from the 20, receiving side takes over near its own 40.

## Soccer — Law 8

At the whistle, verified:

```
every man in his own half ..................... true
nearest opponent to the centre spot ........... 11.1 yd   (law: 10)
ball in play before the kick .................. false
```

- The ball sits on the centre spot; nothing is live until it is kicked.
- Ten yards of air around the spot: opponents are held out of it, and pushed into their own half.
- The taker lays it **backwards to a defender**, which is how a kick-off is actually taken — the old
  code handed the ball to a midfielder and let the clock run.
- Second half: the side that did not kick off starts. After a goal: the side that conceded.

## Out of play, now separated

Throw-ins, goal kicks and corners are their own restarts, not kick-offs. Kick-offs: **20 a match →
1.6**. Restarts: 26.4. Possession balanced at 50/50.

Two modes, one flag. `?restarts=law` for throw-ins, goal kicks and corners; without it, every
out-of-play restarts from the centre spot as it always did. Measured over five matches:

```
default   1.8 goals · 12 shots · 14.4 tackles · 24.4 kick-offs · possession 57/43
law       0.6 goals ·  7 shots ·  1.8 tackles ·  1.6 kick-offs · possession 52/48
```

Two real faults came out of it: passes flew at 1.5x the distance to the man (now 0.95x, with no
aiming at a man on the paint), and shots converted at 2.5% (now 7.5%). Goals fell from 1.0 to 0.6
and tackles from 12 to 2.2 — the 1.0 was an artefact of twenty free restarts, and the tackle drop
is unexplained. Both numbers are in `SOC.md`; the rules are right and the attack is not yet good
enough.


## What the measurement says

Three games, Texans against the Buccaneers, after all of the above:

```
52 points a game · both sides possessed in 3 of 3
kick-off outcomes: 17 returned · 8 touchbacks · 1 fair catch
```

Both sides get the ball now, which was the point. 52 points against an NFL average near 44 is still
a little high, and the defence is still the weakest part of the game: the median nearest defender to
the ball carrier is 7.1 yards.
