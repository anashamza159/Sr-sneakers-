"""Brand-page grid carousel ("ADIDAS BOOTS", "BEST LOOKING BOOTS", "BLUE FOOTBALL BOOTS", "BEST BLACK CLEATS"...).
Each grid slide keeps the reference's header band (series/brand logo such as F50, PREDATOR, the Nike swoosh) and its
background colour, and lays out the store's boots under it with an UPPERCASE name and the real price.

usage: BRAND=kicksor WORK=... python3 -I grid_post.py spec.json
spec = {
  "ref": "<download dir with img0.jpg ...>", "out": "<out dir>",
  "size": [1080, 1350],                       # optional, default keeps the reference's aspect at 1080 wide
  "slides": [
    {"copy": 0},                              # reference slide copied as it is (title + silhouette)
    {"grid": 1, "picks": [240, 445, ...], "cols": 2},   # header from ref img1, products under it
    {"store": "search_q_elite_type_product.png", "text": "LINK IN BIO", "emoji": "1f92b"}  # WORK/shots/<file>
  ]
}
Picks are catalog indexes: choose them on a contact_sheet first (see SKILL.md)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from picks import *

def header_end(ref):
    """y where the first dark band (the logo) ends and the products begin."""
    a = np.array(ref.convert("L")); d = (a < 100).sum(1); rows = np.where(d > 3)[0]
    if len(rows) == 0: return ref.height // 6
    b = []; s = p = rows[0]
    for r in rows[1:]:
        if r - p > 8: b.append((s, p)); s = r
        p = r
    b.append((s, p))
    return (b[0][1] + b[1][0]) // 2 if len(b) > 1 else b[0][1] + 20

def nice(t):
    for a, b in (("Fg", "FG"), ("Sg", "SG"), ("fg", "FG"), ("sg", "SG"), ("Ag", "AG")): t = t.replace(a, b)
    return " ".join(w if w.isupper() else w.capitalize() for w in t.split()).upper()

def wrap(d, t, f, wmax):
    o, cur = [], ""
    for w in t.split():
        if d.textlength((cur + " " + w).strip(), font=f) <= wmax: cur = (cur + " " + w).strip()
        else: o.append(cur); cur = w
    return [x for x in o + [cur] if x]

def grid_slide(cat, ref_path, ks, cols, out, size):
    W, H = size
    ref = Image.open(ref_path).convert("RGB").resize((W, H), Image.LANCZOS)
    he = header_end(ref); bg = ref.getpixel((5, H // 2))
    cv = Image.new("RGB", (W, H), bg); cv.paste(ref.crop((0, 0, W, he)), (0, 0)); d = ImageDraw.Draw(cv)
    rows = (len(ks) + cols - 1) // cols; top = he + 15; bot = H - 20; rh = (bot - top) / rows
    mx = 70 if cols == 2 else 40; cw = (W - 2 * mx) / cols
    fn = var_font("Montserrat", 25 if cols == 2 else 19, 700); fs = var_font("Montserrat", 19 if cols == 2 else 16, 600)
    for i, k in enumerate(ks):
        r, c = divmod(i, cols); cx = mx + cw * (c + .5); y0 = top + rh * r; bh = rh * .58
        paste_c(cv, fit(cut(prod(cat, k)), cw * .86, bh * .9), cx, y0 + bh * .55, shadow=.12, off=(0, 8), blur=8)
        y = y0 + bh + 14
        for l in wrap(d, nice(prod(cat, k)["t"]), fn, cw * .9)[:2]: d.text((cx, y), l, font=fn, fill=(20, 20, 20), anchor="mt"); y += fn.size * 1.15
        d.text((cx, y + 6), price_str(prod(cat, k)["price"]), font=fs, fill=(110, 110, 110), anchor="mt")
    cv.save(out, quality=95)

def store_slide(shot, out, size, text="LINK IN BIO", em="1f92b"):
    W, H = size; st = Image.open(shot).convert("RGB")
    st = st.crop((0, 0, st.width, min(st.height, int(st.width * H / W)))).resize((W, H), Image.LANCZOS)
    tt_text(st, text, W // 2, int(H * .415), int(W * .11), sw=12)
    if em: e = emoji(em, int(W * .14)); st.paste(e, (W // 2 - e.width // 2, int(H * .47)), e)
    st.save(out, quality=95)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); cat = catalog(); R = spec["ref"]; O = spec["out"]; os.makedirs(O, exist_ok=True)
    first = Image.open(f"{R}/img0.jpg"); size = tuple(spec.get("size") or (1080, round(1080 * first.height / first.width)))
    for i, s in enumerate(spec["slides"]):
        o = f"{O}/slide{i + 1}.jpg"
        if "copy" in s: Image.open(f"{R}/img{s['copy']}.jpg").convert("RGB").resize(size, Image.LANCZOS).save(o, quality=95)
        elif "grid" in s: grid_slide(cat, f"{R}/img{s['grid']}.jpg", s["picks"], s.get("cols", 2), o, size)
        elif "store" in s: store_slide(os.path.join(WORK, "shots", s["store"]), o, size, s.get("text", "LINK IN BIO"), s.get("emoji", "1f92b"))
        print(o)
