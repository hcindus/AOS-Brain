# CaliPOS Scrape — Evidence Log (assembled 2026-12-14)

## Verdict: CONFIRMED catalog scrape
CaliPOS (`cali-pos.com`) copied Performance Supply Depot's product data verbatim —
**part numbers, prices, AND descriptions** — including internal SKUs that are unique to
our catalog. This is not "inspired by" — it is a copy.

## A. Copy-match evidence (9-for-9, definitive)

| Our part # | Their SKU | Price (ours = theirs) | Verdict |
|---|---|---|---|
| `54-230` | `54-230-epson-thermal` | $99.00 | description copied incl. our "$99.00/case" tail |
| `PF-230` | `pf-230-phenol-free-thermal-paper` | $124.10 | word-for-word |
| `62245` | `62245-erc-ribbons` | $42.00 | word-for-word |
| `67240` | `67240-star-ribbons` | $52.00 | word-for-word |
| `15-157` | `15-157-2-1-4-x-230-thermal` | $82.00 | |
| `15-160` | `15-160-2-1-4-x-60-thermal` | $39.00 | |
| `15-185` | `15-185-2-1-4-x-85-thermal` | $39.00 | |
| `15-350` | `15-350-2-1-4-x-50-thermal` | $22.95 | |
| `15-741` | `15-741-credit-card-paper` | $39.00 | |

Their SKU scheme is literally `{our_internal_part_number}-{slug}`. No independent
operator lands on "54-230", "67240", or "$124.10" with identical copy.

### Fractional-price tell
Both sites carry the same non-round prices: `$848.33`, `$898.33`, `$131.67`, `$196.67`,
`$151.67`, `$478.33`. These come from our wholesale × markup formula, not round retail
pricing. Their `SPS-320` = `$848.33` matches our `ER-945 Dual-Station` = `$848.33`.

## B. Likely leak vector: public catalog files

`https://psdepot.com/catalog.csv` (37,336 bytes) and
`https://psdepot.com/products.json` (11,548 bytes) both return **HTTP 200** and are
**not excluded** in `robots.txt`. These are the raw data dump — part number, price,
description — downloadable in one request. This is almost certainly how the data was
lifted (no sophisticated scraping required).

### Remediation
- Move `catalog.csv` + `products.json` out of the web root (or behind the API).
- Add them to `robots.txt` `Disallow:` and add a `noindex` header.
- Serve catalog via the existing API only.

## C. Server access-log review (Dec 12–13)

Most `catalog.csv` / `products.json` / `sitemap.xml` hits are legitimate crawlers:
- `74.7.227.50` — GPTBot (openai.com)
- `216.73.216.175` — ClaudeBot (anthropic) — hit sitemap 4× on Dec 12
- `52.167.144.205` / `40.77.167.x` / `157.55.39.54` — bingbot
- `66.249.65.134` — Googlebot
- `142.44.220.160` / `15.235.96.41` — AhrefsBot
- `149.56.150.5` — Dataprovider.com
- `159.195.198.163` — LeadGenCheck/1.0

### Suspicious (not clearly attributable)
- `83.99.206.87` / `83.99.206.138` — UA `GeedoShopProductFinder` (Chrome 142).
  Probed `/robots.txt`, `/sitemap.xml`, `/wp-sitemap.xml`, `/sitemap_index.xml` (404s),
  then crawled the whole site (games, brain, cabaret pages). Generic e-commerce
  scraper; **not** clearly CaliPOS-specific.

## D. Conclusion for legal posture
1. **Copy is proven** (part numbers + prices + verbatim descriptions = our data).
2. **Leak vector is our own public `catalog.csv` / `products.json`** — fix immediately.
3. **Attribution to a specific actor via logs is inconclusive** (mostly legit bots).
4. Recommend: (a) secure the catalog files now, (b) hold the C&D in reserve per Captain,
   (c) out-execute (auto-ship + Stripe + AI messaging) as the primary response.
