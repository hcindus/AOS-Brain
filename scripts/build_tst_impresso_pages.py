#!/usr/bin/env python3
"""
Build TST Impresso product pages (new vendor) + catalog/vendor/search-index updates.

Products:
  - 91192  9.5 x 11  2-ply White/Canary Computer Paper (carbonless)
  - 9714   9.5 x 11  1-part perforated Computer Paper (bond)

Pricing is PENDING Captain's cost info. When costs arrive, set cost/sell in the
PRODUCTS list below (and set HAS_PRICE) and re-run to update price + cart + schema.
"""
import json, os, html

WEBROOT = "/var/www/psdepot.com"
PRODUCTS_DIR = os.path.join(WEBROOT, "products")
CATEGORIES_DIR = os.path.join(WEBROOT, "categories")
CATALOG = "/root/.openclaw/workspace/datadepot/data/psdepot_catalog.json"
PAPER_CATALOG = "/root/.openclaw/workspace/paper-catalog/products-catalog.json"
VENDOR_CONTACTS = "/root/.openclaw/workspace/data/vendor_contacts.json"
SEARCH_INDEX = os.path.join(WEBROOT, "search-index.json")
BASE = "https://psdepot.com"

VENDOR_KEY = "TST_IMPRESSO"
VENDOR = {
    "email": "orders@tstimpreso.com",
    "acct": "238250",
    "entity": "TST Impresso",
    "notes": "Computer paper / continuous-form paper vendor (new, added 2026-12-18). Account #238250. Orders via orders@tstimpreso.com.",
}

# sell/cost None => "Call for Pricing" until Captain supplies cost info.
PRODUCTS = [
    {
        "sku": "91192",
        "slug": "91192-2-ply-computer-paper",
        "name": "2-Ply Computer Paper",
        "title_name": "9.5 x 11 2-Ply Computer Paper (White/Yellow)",
        "spec": "9.5\" x 11\" 2-Ply Carbonless, White/Yellow, Full Page",
        "subtitle_tags": ["9.5\" x 11\"", "2-Ply White/Yellow", "Full Page"],
        "category": "Computer Paper",
        "division": "Paper",
        "cost": 55.09,
        "sell": 110.00,
        "pack": "case",
        "features": [
            "2-ply carbonless (white/yellow)",
            "9.5\" x 11\" continuous feed",
            "Full page — no mid-perforation",
            "Pin-feed tractor drive",
            "Instant copies — no carbon sheet",
            "For dot-matrix / impact printers",
        ],
        "desc_blocks": [
            ("2-Ply Carbonless Computer Paper", "TST Impresso item #91192 is a 9.5\" x 11\" continuous-feed, 2-ply carbonless computer paper with a white original and yellow copy — full page, with no mid-form perforation. It's the dependable choice for multi-part invoices, work orders, statements, and any form where you need an instant duplicate on the same pass through your impact printer."),
            ("Why 2-Ply Carbonless", "<ul><li><strong>Instant duplicates:</strong> White top sheet + yellow copy produce a clean second copy without the mess of carbon paper.</li><li><strong>Continuous feed:</strong> Pin-feed tractor margins keep forms aligned and jam-free through high-volume print runs.</li><li><strong>Full page:</strong> A full 11\" form with no middle perforation, ideal for longer documents.</li></ul>"),
            ("Common Applications", "<ul><li>Invoices and statements</li><li>Work orders and service tickets</li><li>Shipping manifests and bills of lading</li><li>Multi-part forms for accounting and dispatch</li></ul>"),
        ],
        "specs": [
            ("SKU", "91192"),
            ("Product Type", "2-Ply Carbonless Computer Paper"),
            ("Size", "9.5\" x 11\""),
            ("Plies", "2 (White / Yellow)"),
            ("Perforation", "Full page (no mid-perf)"),
            ("Feed", "Continuous pin-feed"),
            ("Printer Type", "Dot-matrix / impact"),
            ("Vendor", "TST Impresso"),
        ],
    },
    {
        "sku": "9714",
        "slug": "9714-1-part-perf-computer-paper",
        "name": "1-Part Perforated Computer Paper",
        "title_name": "9.5 x 11 1-Part Perforated Computer Paper (White)",
        "spec": "9.5\" x 11\" 1-Part Bond, White, Perforated in Middle",
        "subtitle_tags": ["9.5\" x 11\"", "1-Part White Bond", "Perforated in Middle"],
        "category": "Computer Paper",
        "division": "Paper",
        "cost": 51.95,
        "sell": 104.00,
        "pack": "case",
        "features": [
            "Single-ply white bond paper",
            "9.5\" x 11\" continuous feed",
            "Perforated in the middle",
            "Pin-feed tractor drive",
            "Bright, high-contrast printing",
            "For dot-matrix / impact printers",
        ],
        "desc_blocks": [
            ("1-Part Perforated Computer Paper", "TST Impresso item #9714 is a 9.5\" x 11\" continuous-feed, single-part white bond computer paper with a clean perforation down the middle — so each 11\" form tears neatly into two. It's the go-to stock for reports, documents, pick lists, and any single-copy output from your impact printer."),
            ("Why 1-Part Perforated", "<ul><li><strong>Mid-form perforation:</strong> Tears cleanly into two halves for smaller documents or dual-purpose forms.</li><li><strong>Continuous feed:</strong> Pin-feed tractor margins keep pages aligned for long, uninterrupted runs.</li><li><strong>Bright white bond:</strong> Delivers sharp, high-contrast output.</li></ul>"),
            ("Common Applications", "<ul><li>Reports and document printing</li><li>Pick lists and packing slips</li><li>Inventory and production logs</li><li>General single-copy forms</li></ul>"),
        ],
        "specs": [
            ("SKU", "9714"),
            ("Product Type", "1-Part Bond Computer Paper"),
            ("Size", "9.5\" x 11\""),
            ("Plies", "1 (White Bond)"),
            ("Perforated", "Yes — in the middle"),
            ("Feed", "Continuous pin-feed"),
            ("Printer Type", "Dot-matrix / impact"),
            ("Vendor", "TST Impresso"),
        ],
    },
]

