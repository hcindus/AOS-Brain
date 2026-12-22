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

## Engine

- **Base:** `AFB4.html` (AFB - IV v0.3.0) — whole field on one screen, dpad + HIKE + 6 verbs
  (PASS · PITCH · JUMP · SPIN ◄ · SPIN ► · DIVE).
- Engine verbs (`pitch`, `spinL/spinR`, `dive`, `jump`, `pass`) are **already wired** in `step()`.
- **To wire (surface layer):** finger-test the `pointerdown/pointerup` handlers; give sprint a real
  control (not the undiscoverable double-tap); add an on-glass play-call strip (menu + number keys
  are not touch).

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
