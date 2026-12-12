# PSD 2027 Operating Plan — Sales Operations

**Prepared by:** Jordan (Sales Operations)
**Client:** Performance Supply Depot (AGI Company subsidiary)
**Basis:** 2026 Financial Snapshot (Jan 1 – Nov 30, 2026)
**Status:** Executive-ready draft

---

## Executive summary

PSD is a pure-B2B, 100%-invoice business doing **$136,769.50 net sales** across **298 orders** (avg **$458.96/order**) in Jan–Nov 2026. The business model is sound — consumables (thermal paper + ribbons ≈ **$75K**, 55% of revenue) drive repeat purchases, returns are under 1%, and 42% of collections already bypass card fees. The 2027 plan closes **four revenue leaks** that currently cost us real money:

| Leak | Size | 2027 recovery target |
|---|---|---|
| Overdue AR | ~$26,000 | $22,000 (85%) |
| Card fees (3.44% effective) | $2,908/yr | ~$1,200/yr savings |
| Declined payments | $18,358 | $12,000 (65%) |
| Feb–Mar trough | ~$795 combined | +$6,000 incremental |

The plan has three pillars — AR collections, payment-channel nudging, and reorder cadence — plus two cross-cutting fixes (seasonal trough, declined-payment recovery).

---

## Pillar 1 — AR collections cadence (recover ~$26K overdue)

**Current state:** ~$34,036 total outstanding AR across 32 invoices, of which **~$26,000 is overdue**. Overdue AR is concentrated in Jul ($11,130), Oct ($6,048), and Nov ($5,098) — nearly **85% of the overdue total** sits in three months.

### Numbered actions

1. **Tier the book by age and size.** Segment the 32 unpaid invoices into three buckets:
   - **A (large & stale, >90 days):** Jul $11,130, Oct $6,048 → highest touch, owner-level outreach.
   - **B (medium, 30–90 days):** Nov $5,098 → phone + email follow-up.
   - **C (small & fresh, <30 days):** Apr–Sep residuals (~$3,700) → automated reminders.
2. **Run a weekly cadence, not a monthly sweep.** Monday = pull the Square "Unpaid invoices" report; Tuesday = outbound calls to Tier A; Wednesday = email to Tier B; Friday = status log and escalation of anything >14 days with no response.
3. **Assign a single owner per invoice.** One named person (Jordan) owns every invoice end-to-end — no handoffs, no "nobody's account." Escalate only to Captain when a Tier-A account is >120 days with no payment plan.
4. **Offer a payment plan before writing anything off.** For the two $4K+ Jul invoices, offer 2–3 installment ACH pulls rather than all-or-nothing. Recovering 100% over 90 days beats recovering 0% now.
5. **Set a hard 30-day stop-ship rule.** No new orders ship to any account with overdue balance >30 days until a plan is in place. This is the single strongest collections lever and protects against new AR stacking on old AR.

### Projections (real numbers)

- Overdue AR to work: **$26,000**.
- Expected recovery: **$22,000 (85%)** — realistic given these are established B2B customers, not dead accounts.
- Write-off/reserve: **~$4,000** on the oldest/stale Jul balances.
- Monthly cash impact: ~**$4,400/month** recovered over a 5-month cadence (Dec–Apr).

### Gaps

- No formal collections process documented; AR is currently "whoever notices."
- Two customers (Satinder Sherfill $10,612, Yadira Calleja $3,488) were misclassified as AR but are actually **quotes** — this inflates the raw AR number and must be excluded from chase lists.
- No aging report with a "last contact" field, so we can't tell which invoices are stalled vs. never-touched.

### How we overcome

- Exclude the two quote entries ($14,100) from collections immediately — that corrects the headline from ~$34K to a true ~$20K + the $11,130 Jul block.
- Add a "last contact date + owner" column to the AR tracker so every invoice has an explicit next action.
- Start the weekly cadence Dec 1 so we bank early wins before the Q1 trough.

---

## Pillar 2 — Invoice / ACH nudging (cut the 3.44% card fee)

**Current state:** Card payments are **58% of collections ($83,525)** but carry a **3.44% effective rate** — $2,908 in fees. Check (29%), ACH (5%), and cash (2%) are fee-free and already total ~$53K (42%). The fee is keyed-entry tier, which is overpriced for a business running clean invoices.

### Numbered actions