def esc(t):
    return html.escape(str(t), quote=True)

# Reuse the exact CSS from the existing PF-230 standard page.
_PF230 = os.path.join(PRODUCTS_DIR, "pf-230-phenol-free-thermal-paper.html")
_src = open(_PF230).read()
_css_start = _src.index("<style>") + len("<style>")
_css_end = _src.index("</style>")
CSS = _src[_css_start:_css_end]

def product_page(p):
    slug = p["slug"]
    url = f"{BASE}/products/{slug}.html"
    title = f"{p['title_name']} | Performance Supply Depot LLC"
    desc = f"{p['name']} — {p['spec']}. Continuous-feed computer paper from Performance Supply Depot LLC. Fast shipping across the US."
    keywords = f"{p['name']}, {p['spec']}, computer paper, continuous form, dot matrix paper, Performance Supply Depot"
    image = f"{BASE}/assets/images/products/{slug}.jpg"
    sku = p["sku"]
    sell = p.get("sell")
    cost = p.get("cost")
    has_price = sell is not None

    if has_price:
        price_html = f'<div class="price">${sell:.2f}</div>'
        price_note = "Local shipping rates applied to each order"
        cta = f'<button class="btn-primary" onclick="addToCartFromPage()" id="addToCartBtn">Add to Cart</button>'
        offer = {"@type": "Offer", "price": sell, "priceCurrency": "USD",
                 "availability": "https://schema.org/InStock"}
    else:
        price_html = '<div class="price" style="font-size:2rem;">Call for Pricing</div>'
        price_note = "Pricing available upon request — contact us for a quote"
        cta = '<a href="/contact.html" class="btn-primary" style="text-decoration:none;text-align:center;display:block;">Request Quote</a>'
        offer = {"@type": "Offer", "priceCurrency": "USD",
                 "availability": "https://schema.org/InStock",
                 "priceSpecification": {"@type": "PriceSpecification", "priceCurrency": "USD"}}

    ld = {
        "@context": "https://schema.org", "@type": "Product",
        "name": p["title_name"], "image": image, "description": desc, "sku": sku,
        "brand": {"@type": "Brand", "name": "TST Impresso"},
        "offers": offer,
        "mpn": sku, "itemCondition": "https://schema.org/NewCondition",
        "manufacturer": {"@type": "Organization", "name": "TST Impresso"},
    }
    ld_json = json.dumps(ld)

    subtitle = "".join(f"<span>{esc(t)}</span>" for t in p["subtitle_tags"])
    features = "".join(
        f'<div class="feature-item"><div class="feature-icon">\u2713</div><span class="feature-text">{esc(f)}</span></div>'
        for f in p["features"])
    desc_html = "".join(f"<h3>{esc(h)}</h3>{body}" for h, body in p["desc_blocks"])
    specs = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in p["specs"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(desc)}">
    <meta name="keywords" content="{esc(keywords)}">
    <link rel="canonical" href="{url}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(desc)}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{BASE}/assets/images/og-image.png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:image" content="{BASE}/assets/images/og-image.png">
    <link rel="icon" type="image/svg+xml" href="/favicon.svg">
    <script type="application/ld+json">{ld_json}</script>
    <style>{CSS}</style>
