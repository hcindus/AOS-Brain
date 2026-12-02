#!/usr/bin/env python3
"""
Fix the cart system across all generated product + category pages under
/var/www/psdepot.com so every item adds to the SAME localStorage cart
('psdepot_cart') used by the main page and checkout.html.

Root cause: generated pages used `<a href="/checkout.html?sku=X">Add to Cart</a>`
(a navigation link, not an add-to-cart) and had no cart count in the header.

Fix: replace with a real addToCart() button that writes {sku,name,price,quantity}
into psdepot_cart, add a live cart count in the header, and inject the cart JS.
"""
import os, re, json, html as H

WEBROOT = "/var/www/psdepot.com"
PRODUCTS = os.path.join(WEBROOT, "products")
CATEGORIES = os.path.join(WEBROOT, "categories")

CART_JS = """
<script>
function psdGetCart(){try{return JSON.parse(localStorage.getItem('psdepot_cart')||'[]');}catch(e){return[];}}
function psdSave(c){localStorage.setItem('psdepot_cart',JSON.stringify(c));psdCount();}
function psdCount(){var el=document.getElementById('cart-count');if(!el)return;var c=psdGetCart();el.textContent=c.reduce(function(s,i){return s+(i.quantity||0);},0);}
function addToCart(){
  var btn=document.getElementById('addToCartBtn');
  var sku=btn&&btn.getAttribute('data-sku');
  var nameEl=document.querySelector('h1');
  var name=nameEl?nameEl.textContent.trim():'';
  var priceEl=document.querySelector('.price');
  var m=priceEl?priceEl.textContent.match(/[\\d]+(?:\\.[\\d]+)?/):null;
  var price=m?parseFloat(m[0]):0;
  if(!sku){return;}
  var c=psdGetCart();
  var ex=c.find(function(i){return i.sku===sku;});
  if(ex){ex.quantity=(ex.quantity||0)+1;}else{c.push({sku:sku,name:name,price:price,quantity:1});}
  psdSave(c);
  if(btn){var t=btn.textContent;btn.textContent='\\u2713 Added!';btn.style.background='#48bb78';setTimeout(function(){btn.textContent=t;btn.style.background='';},1500);}
}
psdCount();
</script>
"""

# Header cart link (with count) for product pages (replaces existing 🛒 Cart link)
PRODUCT_CART_HEADER = '<a href="/checkout.html" style="background:#c53030;color:#fff;padding:8px 16px;border-radius:20px;font-weight:600;text-decoration:none">🛒 Cart (<span id="cart-count">0</span>)</a>'

def patch_product(path):
    try:
        s = open(path).read()
    except Exception:
        return False
    if 'checkout.html?sku=' not in s:
        return False
    orig = s

    # 1. broken "Add to Cart" link -> working button (extract sku from ?sku=)
    def repl_btn(m):
        sku = H.unescape(m.group(1))
        return f'<button class="btn" id="addToCartBtn" data-sku="{H.escape(sku)}" onclick="addToCart()">Add to Cart</button>'
    s = re.sub(r'<a class="btn" href="/checkout\.html\?sku=([^"]+)">Add to Cart</a>', repl_btn, s)

    # 2. header cart link -> add count
    s = re.sub(r'<a href="/checkout\.html"[^>]*>🛒 Cart</a>',
               lambda m: PRODUCT_CART_HEADER, s)

    # 3. inject cart JS before </body>
    if 'psdGetCart' not in s:
        s = s.replace('</body>', CART_JS + '</body>', 1)

    if s != orig:
        open(path, "w").write(s)
        return True
    return False

def patch_category(path):
    try:
        s = open(path).read()
    except Exception:
        return False
    # only category pages (no product markup) and missing cart
    if 'cart-count' in s:
        return False
    if 'psdepot_cart' in s:
        return False
    orig = s

    # add cart link in header (after email link)
    cart_link = '<a href="/checkout.html" style="background:#c53030;color:#fff;padding:8px 16px;border-radius:20px;font-weight:600;text-decoration:none">🛒 Cart (<span id="cart-count">0</span>)</a>'
    # insert into header div (the one with tel/mailto)
    s = re.sub(r'(<div style="display:flex;gap:16px[^"]*">)',
               r'\1' + cart_link, s, count=1)

    # inject cart JS
    if 'psdGetCart' not in s:
        s = s.replace('</body>', CART_JS + '</body>', 1)

    if s != orig:
        open(path, "w").write(s)
        return True
    return False

def main():
    fixed_products = 0
    fixed_categories = 0
    for fn in os.listdir(PRODUCTS):
        if fn.endswith(".html"):
            if patch_product(os.path.join(PRODUCTS, fn)):
                fixed_products += 1
    for cat in os.listdir(CATEGORIES):
        idx = os.path.join(CATEGORIES, cat, "index.html")
        if os.path.isfile(idx):
            if patch_category(idx):
                fixed_categories += 1
    print(f"PRODUCT_PAGES_FIXED={fixed_products}")
    print(f"CATEGORY_PAGES_FIXED={fixed_categories}")

if __name__ == "__main__":
    main()
