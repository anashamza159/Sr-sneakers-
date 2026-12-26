"""Shared helpers for the multi-brand TikTok skill.
Brand: env BRAND = folder name in ../brands (kicksor, srsneakers, ...). Default kicksor.
Work folder: env WORK (default ./tiktok_work/<brand>). Run with `python3 -I`, adding the scripts folder to sys.path."""
import json, io, os, hashlib, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND_ID = os.environ.get("BRAND", "kicksor")
BRAND_DIR = os.path.join(SKILL, "brands", BRAND_ID)
if not os.path.isdir(BRAND_DIR): raise SystemExit(f"unknown BRAND={BRAND_ID}; choose one of {os.listdir(os.path.join(SKILL, 'brands'))}")
BRAND = json.load(open(os.path.join(BRAND_DIR, "brand.json")))
A = os.path.join(SKILL, "assets") + "/"          # shared fonts
WORK = os.path.abspath(os.environ.get("WORK", os.path.join("tiktok_work", BRAND_ID))); os.makedirs(WORK, exist_ok=True)
CC = os.path.join(WORK, "cutcache") + "/"; os.makedirs(CC, exist_ok=True)
INTER = "/usr/share/fonts/opentype/inter/Inter-"; TT = A + "TikTokSans.ttf"
_W = {"Thin": 100, "Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900}

def inter(style, size):
    """Inter font, e.g. inter("Black", 80) or inter("BoldItalic", 40). System OTFs when present, else the bundled variable font."""
    f = INTER + style + ".otf"
    if os.path.exists(f): return ImageFont.truetype(f, size)
    v = ImageFont.truetype(A + "Inter.ttf", size)
    try: v.set_variation_by_axes([14, _W.get(style.replace("Italic", "") or "Regular", 400)])
    except Exception: pass
    return v
def var_font(name, size, weight):
    """Bundled variable fonts: var_font("Montserrat", 30, 700), var_font("Jost", 34, 400)."""
    f = ImageFont.truetype(A + name + ".ttf", size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def catalog(refresh=False):
    """All products of the brand's Shopify store -> list of {h,t,price,cmp,img,type,vendor}. Cached in WORK/catalog.json."""
    f = os.path.join(WORK, "catalog.json")
    if os.path.exists(f) and not refresh: return json.load(open(f))
    out = []
    for pg in range(1, 20):
        u = f"{BRAND['store_url']}/products.json?limit=250&page={pg}"
        for tr in range(5):   # big pages sometimes arrive cut (IncompleteRead): retry
            try: ps = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())["products"]; break
            except Exception as e:
                if tr == 4: raise
                import time; time.sleep(2 + 3 * tr)
        if not ps: break
        for p in ps:
            v = p["variants"][0]
            out.append({"h": p["handle"], "t": p["title"], "price": v["price"], "cmp": v.get("compare_at_price"),
                        "img": [i["src"] for i in p["images"]], "type": p.get("product_type") or "", "vendor": p.get("vendor")})
    json.dump(out, open(f, "w")); return out

def price_str(p): return "€" + p.replace(".", ",")
def max_discount(cat):
    best = 0
    for p in cat:
        try:
            c, pr = float(p["cmp"] or 0), float(p["price"])
            if c > pr: best = max(best, round(100 * (1 - pr / c)))
        except Exception: pass
    return best

def fetch_url(u, w=1000):
    u = u + ("&" if "?" in u else "?") + f"width={w}"
    for tr in range(4):
        try: return Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())).convert("RGB")
        except Exception:
            if tr == 3: raise
            import time; time.sleep(2 * (tr + 1))

_RS = None
def cutout_url(u, w=1000):
    """Background-removed product image (rembg isnet-general-use), alpha thresholded, cropped. Cached."""
    global _RS
    f = CC + hashlib.md5(f"{u}|{w}".encode()).hexdigest() + ".png"
    if os.path.exists(f): return Image.open(f).convert("RGBA")
    from rembg import remove, new_session
    if _RS is None: _RS = new_session("isnet-general-use")
    r = remove(fetch_url(u, w), session=_RS).convert("RGBA")
    r.putalpha(r.split()[3].point(lambda v: 0 if v < 110 else min(255, int((v - 110) * 255 / 100))))
    r = r.crop(r.getbbox()); r.save(f); return r
def cut(p, j=0): return cutout_url(p["img"][j])