<script src="/js/cookie-consent.js" defer></script><script src="/js/search.js" defer></script><script src="/js/nav-dropdown.js" defer></script><script src="/js/raven-widget.js" defer></script><script src="/js/floating-cart.js" defer></script></head>
<body>
    <header style="background:#0A1A2F;color:#fff;padding:14px 0;box-shadow:0 2px 4px rgba(0,0,0,0.12);"><div style="max-width:1200px;margin:0 auto;padding:0 24px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;"><a href="/" style="font-size:23px;font-weight:800;color:#fff;text-decoration:none;line-height:1.2;">Performance<span style="color:#63b3ed;">Supply</span>Depot</a><div style="display:flex;gap:20px;flex-wrap:wrap;align-items:center;font-size:14px;"><a href="tel:888-881-6834" class="patriotic-phone" style="text-decoration:none;font-weight:700;">📞 (888) 881-6834</a><a href="tel:415-571-9724" style="color:#bee3f8;text-decoration:none;font-weight:500;">📞 (415) 571-9724</a><a href="mailto:info@psdepot.com" style="color:#bee3f8;text-decoration:none;font-weight:500;">✉️ info@psdepot.com</a><a href="/checkout.html" style="background:#c53030;color:#fff;padding:8px 16px;border-radius:20px;font-weight:600;text-decoration:none;line-height:1;">🛒 Cart (<span id="cart-count">0</span>)</a></div></div></header><nav class="main-nav" aria-label="Primary">
    <div class="container">
        <a href="/">Home</a>
        <a href="/products/index.html">Products</a>
        <a href="/blog/index.html">Blog</a>
        <a href="/services.html">Services</a>
        <a href="/testimonials.html">Testimonials</a>
        <a href="/about.html">About</a>
        <a href="/resources/faq.html">FAQ</a>
        <a href="/contact.html">Contact</a>
        <a href="/locations.html">Service Areas</a>
    </div>
