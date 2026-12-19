#!/usr/bin/env python3
"""
prodirect_replica_shirts.py
---------------------------
Download the Replica football shirts / t-shirts from the Pro:Direct
"Christmas Football Collection" (Clothing > Replica) and pack them into a
ZIP ready for Shopify import (no inventory tracking).

The website's "Replica" filter runs in the browser (Bloomreach search), so the
script rebuilds it from the product tags instead:
    webdept_clothing + owner_soccer + team_<club>   -> Replica clothing
    subtype_shirts / t-shirts / jerseys / poloshirts -> the shirts only

Usage:
    python prodirect_replica_shirts.py
    python prodirect_replica_shirts.py --rate 12.6 --markup 1.4 --round-to 10 --vendor "SR Sneakers"
    python prodirect_replica_shirts.py --all-replica          # also jackets, shorts, pants...
    python prodirect_replica_shirts.py --team realmadrid,fcbarcelona

Prices on the supplier are in GBP (£). Use --rate to convert to your currency
(e.g. --rate 12.6 for MAD), then --markup for your margin.

Needs supplier_to_shopify.py in the same folder, and:  pip install requests
"""

import argparse
import csv
import io
import json
import sys
import zipfile
from types import SimpleNamespace

import supplier_to_shopify as base

STORE = "https://www.prodirectsport.com"
COLLECTION = "christmas-football-collection"
SHIRT_SUBTYPES = {"shirts", "t-shirts", "jerseys", "poloshirts"}

GENDER = {"male": "Men", "female": "Women", "unisex": "Unisex"}
AGE = {"adults": "Adults", "kids": "Kids", "baby": "Baby", "infants": "Baby"}


def tag_value(tags, prefix):
    for t in tags:
        if t.startswith(prefix):
            return t[len(prefix):]
    return ""


def is_replica(p, all_replica, teams):
    tags = p["tags"]
    team = tag_value(tags, "team_")
    if "webdept_clothing" not in tags or "owner_soccer" not in tags:
        return False
    if team in ("", "none"):
        return False
    if teams and team not in teams:
        return False
    if not all_replica and tag_value(tags, "subtype_") not in SHIRT_SUBTYPES:
        return False
    return True


def clean_tags(p, team_names):
    """Turn supplier tags (team_realmadrid, gender_male...) into readable shop tags."""
    tags = p["tags"]
    out = ["Replica", "Football Shirts"]
    team = tag_value(tags, "team_")
    out.append(team_names.get(team, team.replace("-", " ").title()))
    if g := GENDER.get(tag_value(tags, "gender_")):
        out.append(g)
    if a := AGE.get(tag_value(tags, "age_")):
        out.append(a)
    sub = tag_value(tags, "subtype_")
    if sub and sub != "none":
        out.append(sub.replace("-", " ").title())
    if p["vendor"]:
        out.append(p["vendor"])
    return [t for t in out if t]


def guess_team_name(title, slug):
    """Find the club name as written in the title, e.g. 'Real Madrid' for realmadrid."""
    words = title.split()
    for i in range(len(words)):
        for j in range(i + 1, min(i + 5, len(words)) + 1):
            chunk = " ".join(words[i:j])
            if "".join(chunk.lower().split()) == slug:
                return chunk
    return ""


def main():
    ap = argparse.ArgumentParser(description="Pro:Direct Replica shirts -> Shopify ZIP")
    ap.add_argument("-o", "--output", default="replica_shirts_shopify.zip")
    ap.add_argument("--collection", default=COLLECTION, help="Collection handle on the supplier store")
    ap.add_argument("--rate", type=float, default=1.0, help="Currency rate from GBP (e.g. 12.6 for MAD)")
    ap.add_argument("--markup", type=float, default=1.0, help="Margin multiplier after conversion (1.4 = +40%%)")
    ap.add_argument("--add", type=float, default=0.0, help="Fixed amount added after conversion")
    ap.add_argument("--round-to", type=float, default=0, help="Round prices (e.g. 10)")
    ap.add_argument("--keep-cost", action="store_true", help="Fill 'Cost per item' with converted supplier price")
    ap.add_argument("--vendor", default="", help="Override vendor (default: brand, e.g. adidas / Nike)")
    ap.add_argument("--type", default="Football Shirts", help="Shopify product type")
    ap.add_argument("--category", default="", help="Shopify Product Category (optional)")
    ap.add_argument("--status", default="active", choices=["active", "draft"])
    ap.add_argument("--all-replica", action="store_true", help="All replica clothing, not only shirts")
    ap.add_argument("--team", default="", help="Only these teams, comma-separated (e.g. realmadrid,arsenal)")
    ap.add_argument("--no-images", action="store_true", help="Do not put image files in the ZIP")
    args = ap.parse_args()

    teams = {t.strip().lower() for t in args.team.split(",") if t.strip()}

    print(f"Downloading collection '{args.collection}' ...")
    products = base.scrape_shopify(STORE, f"/collections/{args.collection}")
    print(f"Fetched {len(products)} products")

    products = [p for p in products if is_replica(p, args.all_replica, teams)]
    print(f"Kept {len(products)} replica {'products' if args.all_replica else 'shirts'}")
    if not products:
        sys.exit("No products matched. Check --collection / --team.")

    team_names = {}
    for p in products:
        slug = tag_value(p["tags"], "team_")
        if slug not in team_names:
            name = guess_team_name(p["title"], slug)
            if name:
                team_names[slug] = name
    for p in products:
        p["supplier_tags"] = p["tags"]
        p["tags"] = clean_tags(p, team_names)
        # Pro:Direct handles end with a long colour/stock code; keep them unique but shorter
        p["handle"] = p["handle"][:200]

    opts = SimpleNamespace(
        markup=args.rate * args.markup, add=args.add, round_to=args.round_to,
        keep_cost=False, vendor=args.vendor, type=args.type, category=args.category,
        status=args.status, extra_tags=[],
    )
    rows = base.build_rows(products, opts)

    if args.keep_cost:  # cost = supplier price converted to your currency
        by_sku = {v["sku"]: v["price"] for p in products for v in p["variants"]}
        for r in rows:
            price = by_sku.get(r["Variant SKU"])
            if r["Variant SKU"] and price:
                r["Cost per item"] = f"{float(price) * args.rate:.2f}"

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=base.SHOPIFY_COLUMNS)
    w.writeheader()
    w.writerows(rows)

    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("shopify_products.csv", buf.getvalue().encode("utf-8-sig"))
        zf.writestr("products_full.json", json.dumps(products, ensure_ascii=False, indent=2))
        n_img = 0
        if not args.no_images:
            print("Downloading images (this can take a few minutes) ...")
            n_img = base.download_images(products, zf)
        zf.writestr("README.txt", (
            "1) Shopify Admin > Products > Import\n"
            "2) Upload shopify_products.csv (unzipped)\n"
            "3) Images are imported automatically from their URLs; images/ is a backup copy.\n"
            "Inventory: not tracked, products can always be sold.\n"
        ))

    print(f"\nDone -> {args.output}")
    print(f"  {len(products)} products, {len(rows)} CSV lines, {n_img} images")


if __name__ == "__main__":
    main()