1. **Add an ACH/check prompt to every invoice.** One line on each invoice: *"Preferred payment: ACH or check (no fee). Card payments incur a 3.44% processing fee."* Nudge at point of payment, not after.
2. **Auto-offer ACH on net-terms invoices.** Since 100% of sales are already net-terms, attach ACH instructions (routing/account) to the invoice so payment is a one-click transfer rather than a card.
3. **Migrate the 5 biggest card-spending customers first.** Top 1 customer (Robert Guerra, $8,293) and the next 4 largest card users likely represent 30%+ of card volume. Converting just these five to ACH moves the needle fastest.
4. **Renegotiate the card rate.** Target **2.9%** (standard interchange-plus for invoice B2B) from the current 3.44% keyed-entry tier. On $83K card volume, each 0.54% point = **~$450/yr** saved.
5. **Offer a small incentive for fee-free payment.** E.g., 1% off the invoice (capped) for ACH/check — still cheaper than the 3.44% card fee we'd otherwise eat.

### Projections (real numbers)

- Baseline card fee: **$2,908** at 3.44% on $83,525.
- If we shift **40% of card volume** ($33,410) to ACH/check, fees drop by ~**$1,150**.
- Renegotiating remaining card volume to 2.9% saves a further **~$270**.
- **Combined annual savings: ~$1,420/yr** (~$118/month, $1,700 over the 14-month planning horizon).

### Gaps

- No ACH/routing info printed on invoices today — customers default to card because it's the path of least resistance.
- We don't know the *per-customer* card fee, only the blended 3.44% — can't prioritize by actual dollar cost.
- ACH adoption is only 5% despite being fee-free; the channel is under-communicated.

### How we overcome

- Add a "preferred payment" block to the invoice template (one-time change, applies to all 298+ orders going forward).
- Pull a per-customer card-volume report from Square to rank who to convert first (concentrate effort on the top 10 by card spend).
- Track a simple "fee-free %" KPI monthly — target moving from 42% → 65% fee-free collections by end of 2027.

---

## Pillar 3 — Flyer / email reorder cadence (PF-230 thermal paper = #1 SKU)

**Current state:** PF-230 thermal paper is **$37,324 (27% of revenue)** — the single most important SKU, and the consumable flywheel (paper + ribbons ≈ $75K, 55%). Returning customers spend less per order ($401 vs. $531 new) because they reorder consumables. The gap: **no scheduled reorder touch** exists, so reorders are passive and we leave the $401 returning-customer spend on the table.

### Numbered actions

1. **Build a PF-230 reorder list.** From `best_customers_linked.csv` (134 customers with email/phone), flag every account that bought paper in the last 90 days and note their last purchase date.
2. **Set a 45-day reorder trigger.** Thermal paper is consumed on a predictable cycle; a 45-day email touch ("running low on PF-230?") lands just before the natural reorder window.
3. **Run a monthly email blast + a quarterly flyer drop.** Email monthly (cheap, scalable); physical flyer quarterly to the top 50 paper accounts only (higher-touch, higher-cost).
4. **Bundle the reminder.** Pair the PF-230 reminder with the ribbon SKU (62245, $7,321) — same machine, same purchase moment, higher average order.
5. **Personalize by customer.** Guerra's custom-label history ($6,000) means a one-line personalized note converts better than a generic blast. Use the 134-employee contact list for named outreach.

### Projections (real numbers)

- PF-230 baseline: **$37,324** (27% of revenue), ~$3,394/month average.
- A 45-day reorder cadence targeting a **+15% lift on paper reorders** = **~$5,600/yr** incremental.
- Bundled ribbon uplift: **+10% on ribbons** = ~$730/yr.
- **Combined reorder-cadence lift: ~$6,300/yr** (~$525/month).

### Gaps

- No reorder schedule or "last purchased" date tracked against the customer list — we can't currently trigger reminders.
- Email/phone coverage is 134 of 144 top customers (~93%) — 10 accounts are missing contact info and can't be reached.
- No A/B on email vs. flyer; we don't yet know which channel converts.

### How we overcome

- Export Square's product-purchase history joined to `best_customers_linked.csv` to build the reorder trigger list (one-time data task).
- Fill the 10 missing contacts via a quick look-up/call during the next order cycle.
- Run the first two cadence cycles as an A/B test (email-only vs. email+flyer) and lock the winner by Q2.

---

## Cross-cutting fix 1 — Feb–Mar trough (~$795 combined)

**Problem:** Jan was $8,065, but Feb ($510) and Mar ($285) collapsed — two nearly-dead months, a Q1 "dead zone."

### Actions

