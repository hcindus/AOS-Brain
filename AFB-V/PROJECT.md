# AFB — Fantasy Football (working title)

**Captain's brief (2026-12-22):** a sellable football game people play on the web or against each
other, built on the **AFB-IV** limited-control engine. Players are **real NFL players** (imported
from news + games, scraped by Beets). A fantasy-league economy — buy / upgrade / trade players —
with all purchases through the **Captain's EVM wallet**, accepting **any token, even zero-value
"shit coins"**. Ship it as web + Android + Windows + Mac.

## Wallet (payment target)

- **Address:** `0xC472c091f75235873C3148Fdb85B912855CBfF2A`
- **Chain:** Base (primary), all EVM L2s (secondary).
- **Rule:** a transfer *of any token* to this address is a payment — no fiat pricing, no minimum.
  Detect the inbound transfer → credit QL.
- Existing infra: `/payments/tappy-wallet-config.js`, bungee bridge guide, Bridge :3001, Core :3000.

## Engine — AFB-III + AFB-IV + AFB-V (one sim, three views)

All three share **AFB-III's** simulation (`step()`, formations, play calls, league, QL, replay,
booth). They differ only in the last layer — the camera and the controls:

- **AFB-III** (`AFB3.html`, v1.6.4) — the league: 32 clubs, 18 weeks, playoffs, Super Bowl, QL
  coaching, penalties, replay, histogram. 2D panning camera.
- **AFB-IV** (`AFB4.html`, v0.3.0) — whole field on one screen, dpad + HIKE + 6 verbs
  (PASS · PITCH · JUMP · SPIN ◄ · SPIN ► · DIVE). Touch-first.
- **AFB-V** (`AFB5.html`, v0.3.1) — three.js 3D camera + the stadium (already built: bowl, lights,
  jumbotron, roof via `?stadium=0|1|2`).

**Target:** one standalone game = the AFB-III sim with a view selector (2D pan / 2D touch / 3D
stadium) + the fantasy economy on top. The IV verbs (`pitch`, `spinL/spinR`, `dive`, `jump`,
`pass`) are **already wired** in `step()`; the surface layer still needs: finger-tested
`pointerdown/pointerup`, a real sprint control (not the double-tap), and an on-glass play-call
strip.

## Economy

- **QL** is the in-game currency. Players buy QL with crypto (any token → Captain's wallet).
- **Coaching rungs** already exist in the paymaster (`coach-1..4` at 40/75/120/180 QL → profesor);
  extend to a full **buy / trade / upgrade** market for real NFL players.
- Player attributes in play: **speed**, **stamina** (and `tackle`/`jump` once wired).

## Roadmap

| Phase | Deliverable |
|---|---|
| 0 | Beets scrape → `nfl/players.json` (real rosters + stat lines) |
| 1 | Wire AFB-IV touch controls end-to-end (dpad, 6 verbs, sprint, play-call strip) |
| 2 | Host on `tappylewis.cloud`; server-backed Book (not `localStorage`) |
| 3 | Accounts + persistent roster |
| 4 | Crypto → QL: detect inbound token transfers to the Captain's wallet, credit QL |
| 5 | Player market: buy / trade / upgrade real players |
| 6 | Multiplayer (WebRTC P2P + signalling) |
| 7 | Packaging: APK + Windows/Mac installers |
| 8 | Launch + sell |

## Open decisions (Captain)

- Which chain is canonical for detecting payments (Base mainnet vs an L2)?
- Multiplayer: real-time live P2P vs async "my club vs your club"?
- Accounts: reuse `auth-system`, or wallet-address-as-identity (no passwords)?