</nav>    <main class="product-container">
        <div class="product-image-section">
            <img src="/assets/images/products/{slug}.jpg" alt="{esc(p['title_name'])}" loading="lazy" class="product-image" style="max-width: 300px; margin: 0 auto; display: block;">
            <p class="image-caption">{esc(p['title_name'])}</p>
        </div>

        <div class="product-info">
            <div>
                <span class="sku-badge">SKU: {esc(sku)}</span>
                <h1 class="product-title">{esc(p['title_name'])}</h1>
                <p class="product-subtitle">
                    {subtitle}
                </p>
                <div style="display: flex; align-items: center; gap: 1rem; margin-top: 1rem; padding: 0.75rem 1rem; background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%); border-radius: 8px; border: 1px solid var(--border);">
                    <div style="font-size: 0.875rem; color: var(--text-muted);">
                        <strong style="color: var(--primary);">TST Impresso</strong><br>
                        Continuous-feed computer paper
                    </div>
                </div>
            </div>

            <div class="features-section">
                <div class="features-title">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" style="vertical-align: middle;">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                    Key Features
                </div>
                <div class="features-grid">
                    {features}
                </div>
            </div>

            <div class="price-section">
                <div class="price-row">
                    {price_html}
                </div>
                <div class="price-note">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align: middle;">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                    </svg>
                    {price_note}
                </div>
                <div class="stock-status">
                    <span class="stock-dot"></span>
                    Available — Ships from Performance Supply Depot
                </div>

                <div class="quantity-selector">
                    <span class="quantity-label">Quantity:</span>
                    <div class="quantity-controls">
                        <button class="quantity-btn" onclick="updateQuantity(-1)">−</button>
                        <input type="number" class="quantity-input" id="quantity" value="1" min="1" max="100" readonly>
                        <button class="quantity-btn" onclick="updateQuantity(1)">+</button>
                    </div>
                </div>

                <div class="cta-buttons">
                    {cta}
                    <a href="tel:8888816834" class="btn-secondary" style="text-align:center;">Call for Pricing</a>
                </div>
            </div>
        </div>
    </main>

    <section class="tabs-section">
        <div class="tabs">
            <button class="tab active" onclick="showTab('description')">Description</button>
            <button class="tab" onclick="showTab('specs')">Specifications</button>
            <button class="tab" onclick="showTab('support')">Support</button>
        </div>

        <div id="description" class="tab-content">
            <div class="description-content">
                {desc_html}
            </div>
        </div>

        <div id="specs" class="tab-content" style="display: none;">
            <table class="specs-table">
                {specs}
            </table>
        </div>

        <div id="support" class="tab-content" style="display: none;">
            <div class="description-content">
                <h3>Bulk &amp; Wholesale Pricing</h3>
                <p>Computer paper is a volume item — the more you order, the better the price. We offer:</p>
                <ul>
                    <li>Multi-case discounts</li>
                    <li>Distributor and reseller pricing</li>
                    <li>Auto-replenishment for recurring needs</li>
                </ul>
                <h3>Service &amp; Support</h3>
                <ul>
                    <li>Fast shipping across the US</li>
                    <li>Compatibility guidance for your impact printer</li>
                    <li>Dedicated account support</li>
                </ul>
                <h3>Questions?</h3>
                <p>Call (888) 881-6834 or email info@psdepot.com for a quote, compatibility check, or bulk pricing.</p>
            </div>
        </div>
    </section>

    <section class="related-section">
        <h2 class="related-title">You May Also Like</h2>
        <div class="related-grid">
            <a href="/products/{PRODUCTS[0]['slug']}.html" class="related-card">
                <div class="related-sku">{PRODUCTS[0]['sku']}</div>
                <div class="related-name">{esc(PRODUCTS[0]['title_name'])}</div>
                <div class="related-price">{('$%.2f' % PRODUCTS[0]['sell']) if PRODUCTS[0]['sell'] is not None else 'Call for Pricing'}</div>
            </a>
            <a href="/products/{PRODUCTS[1]['slug']}.html" class="related-card">
                <div class="related-sku">{PRODUCTS[1]['sku']}</div>
                <div class="related-name">{esc(PRODUCTS[1]['title_name'])}</div>
                <div class="related-price">{('$%.2f' % PRODUCTS[1]['sell']) if PRODUCTS[1]['sell'] is not None else 'Call for Pricing'}</div>
            </a>
            <a href="/products/pf-230-phenol-free-thermal-paper.html" class="related-card">
                <div class="related-sku">PF-230</div>
                <div class="related-name">Phenol Free Thermal Paper 3 1/8 inch x 230 ft</div>
                <div class="related-price">$124.10</div>
            </a>
        </div>
    </section>

    <section class="footer-cta">
        <h3>Questions About {esc(p['name'])}?</h3>
        <p>Our team can help with compatibility, bulk pricing, or any other questions. Call for a free consultation.</p>
        <a href="tel:8888816834" class="phone">(888) 881-6834</a>
    </section>

    <footer style="background:#0A1A2F;color:#fff;padding:28px 24px;text-align:center;font-size:14px;"><div style="max-width:900px;margin:0 auto;"><p style="margin:0 0 10px;font-size:16px;"><strong>Performance Supply Depot LLC</strong></p><p style="margin:0 0 6px;">📞 <a href="tel:888-881-6834" class="patriotic-phone" style="text-decoration:none;font-weight:700;">(888) 881-6834</a> &nbsp;|&nbsp; 📞 <a href="tel:415-571-9724" style="color:#bee3f8;text-decoration:none;">(415) 571-9724</a> &nbsp;|&nbsp; ✉️ <a href="mailto:info@psdepot.com" style="color:#bee3f8;text-decoration:none;">info@psdepot.com</a></p><p style="margin:0 0 6px;color:#94a3b8;font-size:13px;">Authorized Dealer: <strong>SAM4S</strong> · <strong>CAS</strong> · <strong>ACM Technologies</strong> · <strong>TST Impresso</strong> · <strong>Capton</strong></p><p style="margin:0 0 10px;"><a href="/locations.html" style="color:#bee3f8;text-decoration:none;">📍 Service Areas</a> &nbsp;·&nbsp; <a href="/contact.html" style="color:#bee3f8;text-decoration:none;">📞 Contact Us</a></p><p style="margin:0;color:#64748b;font-size:12px;">© 2026 Performance Supply Depot LLC. All rights reserved. Serving California since 2005.</p></div></footer>

    <script>
        function getCart() {{
            return JSON.parse(localStorage.getItem('psdepot_cart') || '[]');
        }}
        function saveCart(cart) {{
            localStorage.setItem('psdepot_cart', JSON.stringify(cart));
            updateCartCount();
        }}
        function updateCartCount() {{
            const cart = getCart();
            const count = cart.reduce((sum, item) => sum + (parseInt(item.quantity) || 0), 0);
            const el = document.getElementById('cart-count');
            if (el) el.textContent = count;
        }}
        function addToCartFromPage() {{
            const sku = '{esc(sku)}';
            const name = '{esc(p['title_name'])}';
            const price = {('%.2f' % sell) if has_price else '0.0'};
            const qty = parseInt(document.getElementById('quantity').value) || 1;
            let cart = getCart();
            const existing = cart.find(item => item.sku === sku);
            if (existing) {{ existing.quantity += qty; }}
            else {{ cart.push({{ sku, name, price, quantity: qty }}); }}
            saveCart(cart);
            const btn = document.getElementById('addToCartBtn');
            const t = btn.textContent;
            btn.textContent = '✓ Added!';
            btn.style.background = '#48bb78';
            setTimeout(() => {{ btn.textContent = t; btn.style.background = ''; }}, 1500);
        }}
        function updateQuantity(change) {{
            const input = document.getElementById('quantity');
            let value = parseInt(input.value) + change;
            if (value < 1) value = 1;
            if (value > 100) value = 100;
            input.value = value;
        }}
        function showTab(tabName) {{
            document.querySelectorAll('.tab-content').forEach(c => c.style.display = 'none');
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.getElementById(tabName).style.display = 'block';
            event.target.classList.add('active');
        }}
        updateCartCount();
    </script>