1. **Preload January.** Run a "stock up before year-end" campaign in Dec/Jan so paper buyers pull Q1 volume forward before the trough.
2. **Launch a Q1 reorder push in early Feb.** The 45-day cadence (Pillar 3) should fire hardest here — this is exactly when customers who bought in Dec need a touch.
3. **Convert one-time Jan buyers.** Jan's $8,065 came from a single $8,065 order (1 order). That's concentration risk — target 5+ smaller paper orders in Jan 2027 instead of betting on one whale.
4. **Offer a Q1 ACH/net-terms incentive** to smooth cash flow during the slow months.

### Projection

- Feb–Mar 2026 actual: **$795**. With a preload + Q1 reorder push, target **$6,000 combined** for Feb–Mar 2027 (still seasonally soft, but ~7.5x better).

---

## Cross-cutting fix 2 — $18,358 in declined payments

**Problem:** 13 failed card events totaling **$18,358** (largest single declines: $4,393, $3,851, $2,103). These are mostly chunky single-order declines that are recoverable with a follow-up.

### Actions

1. **Add a "card declined" auto-alert.** When Square flags a decline, trigger an immediate email + SMS ("your card was declined — can we retry or switch to ACH?").
2. **Retry with a fallback channel.** On any decline, offer ACH/check as the fallback (ties into Pillar 2 — converts a lost sale into a fee-free win).
3. **Flag repeat-decliners.** Any account with 2+ declines gets moved to a prepay/net-terms review before the next order.

### Projection

- Recoverable declined payments: **$12,000 (65%)** via a 48-hour follow-up.
- The remaining ~$6,400 is either legitimate fraud or genuinely uncollectible.

---

## 2027 monthly revenue projection

**Baseline:** Jan–Nov 2026 = $136,769.50 (~$12,434/month average). Assuming Dec 2026 adds ~$15,000, full-year 2026 lands ~**$152,000**. The 2027 plan targets **~10% organic growth** plus the leak-recovery lifts, with the trough specifically smoothed.

| Month | 2026 actual | 2027 projection | Driver |
|---|---|---|---|
| Jan | $8,065 | $11,000 | Preload campaign (fix #1) |
| Feb | $510 | $3,000 | Q1 reorder push |
| Mar | $285 | $3,000 | Q1 reorder push |
| Apr | $10,531 | $11,500 | Baseline + AR recovery cash |
| May | $13,771 | $14,000 | Reorder cadence (Pillar 3) |
| Jun | $19,551 | $20,000 | Baseline growth |
| Jul | $16,275 | $17,000 | Baseline growth |
| Aug | $14,911 | $15,500 | Baseline + ribbon bundle |
| Sep | $21,162 | $22,500 | Seasonal peak + cadence |
| Oct | $15,466 | $16,000 | Baseline growth |
| Nov | $16,242 | $17,000 | Baseline growth |
| Dec | ~$15,000 (est.) | $16,500 | Year-end stock-up |
| **Total** | **~$152,000** | **~$167,000** | **+~$15,000 (≈10%)** |

**Where the ~$15K comes from:**

| Source | Incremental |
|---|---|
| Organic growth (volume) | ~$6,000 |
| PF-230 reorder cadence (Pillar 3) | ~$5,600 |
| Ribbon bundling (Pillar 3) | ~$730 |
| Feb–Mar trough recovery (fix #1) | ~$2,200 |
| **Total** | **~$14,500** |

*(Note: AR recovery and declined-payment recovery are cash-flow wins that land as realized revenue only when actually collected — treat them as downside protection rather than top-line growth.)*

---

## KPI dashboard (track monthly)

| KPI | 2026 baseline | 2027 target |
|---|---|---|
| Net sales (full year) | ~$152,000 | $167,000 |
| PF-230 paper revenue | $37,324 (11 mo) | $45,000 |
| Fee-free collection % | 42% | 65% |
| Effective card rate | 3.44% | 2.9% |
| Overdue AR | ~$26,000 | <$8,000 |
| Declined-payment recovery | $0 | $12,000 |
| Feb–Mar combined sales | $795 | $6,000 |

---

## Immediate next steps (next 14 days)

1. Exclude the two quote entries ($14,100) from the AR chase list — correct the headline to ~$20K + Jul block.
2. Add the ACH/check prompt + routing info to the invoice template.
3. Build the PF-230 reorder trigger list from Square purchase history + `best_customers_linked.csv`.
4. Pull per-customer card-volume report to rank ACH-conversion targets (top 10 by card spend).
5. Stand up the Monday–Friday AR cadence (Pillar 1) and log first contact dates.

---

*Draft v1.0 — ready for Captain review.*
