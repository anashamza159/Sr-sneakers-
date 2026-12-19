#!/usr/bin/env python3
"""
supplier_to_shopify.py
----------------------
Download products (e.g. goalkeeper gloves) from a supplier store and pack them
into a ZIP that is ready to import into Shopify:

    output.zip
    ├── shopify_products.csv   <- import this in Shopify Admin > Products > Import
    ├── products_full.json     <- every raw detail collected from the supplier
    └── images/<handle>/...    <- all product images (backup copy)

Inventory is NOT tracked: every variant is exported with no inventory tracker
and "continue selling when out of stock", so products never show "sold out".

Supported supplier stores:
  * Shopify stores        (uses /products.json  or /collections/<x>/products.json)
  * WooCommerce stores    (uses /wp-json/wc/store/v1/products)

Usage examples:
  python supplier_to_shopify.py https://supplier.com/collections/goalkeeper-gloves
  python supplier_to_shopify.py https://supplier.com --keywords "goalkeeper,gloves,gardien,gants"
  python supplier_to_shopify.py https://supplier.com/collections/gloves --markup 1.5 --vendor "SR Sneakers"

Requirements:  pip install requests
"""

import argparse
import csv
import io
import json
import re
import sys
import time
import zipfile
from html import unescape
from urllib.parse import urlparse, urlunparse

try:
    import requests
except ImportError:
    sys.exit("Please install requests first:  pip install requests")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
}

DEFAULT_KEYWORDS = [
    "goalkeeper", "goalie", "keeper", "gk", "glove", "gloves",
    "gardien", "gant", "gants", "portero", "guantes", "torwart", "handschuh",
    "قفاز", "قفازات", "حارس",
]

# Official Shopify product CSV columns (current template)
SHOPIFY_COLUMNS = [
    "Handle", "Title", "Body (HTML)", "Vendor", "Product Category", "Type", "Tags",
    "Published",
    "Option1 Name", "Option1 Value", "Option2 Name", "Option2 Value",
    "Option3 Name", "Option3 Value",
    "Variant SKU", "Variant Grams", "Variant Inventory Tracker",
    "Variant Inventory Qty", "Variant Inventory Policy",
    "Variant Fulfillment Service", "Variant Price", "Variant Compare At Price",
    "Variant Requires Shipping", "Variant Taxable", "Variant Barcode",
    "Image Src", "Image Position", "Image Alt Text", "Gift Card",
    "SEO Title", "SEO Description", "Variant Image", "Variant Weight Unit",
    "Cost per item", "Status",
]


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
session = requests.Session()
session.headers.update(HEADERS)


def get(url, params=None, retries=4):
    for attempt in range(retries):
        try:
            r = session.get(url, params=params, timeout=30)
            if r.status_code == 429:  # rate limited
                time.sleep(3 * (attempt + 1))
                continue
            return r
        except requests.RequestException as e:
            if attempt == retries - 1:
                print(f"  ! request failed: {url} ({e})")
                return None
            time.sleep(2 * (attempt + 1))
    return None


def slugify(text):
    text = re.sub(r"[^\w\s-]", "", (text or "").lower(), flags=re.UNICODE)
    return re.sub(r"[\s_-]+", "-", text).strip("-") or "product"


