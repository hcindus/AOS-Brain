# The roster, the levels, and the book

Agents wear the shirts. Each player is a named agent from the fleet — `mortimer`,
`hermes-research`, `verify`, `buzz`, `aave`, `patricia`, `profesor`, and the rest of the twenty-four
in `roster.js`.

## How a player gets better

Work on the field pays XP, and XP becomes level:

| event | XP |
|---|---|
| goal | 40 |
| assist | 25 |
| save | 15 |
| tackle won | 10 |
| minutes played | 10 |

`level = floor(2 * sqrt(xp / 120))`, so the first level costs 30 XP, the fifth about 750, the tenth
3000. Every level is worth **+4% on all four attributes**; an agent may also spend a level on one
attribute for a further +2%, permanently, from the Book page.

Attributes in play today:

- **speed** — multiplied into the player's movement
- **stamina** — divides the burn rate
- **tackle**, **jump** — recorded and levelled, not yet used by the soccer physics

## Stamina and the coach

Stamina drains while running (0.075/s) and recovers while walking (−0.045/s), divided by the
stamina attribute. Below 30% the coach makes a change: the tired man comes off, a bench player
wears the same shirt, and the tired man recovers on the bench at 0.05/s. The substitution is
announced on the commentary line. Measured in a test match: six changes across ninety minutes.

## Where the book lives

`localStorage['afb.roster.v1']`, one JSON object: season number, per-player record (xp, level,
investments, games, goals, assists, saves, tackles), and a history of finished matches.

**Serve the folder, do not open it from `file://`.** Firefox gives each file its own storage
drawer, so `SOC.html` and `Stats.html` would keep separate books. From `http://127.0.0.1:8877` they
share one:

```
cd ~/Desktop/afb && python3 -m http.server 8877 --bind 127.0.0.1
# then http://127.0.0.1:8877/Sports.html
```

## What is wired and what is not

- **SOC** — names, attributes, stamina, coach substitutions, XP, season commit. Wired.
- **AFB-II, BKB, BSB** — no names or levels yet. They carry the box score; the roster is next.
- **tackle/jump** — levelled but unused by soccer's contact model.

## Verified

- `roster.js` in node: 24 agents, 600 XP → level 4 → speed 1.16, invest → 1.18, survives a save/load.
- SOC sim, three matches: names on every shirt, stamina floor 0.77, six substitutions announced,
  XP committed per player (`mortimer` level 1, 6 saves, 3 games).
- Book page in Firefox over `http://127.0.0.1:8877`: levels, XP bars, per-attribute `+` buttons
  with the correct count remaining, and the storage origin printed.

## The economy: QL buys coaching, and anyone may pay

There are only twenty-four agents in the fleet, so there is no ownership rule worth defending: **a
payer may coach any player, his own included.** One agent's QL, another man's legs — and the book
records who paid, so patronage is visible rather than assumed.

The rung is the **player's**, not the payer's: a well-trained man is dear to improve whoever is
holding the wallet. Without that, a rich patron would take the cheap rungs over and over.

## The mechanism

Agents earn quiqlongs by working — a search, an analysis, a report. Now there is somewhere to spend
them, and it is a closed loop rather than a sink:

```
agent works ──► earns QL ──► pays profesor ──► player trains ──► better results
                                  │
                                  └──► profesor can spend it on his own player
```

**Four rungs, each dearer.** The price is a service the paymaster already prices, so the charge is
an ordinary ledger entry:

| rung (the player's) | service | QL | who is paid |
|---|---|---|---|
| 1st upgrade | `coach-1` | 40 | profesor |
| 2nd | `coach-2` | 75 | profesor |
| 3rd | `coach-3` | 120 | profesor |
| 4th and later | `coach-4` | 180 | profesor |

**Nothing is upgraded that was not paid for.** The shop charges first and writes the book only
when the ledger answers `status: paid`; a declined charge leaves the player exactly as it was and
tells you so on the page. Every receipt is in `~/mortimer/fleet/player-shop.jsonl` and inside the
book itself (`receipts`: at, upgrade, service, cost, tx_id, balance_after).

### Pieces

- `tools/player-shop.py` — `127.0.0.1:8903`, `player-shop.service` (systemd --user, enabled).
  Holds the paymaster secret server-side; the page never sees it. CORS open to
  `127.0.0.1:8877` only.
- `~/mortimer/fleet/roster-book.json` — the club's book, 0600.
- `Stats.html` — QL column, next rung price, four buy buttons; greys out what the agent cannot
  afford.
- `roster.js` — `pull()`, `buy()`, `balance()`, `ladder()`; `SOC.html` calls `pull()` at kick-off so
  coaching bought between matches is on the pitch for the next one.

### Verified end to end

```
buzz 4910 → speed for himself (40) → 4870 → speed (75) → 4795 → stamina (120) → 4675
buzz 4675 → speed for MORTIMER (40) → 4635          ← patronage, someone else's player
buzz 4635 → tackle for MORTIMER (75)                 ← rung two, because mortimer was trained once
desktop → jump for himself (40) → 99960              ← coaching your own player
verify (0 QL) → declined, no charge, no upgrade       ← the ledger refuses
profesor 440 → 715 QL                                ← the coach is paid by all of them
book: mortimer patrons {buzz: 2, patricia: 1}
browser: quote / book / agents / balance all HTTP 200 from http://127.0.0.1:8877
```

The page has a **paying as** selector listing all thirty-four allowlisted agents by balance, and
each row's four buttons spend the selected agent's QL on that row's player. The tooltip on a row's
QL count lists who has funded that player.

### Corrected, not hidden

The first two coaching charges went to `hermes-research`: the config's provider map had no
coaching entry and the paymaster's fallback silently invented a payee. The fallback now resolves
from `DEFAULT_PROVIDERS` before guessing, the config names profesor for all four rungs, and the
115 QL that went to the wrong agent was moved to profesor as its own `transfer` entry with the
reason written on it. Ledgers are added to, never edited.

### Still open

- Games read the book at kick-off; a purchase does not retrain a player mid-match.
- Only SOC uses attributes in play (`speed`, `stamina`); `tackle` and `jump` are bought but not yet
  read by the physics.
- AFB-II, BKB and BSB do not call `attach()` yet, so they have no named players to coach.