</body>
</html>"""


def category_page(products):
    slug = "computer-paper"
    url = f"{BASE}/categories/{slug}/index.html"
    title = "Computer Paper | Performance Supply Depot LLC"
    desc = "Shop continuous-feed computer paper from Performance Supply Depot LLC. Fast shipping across the US."
    items = ""
    for p in products:
        price = f"${p['sell']:.2f}" if p["sell"] is not None else "Call for Pricing"
        items += (f'<a href="/products/{p["slug"]}.html" style="display:flex;justify-content:space-between;'
                  f'padding:12px 16px;border:1px solid var(--border);border-radius:8px;margin-bottom:10px;'
                  f'text-decoration:none;color:var(--text);background:var(--card)">'
                  f'<span><strong>{esc(p["title_name"])}</strong><br><span style="color:var(--muted);font-size:13px">{esc(p["spec"])}</span></span>'
                  f'<span style="font-weight:700;color:var(--primary)">{price}</span></a>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<style>
:root{{--primary:#0A1A2F;--accent:#d69e2e;--bg:#F8F9FA;--card:#fff;--text:#111;--muted:#718096;--border:#e2e8f0}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.6}}
.header{{background:var(--primary);color:#fff;padding:14px 24px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
.logo{{font-size:22px;font-weight:800;color:#fff;text-decoration:none}}.logo span{{color:#63b3ed}}
.header a{{color:#bee3f8;text-decoration:none;font-size:14px}}
.wrap{{max-width:1100px;margin:0 auto;padding:24px}}
h1{{font-size:26px;color:var(--primary);margin:16px 0 4px}}
.count{{color:var(--muted);font-size:14px;margin-bottom:20px}}
footer{{background:var(--primary);color:#fff;padding:24px;text-align:center;font-size:13px;margin-top:40px}}
</style>
</head>
<body>
<header class="header"><a href="/" class="logo">Performance<span>Supply</span>Depot</a>
<div style="display:flex;gap:16px"><a href="tel:888-881-6834">📞 (888) 881-6834</a><a href="mailto:info@psdepot.com">✉️ info@psdepot.com</a></div></header>
<div class="wrap">
<h1>{esc("Computer Paper")}</h1>
<p class="count">{len(products)} products</p>
{items}
</div>
<footer>Performance Supply Depot LLC &bull; 1880 Oak Point Court, Fairfield, CA 94534 &bull; (888) 881-6834</footer>
</body>
</html>"""