def strip_html(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def apply_price(value, markup, add, round_to):
    """Return the selling price after markup. value may be str/float/None."""
    if value in (None, ""):
        return ""
    try:
        price = float(value) * markup + add
    except (TypeError, ValueError):
        return ""
    if round_to:
        price = round(price / round_to) * round_to
    return f"{price:.2f}"


def matches_keywords(product, keywords):
    if not keywords:
        return True
    hay = " ".join([
        product.get("title", ""),
        product.get("product_type", ""),
        " ".join(product.get("tags", [])),
        strip_html(product.get("body_html", ""))[:500],
    ]).lower()
    return any(k.lower() in hay for k in keywords)


# --------------------------------------------------------------------------- #
# Scrapers -> normalised product dict
# --------------------------------------------------------------------------- #
# Normalised product format:
# {
#   handle, title, body_html, vendor, product_type, tags[list],
#   options: [ {name, values[]} ],
#   variants: [ {sku, price, compare_at_price, grams, barcode,
#                option1, option2, option3, image_src} ],
#   images:   [ {src, alt} ],
#   source_url, raw
# }

def scrape_shopify(base, path):
    """Shopify store: paginate the public products.json endpoint."""
    if "/collections/" in path:
        coll = path.split("/collections/")[1].split("/")[0]
        endpoint = f"{base}/collections/{coll}/products.json"
    else:
        endpoint = f"{base}/products.json"

    products, seen, page = [], set(), 1
    while True:
        r = get(endpoint, params={"limit": 250, "page": page})
        if not r or r.status_code != 200:
            break
        try:
            batch = r.json().get("products", [])
        except ValueError:
            break
        if not batch:
            break
        new = [p for p in batch if p.get("id") not in seen]
        print(f"  page {page}: {len(batch)} products ({len(new)} new)")
        if not new:  # store is repeating pages -> finished
            break
        for p in new:
            seen.add(p.get("id"))
            products.append(normalise_shopify(p, base))
        page += 1
        time.sleep(0.5)
    return products


def normalise_shopify(p, base):
    tags = p.get("tags", [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    images = [{"src": i.get("src", ""), "alt": i.get("alt") or ""} for i in p.get("images", [])]
    img_by_id = {i.get("id"): i.get("src") for i in p.get("images", [])}
    variants = []
    for v in p.get("variants", []):
        variants.append({
            "sku": v.get("sku") or "",
            "price": v.get("price"),
            "compare_at_price": v.get("compare_at_price"),
            "grams": v.get("grams") or 0,
            "barcode": v.get("barcode") or "",
            "option1": v.get("option1"),
            "option2": v.get("option2"),
            "option3": v.get("option3"),
            "image_src": (v.get("featured_image") or {}).get("src")
                         or img_by_id.get(v.get("image_id"), ""),
            "requires_shipping": v.get("requires_shipping", True),
            "taxable": v.get("taxable", True),
        })
    return {
        "handle": p.get("handle") or slugify(p.get("title")),
        "title": p.get("title", ""),
        "body_html": p.get("body_html") or "",
        "vendor": p.get("vendor", ""),
        "product_type": p.get("product_type", ""),
        "tags": tags,
        "options": [{"name": o.get("name"), "values": o.get("values", [])}
                    for o in p.get("options", [])],
        "variants": variants,
        "images": images,
        "source_url": f"{base}/products/{p.get('handle')}",
        "raw": p,
    }


def scrape_woocommerce(base, path):
    """WooCommerce store: public Store API (no key needed)."""
    endpoint = f"{base}/wp-json/wc/store/v1/products"
    params = {"per_page": 100}
    if "/product-category/" in path:
        slug = path.rstrip("/").split("/")[-1]
        r = get(f"{base}/wp-json/wc/store/v1/products/categories", {"per_page": 100})
        if r and r.status_code == 200:
            for c in r.json():
                if c.get("slug") == slug:
                    params["category"] = c["id"]
                    break

    products, page = [], 1
    while True:
        params["page"] = page
        r = get(endpoint, params=params)
        if not r or r.status_code != 200:
            break
        try:
            batch = r.json()
        except ValueError:
            break
        if not batch:
            break
        print(f"  page {page}: {len(batch)} products")
        for p in batch:
            products.append(normalise_woo(p, base))
        page += 1
        time.sleep(0.5)
    return products


def _woo_money(prices, key):
    val = prices.get(key)
    if val in (None, ""):
        return None
    minor = int(prices.get("currency_minor_unit", 2))
    return int(val) / (10 ** minor)


def normalise_woo(p, base):
    prices = p.get("prices", {})
    price = _woo_money(prices, "sale_price") or _woo_money(prices, "price")
    regular = _woo_money(prices, "regular_price")
    compare = regular if regular and price and regular > price else None

    attrs = [a for a in p.get("attributes", []) if a.get("has_variations")] or []
    options = [{"name": a.get("name"), "values": [t.get("name") for t in a.get("terms", [])]}
               for a in attrs][:3]

    variants = []
    if p.get("variations") and options:
        # Store API lists variation attribute combos; price is product-level here.
        for var in p["variations"]:
            vals = [a.get("value") for a in var.get("attributes", [])]
            vals += [None] * (3 - len(vals))
            variants.append({
                "sku": f"{p.get('sku') or p.get('id')}-{var.get('id')}",
                "price": price, "compare_at_price": compare, "grams": 0,
                "barcode": "", "option1": vals[0], "option2": vals[1],
                "option3": vals[2], "image_src": "",
                "requires_shipping": True, "taxable": True,
            })
    if not variants:
        options = []
        variants = [{
            "sku": p.get("sku") or "", "price": price, "compare_at_price": compare,
            "grams": 0, "barcode": "", "option1": None, "option2": None,
            "option3": None, "image_src": "", "requires_shipping": True, "taxable": True,
        }]

    return {
        "handle": p.get("slug") or slugify(p.get("name")),
        "title": unescape(p.get("name", "")),
        "body_html": p.get("description") or p.get("short_description") or "",
        "vendor": "",
        "product_type": (p.get("categories") or [{}])[0].get("name", ""),
        "tags": [t.get("name") for t in p.get("tags", [])]
                + [c.get("name") for c in p.get("categories", [])],
        "options": options,
        "variants": variants,
        "images": [{"src": i.get("src", ""), "alt": i.get("alt") or ""} for i in p.get("images", [])],
        "source_url": p.get("permalink", ""),
        "raw": p,
    }


def detect_and_scrape(url):
    parsed = urlparse(url if "://" in url else "https://" + url)
    base = urlunparse((parsed.scheme, parsed.netloc, "", "", "", ""))
    path = parsed.path

    print(f"Checking {base} ...")
    r = get(f"{base}/products.json", params={"limit": 1})
    if r and r.status_code == 200 and "products" in r.text[:200]:
        print("Detected: Shopify store")
        return scrape_shopify(base, path)

    r = get(f"{base}/wp-json/wc/store/v1/products", params={"per_page": 1})
    if r and r.status_code == 200 and r.text.strip().startswith("["):
        print("Detected: WooCommerce store")
        return scrape_woocommerce(base, path)

    sys.exit("Could not detect a Shopify or WooCommerce store at this URL. "
             "Send me the supplier link and I will adapt the script.")


# --------------------------------------------------------------------------- #
# Shopify CSV builder
# --------------------------------------------------------------------------- #
def build_rows(products, args):
    rows = []
    for p in products:
        handle = slugify(p["handle"])
        tags = list(dict.fromkeys([t for t in p["tags"] if t] + args.extra_tags))
        opts = p["options"][:3]
        # Shopify's default single-option product
        if len(p["variants"]) == 1 and (not opts or opts[0]["name"] == "Title"):
            opts = [{"name": "Title", "values": ["Default Title"]}]
            p["variants"][0]["option1"] = "Default Title"

        seo_desc = strip_html(p["body_html"])[:320]
        images = p["images"]
        n_lines = max(len(p["variants"]), len(images), 1)

        for i in range(n_lines):
            row = {c: "" for c in SHOPIFY_COLUMNS}
            row["Handle"] = handle

            if i == 0:  # product-level fields only on first line
                row.update({
                    "Title": p["title"],
                    "Body (HTML)": p["body_html"],
                    "Vendor": args.vendor or p["vendor"],
                    "Product Category": args.category,
                    "Type": args.type or p["product_type"],
                    "Tags": ", ".join(tags),
                    "Published": "TRUE",
                    "Gift Card": "FALSE",
                    "SEO Title": p["title"][:70],
                    "SEO Description": seo_desc,
                    "Status": args.status,
                })

            if i < len(p["variants"]):
                v = p["variants"][i]
                for n in range(3):
                    if n < len(opts):
                        if i == 0:
                            row[f"Option{n+1} Name"] = opts[n]["name"]
                        row[f"Option{n+1} Value"] = v.get(f"option{n+1}") or ""
                price = apply_price(v["price"], args.markup, args.add, args.round_to)
                compare = apply_price(v["compare_at_price"], args.markup, args.add, args.round_to)
                if compare and price and float(compare) <= float(price):
                    compare = ""
                row.update({
                    "Variant SKU": v["sku"],
                    "Variant Grams": int(float(v.get("grams") or 0)),
                    # ---- NO INVENTORY: not tracked, always sellable ----
                    "Variant Inventory Tracker": "",
                    "Variant Inventory Qty": "",
                    "Variant Inventory Policy": "continue",
                    "Variant Fulfillment Service": "manual",
                    "Variant Price": price,
                    "Variant Compare At Price": compare,
                    "Variant Requires Shipping": "TRUE" if v.get("requires_shipping", True) else "FALSE",
                    "Variant Taxable": "TRUE" if v.get("taxable", True) else "FALSE",
                    "Variant Barcode": v.get("barcode", ""),
                    "Variant Image": v.get("image_src") or "",
                    "Variant Weight Unit": "kg",
                    "Cost per item": f"{float(v['price']):.2f}" if args.keep_cost and v["price"] else "",
                })

            if i < len(images):
                row["Image Src"] = images[i]["src"]
                row["Image Position"] = i + 1
                row["Image Alt Text"] = images[i]["alt"] or p["title"]

            rows.append(row)
    return rows


def download_images(products, zf):
    total = 0
    for p in products:
        handle = slugify(p["handle"])
        for idx, img in enumerate(p["images"], 1):
            src = img["src"]
            if not src:
                continue
            if src.startswith("//"):
                src = "https:" + src
            r = get(src)
            if r and r.status_code == 200:
                ext = (urlparse(src).path.rsplit(".", 1)[-1] or "jpg")[:4].lower()
                if ext not in ("jpg", "jpeg", "png", "webp", "gif", "avif"):
                    ext = "jpg"
                zf.writestr(f"images/{handle}/{idx:02d}.{ext}", r.content)
                total += 1
    return total


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Supplier store -> Shopify import ZIP")
    ap.add_argument("url", help="Supplier store or collection URL")
    ap.add_argument("-o", "--output", default="goalkeeper_gloves_shopify.zip")
    ap.add_argument("--keywords", default=None,
                    help="Comma-separated keywords to keep (default: goalkeeper/gloves words). "
                         "Use --keywords '' to keep ALL products of the URL.")
    ap.add_argument("--markup", type=float, default=1.0,
                    help="Multiply supplier price by this (e.g. 1.5 = +50%%)")
    ap.add_argument("--add", type=float, default=0.0, help="Add a fixed amount to each price")
    ap.add_argument("--round-to", type=float, default=0,
                    help="Round price to a multiple (e.g. 10 -> 299.00 becomes 300.00)")
    ap.add_argument("--keep-cost", action="store_true",
                    help="Put supplier price in 'Cost per item' column")
    ap.add_argument("--vendor", default="", help="Override vendor name (e.g. your brand)")
    ap.add_argument("--type", default="Goalkeeper Gloves", help="Shopify product type")
    ap.add_argument("--category", default="", help="Shopify Product Category (optional)")
    ap.add_argument("--tags", default="goalkeeper gloves", help="Extra tags, comma-separated")
    ap.add_argument("--status", default="active", choices=["active", "draft"])
    ap.add_argument("--no-images", action="store_true", help="Do not download image files into the ZIP")
    args = ap.parse_args()

    args.extra_tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    if args.keywords is None:
        keywords = DEFAULT_KEYWORDS if "/collections/" not in args.url \
            and "/product-category/" not in args.url else []
    else:
        keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]

    products = detect_and_scrape(args.url)
    print(f"Fetched {len(products)} products")
    products = [p for p in products if matches_keywords(p, keywords)]
    print(f"Kept {len(products)} products after keyword filter")
    if not products:
        sys.exit("No products found. Try a collection URL or --keywords ''.")

    rows = build_rows(products, args)

    csv_buf = io.StringIO()
    w = csv.DictWriter(csv_buf, fieldnames=SHOPIFY_COLUMNS)
    w.writeheader()
    w.writerows(rows)

    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as zf:
        # utf-8-sig so Arabic/French text opens correctly in Excel too
        zf.writestr("shopify_products.csv", csv_buf.getvalue().encode("utf-8-sig"))
        zf.writestr("products_full.json",
                    json.dumps(products, ensure_ascii=False, indent=2))
        n_img = 0
        if not args.no_images:
            print("Downloading images ...")
            n_img = download_images(products, zf)
        zf.writestr("README.txt", (
            "1) Shopify Admin > Products > Import\n"
            "2) Upload shopify_products.csv (unzipped)\n"
            "3) Images are imported automatically from their URLs.\n"
            "   The images/ folder is a backup copy.\n"
            "Inventory: not tracked, products can always be sold.\n"
        ))

    print(f"\nDone -> {args.output}")
    print(f"  {len(products)} products, {len(rows)} CSV lines, {n_img} images")


if __name__ == "__main__":
    main()
