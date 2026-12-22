# AFB - V

The same football game, drawn in three dimensions.

## What this is

AFB - V is not a new game. It is **AFB - III with a different camera**. The simulation file is the one
from AFB - III, unchanged: the same `step(g, dt, inputs)` at a fixed sixtieth of a second, the same
formations, the same play calls, the same coordinators, the same twenty-two men with the same names
and numbers, the same QL ledger, the same rules for the clock. Every constant and every variable name
is the one in the flat game, deliberately, so that a fix in one is a fix in the other and a difference
between them is a bug rather than a design.

What changed is the last layer: instead of painting a field with `ctx.fillRect`, the game is handed to
three.js — a pitch with mown stripes, yard lines, end zones painted in each club's colours, men built
out of bodies and helmets with their numbers on the chest, and the ball as a sphere with its tracer
behind it.

**The proof that nothing else changed** is the selftest. It runs the same twenty-four checks against
the same seeds, and it reports the same numbers to the digit as AFB - III:

```
43378 steps · 189 plays · final score 20-7 · yards range -3.6…23.9 · 450 coverage looks,
median 9.9 · p90 33.1 · MAN 105, ZONE 42, BLITZ 53 of 200
```

A renderer that changed the physics would move those numbers.

## Running it

Open `AFB5.html`. It needs `three.min.js` beside it (654 KB, vendored — no network, no build step), and
it will run from a double-click like the rest of the cabinet.

If the browser will not give it a WebGL context, `R3D.ready` stays false and **the flat game draws
itself instead** — same file, same simulation, no error. There is one game here with two views, not two
games.

## The camera

An elevated three-quarter view of the whole field, framed on the line of scrimmage rather than the
ball, because a camera that chases the ball loses the play it is supposed to be showing. It snaps into
place on the first frame of a game (no fly-in from the origin) and then eases.

`Z` and `X` still push the view in and out — in three dimensions that is the camera's field of view, so
the picture is re-rendered larger rather than magnified.

## The end zones, the size of a man, and the ring

**The paint.** The end zone plane is 10 yards deep and 53.3 wide — 1:5.3. The texture was 512×256, which
is 2:1, so every letter was stretched two and a half times across and read as squeezed. The canvas now
matches the plane: **26 pixels to the yard in both directions**, letters six yards tall, a white rule
inset around the paint. A square letter is a square letter.

**The size of a man.** One number, `MAN_SCALE`, because the body, the helmet and the number plates have
to shrink together or the figure comes apart. Captain asked for "75% smaller"; taken literally that is a
quarter of the size, and at `?man=0.25` the men are specks you cannot follow. The default is **0.75** —
three-quarters of what they were, visibly smaller and still a game. `?man=` takes any value.

**The ring.** The man with the ball wears a gold ring on the grass, the same mark the flat games have
carried since the first build, pulsing gently so it is never mistaken for a line on the field.

## The cast: uprights, an official, two benches, two coaches

None of these are in the simulation — they cannot be tackled, cannot catch, and move no yard. They are
the things `drawScene()` and `drawGoalposts()` draw in the flat game, in three dimensions:

- **Uprights** at both goal lines: two posts 10 yards tall, a crossbar at 3, pads at the base, six and a
  fifth yards apart, drawn unlit so they read white at any hour. You can now watch a kick go through
  them, which since `goalW` exists it can finally do.
- **The referee** — black and white vertical stripes, dark cap, a gold head when he has a flag to throw — trailing the ball
  a couple of yards behind. The shirt is built out of seven slabs across the chest, alternating white and
  dark, because that is the only honest way to put stripes on a box. He was invisible at first because the engine only creates `g.referee`
  inside a live snap; he is now seeded with the game, so he is on the field from the kick-off.
- **Two benches**, eight men a side along each sideline in their club's colours.
- **Two coaches**, pacing their own sideline on their own rhythm, in the club's coat.

The camera was rebuilt around them: low and behind the line of scrimmage, aimed at the men rather than
the ball, with both sidelines just inside the frame — because a bench you cannot see is a bench that
isn't there.

## What is not done

- No shadows. This is a CPU-only box and a shadow map costs more than it gives.
- No stadium, no crowd, no sky — the field sits in the dark, which is honest for a screensaver and
  cheap for the machine.
- The end-zone lettering is a flat texture and does not read from this camera angle yet.
- The replay, the banner and the booth still run on the flat layer. The camera push-in that AFB - III
  does during a replay is the 2D transform; in three dimensions it does nothing yet.
- Men do not animate: no legs, no arms, no lean. They slide, the way the sprites they replaced did.
- The ball's tracer is a single polyline with no glow in 3D.