def update_catalog(path, products, vendor_key):
    cat = json.load(open(path))
    for p in products:
        entry = {
            "sku": p["sku"], "name": p["name"], "spec": p["spec"],
            "pack": p["pack"], "cost": p["cost"], "sell": p["sell"],
            "vendor": VENDOR["acct"], "vendor_name": vendor_key,
            "division": p["division"], "category": p["category"], "brand": "psd",
        }
        existing = next((x for x in cat["products"] if x["sku"] == p["sku"]), None)
        if existing:
            existing.update(entry)
        else:
            cat["products"].append(entry)
    json.dump(cat, open(path, "w"), indent=2)


def main():
    os.makedirs(PRODUCTS_DIR, exist_ok=True)
    os.makedirs(CATEGORIES_DIR, exist_ok=True)

    # 1. vendor contact
    vc = json.load(open(VENDOR_CONTACTS))
    vc[VENDOR_KEY] = VENDOR
    json.dump(vc, open(VENDOR_CONTACTS, "w"), indent=2)

    # 2. product pages
    for p in PRODUCTS:
        path = os.path.join(PRODUCTS_DIR, f"{p['slug']}.html")
        open(path, "w").write(product_page(p))
        print("WROTE", path)

    # 3. category page
    cdir = os.path.join(CATEGORIES_DIR, "computer-paper")
    os.makedirs(cdir, exist_ok=True)
    open(os.path.join(cdir, "index.html"), "w").write(category_page(PRODUCTS))
    print("WROTE", os.path.join(cdir, "index.html"))

    # 4. catalogs
    update_catalog(CATALOG, PRODUCTS, VENDOR_KEY)
    update_catalog(PAPER_CATALOG, PRODUCTS, VENDOR_KEY)
    print("UPDATED catalogs")

    # 5. search index
    idx = json.load(open(SEARCH_INDEX))
    urls = {e["url"] for e in idx}
    added = 0
    for p in PRODUCTS:
        url = f"{BASE}/products/{p['slug']}.html"
        if url not in urls:
            idx.append({"url": url, "title": p["title_name"],
                        "description": f"{p['name']} — {p['spec']}. Computer paper from Performance Supply Depot."})
            added += 1
    cat_url = f"{BASE}/categories/computer-paper/index.html"
    if cat_url not in urls:
        idx.append({"url": cat_url, "title": "Computer Paper | Performance Supply Depot LLC",
                    "description": "Shop continuous-feed computer paper from Performance Supply Depot LLC."})
        added += 1
    json.dump(idx, open(SEARCH_INDEX, "w"), indent=2)
    print(f"SEARCH_ADDED={added} TOTAL={len(idx)}")


if __name__ == "__main__":
    main()
