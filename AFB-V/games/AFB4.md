# AFB-IV — the whole field in your hands

Captain's spec, 2026-12-20:

> *"To add touch controls for AFB IV the screen will need to show the whole field at one time, no
> scrolling back and forth, played horizontal, on the left a dpad for up, down, left, right, on the
> right, buttons to pass, pitch, dive, jump, spin left/right."*

## What is in this build (v0.1.0)

- **The whole field, always.** The scale is derived from the canvas — `(width − 12) / 100` — and the
  camera sits at the middle. No panning. A thumb cannot scroll a football field and catch a pass.
- **Landscape, enforced.** The portrait guard from the other cabinet games is already here and says
  so in words rather than refusing to load.
- **A dpad bottom-left** — up, down, left, right — writing a stick the engine reads exactly as it
  reads the keyboard.
- **HIKE, big and centred**, where the thumb rests and where the ball actually is. It is the one
  button that changes meaning with the phase: it snaps the ball, and on a try it takes the
  two-point call. Missing on the first pass — the most-pressed control on the screen.
- **Six verbs bottom-right**: **PASS · PITCH · JUMP · SPIN ◄ · SPIN ► · DIVE.** Four of these did not
  exist before; `press()` only knew snap, jump and the two-point call, so each button got a real
  engine verb:
  - **pass** throws to the open man, as the AI does
  - **pitch** laterals backwards to the nearest man behind the ball
  - **jump** puts the nearest man in the air (a lineman can bat it, a defender can pick it)
  - **spin** carries him sideways for a third of a second, either way
  - **dive** throws him forward for four tenths
- **The field yields to the thumbs.** On a touch device the canvas gives up 150 px at the bottom, so
  the play call and the booth line are never hidden under a dpad.

## What is not in it yet

- **No test of a real finger.** The wiring is there and the handlers are `pointerdown`/`pointerup`;
  nothing has been *touched*. That is the first thing to do on a tablet, and it is not something a
  screenshot can prove.
- **No sprint.** Double-tap the field flips `TOUCH.sprint`, which is undiscoverable; it wants a real
  control or a dedicated button.
- **Calling a play** is still the menu and the number keys; on glass it wants its own strip.
- **No haptics**, no audio for the verbs, no portrait layout at all.

## Where it sits

`AFB4.html` is AFB-III with a camera that stopped panning and a second way to move a man. The
league, the brains, the blocking plan, the penalties, the QL coaching and the histogram are all
still in it — a new control scheme, not a new game.
