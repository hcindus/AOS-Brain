# BSB — Baseball

`BSB.html` — one self-contained file, same shell as AFB and BKB. Teams come from Captain's colour
sheet: the 30 MLB clubs, and only MLB clubs.

```
file:///home/myl0n/Desktop/afb/BSB.html
```

## What is in the game

- Nine innings, three outs, top and bottom, extra innings until somebody leads.
- Balls and strikes, walks, strikeouts, caught flies, ground outs, singles, doubles, triples,
  home runs, and runners that actually advance and actually score.
- The diamond is drawn true: 90 ft bases, 60'6" mound, a 330 ft fence, foul lines.
- **Batting:** time the swing — `Space` (P2 `F`). Contact inside 3 ft of the plate is a perfect
  swing; inside 7 ft is good; inside 12 ft is off the end; later than that is a miss.
- **Pitching:** `Space` to throw (`F` for P2); arrows (WASD for P2) aim high/low and in/out.
- Modes: 1P vs CPU, 2P on one keyboard, CPU vs CPU to watch.

## Tested, not asserted

```
seed 1   15-4   ten innings   129 pitches
seed 2    6-15  ten innings   145 pitches
seed 3   10-2   ten innings   129 pitches
```

Four bugs the harness caught:

1. **Base runners were cleared instead of scored.** The advance function rebuilt the bases from
   scratch and dropped runners without counting them.
2. **Runs were announced and never added.** The message said "2 SCORE" and the scoreboard did not
   move.
3. **Every batted ball was a hit**, so a half-inning ran to a thousand pitches — one game reached
   1,051 pitches and still sat in the second inning.
4. **The foul lines were at 51.5°, the bases at 45°.** Drawn to made-up coordinates instead of
   through first and third, so the diamond looked drunk. Both lines now run from the plate through
   the bases at exactly 45°, and the fence arc starts and ends on the foul poles.
5. **The outcome of contact is now a table**, not an inference from where a fielder happened to be
   standing. Inferring it produced 186-187 games.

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

## Not built yet

- Steals, double plays, errors, foul balls, the infield fly rule.
- The DH rule and the 1980 toggle (this version has one ruleset: nine innings, DH everywhere).
- Pitching fatigue and pitch selection — every pitch is a fastball or a breaker by chance.