def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
def paste_c(cv, img, cx, cy, shadow=0.18, off=(10, 16), blur=12):
    x, y = int(cx - img.width / 2), int(cy - img.height / 2)
    if shadow:
        pad = int(blur * 3) + 2; m = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
        m.paste(img.split()[3].point(lambda v: int(v * shadow)), (pad, pad)); m = m.filter(ImageFilter.GaussianBlur(blur))
        cv.paste(Image.new("RGB", m.size, (0, 0, 0)), (x + off[0] - pad, y + off[1] - pad), m)
    cv.paste(img, (x, y), img); return (x, y, x + img.width, y + img.height)

def emoji(code, size, style="noto"):
    """Real emoji from the web (never drawn). code like '1f525' or '1f486_200d_2642_fe0f'."""
    f = A + f"{style}_{code}.png"
    if not os.path.exists(f):
        f = os.path.join(WORK, f"{style}_{code}.png")
        if not os.path.exists(f):
            open(f, "wb").write(urllib.request.urlopen(f"https://fonts.gstatic.com/s/e/notoemoji/latest/{code}/512.png").read())
    return Image.open(f).convert("RGBA").resize((size, size), Image.LANCZOS)

def tt_text(cv, text, cx, cy, size, emos=(), fill="white", stroke="black", sw=None, font=TT):
    """TikTok caption style: white text, black outline, optional emojis after it, centred on cx.
    Shrinks automatically so the line never leaves the canvas."""
    d = ImageDraw.Draw(cv)
    while True:
        f = ImageFont.truetype(font, size); tw = d.textlength(text, font=f); es = size; g = int(size * .12)
        total = tw + (g * 2 + len(emos) * (es + g) if emos else 0)
        if total <= cv.width - 80 or size <= 30: break
        size -= 3
    x = cx - total / 2
    d.text((x, cy), text, font=f, fill=fill, anchor="lm", stroke_width=sw or max(5, size // 11), stroke_fill=stroke)
    ex = x + tw + g * 2
    for c in emos:
        e = emoji(c, es); cv.paste(e, (int(ex), int(cy - es / 2)), e); ex += es + g

def logo(cv, cx, cy, width, light=False, kind="logo"):
    """Paste the brand logo centred at (cx, cy). kind: logo (full wordmark), mark (short mark), badge (round avatar-style).
    light=True for dark backgrounds."""
    key = "badge" if kind == "badge" else f"{kind}_{'light' if light else 'dark'}"
    im = Image.open(os.path.join(BRAND_DIR, BRAND[key])).convert("RGBA")
    im = im.resize((int(width), int(im.height * width / im.width)), Image.LANCZOS)
    cv.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im); return im.size

def footer(cv, y=None, light=False, size=44):
    d = ImageDraw.Draw(cv); y = y or cv.height - 110
    d.text((cv.width / 2, y), BRAND["domain"], font=inter("SemiBold", size),
           fill=("white" if light else (40, 40, 40)), anchor="mm")

def prod(cat, x):
    """A product by catalog index (int / "12") or by Shopify handle ("predator-elite-ft-fg-3"). Handles survive catalog
    changes, indexes do not: store handles in specs and in learn.py records."""
    if isinstance(x, int) or (isinstance(x, str) and x.isdigit()):
        i = int(x)
        if not 0 <= i < len(cat): raise SystemExit(f"product {x} not in the {BRAND_ID} catalog ({len(cat)} products)")
        return cat[i]
    for p in cat:
        if p["h"] == x: return p
    raise SystemExit(f"no product with handle {x} in the {BRAND_ID} catalog (catalog.json may be old: catalog(refresh=True))")

def handles(cat, ks): return [cat[k]["h"] for k in ks]

def boots(cat, kws=None, price=None, exclude=("tf", "futsal", "turf", " ic", "celebrating", "kids", "junior")):
    """Indexes of football boots, optionally filtered by title keywords / exact price."""
    out = []
    for k, p in enumerate(cat):
        t = " " + p["t"].lower() + " "
        if not p["img"]: continue
        if p.get("type") and BRAND.get("boot_type") and p["type"] != BRAND["boot_type"]: continue
        if any(e in t for e in exclude): continue
        if kws and not any(w in t for w in kws): continue
        if price and p["price"] != price: continue
        out.append(k)
    return out
