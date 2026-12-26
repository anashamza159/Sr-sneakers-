"""Pack / release post: cover (boots only) + 2x2 photo-grid slide per pack + store slide.
usage: python3 packs_post.py spec.json      (example: library/recipes/specs/packs_2026.json)
cell = [handle, image index, rotation, optional scale]; image index "0m" = image 0 mirrored (supplier photos are often
flipped: PREDATOR reads backwards), rotation is applied after the mirror; bg = [glow colour, edge colour]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from grid_post import store_slide
FONT = A + "Sansita-BlackItalic.ttf"

def backdrop(w, h, glow, edge, floor=True, seed=0):
    """Studio backdrop: spotlight behind the boot, vignette, darker floor, fine grain."""
    y, x = np.mgrid[0:h, 0:w].astype(float); g, e = np.array(glow, float), np.array(edge, float)
    t = np.exp(-(((x / w - .5) / .48) ** 2 + ((y / h - .42) / .42) ** 2))[..., None]; im = e + (g - e) * t
    if floor:
        f = 1 / (1 + np.exp(-(y / h - .74) * 60)); im *= (1 - .38 * f * (1 - .5 * (y / h - .74).clip(0) / .26))[..., None]
    im += np.random.default_rng(seed).normal(0, 3.2, (h, w, 1))
    return Image.fromarray(im.clip(0, 255).astype("uint8"))

def boot(cat, h, j, rot, box, scale=1):
    m = str(j).endswith("m"); r = cutout_url(prod(cat, h)["img"][int(str(j).rstrip("m"))], 1600)
    if m: r = r.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: r = r.rotate(rot, expand=True, resample=Image.BICUBIC); r = r.crop(r.getbbox())
    return fit(r, box[0] * scale, box[1] * scale)

def title(cv, lines, cy, size, emos=()):
    for i, l in enumerate(lines): tt_text(cv, l, cv.width // 2, int(cy + i * size * 1.15), size, sw=max(7, size // 8), font=FONT)
    if emos:
        s = int(size * 1.05); x = cv.width / 2 - len(emos) * s * 1.1 / 2; y = int(cy + len(lines) * size * 1.15 - s / 2)
        for c in emos: e = emoji(c, s); cv.paste(e, (int(x), y), e); x += s * 1.1

def pack_slide(cat, s, out, size):
    W, H = size; cv = Image.new("RGB", size, "white"); cw, ch = W // 2 - 1, H // 2 - 1
    for i, c in enumerate(s["cells"]):
        cell = backdrop(cw, ch, *s["bg"], seed=i); b = boot(cat, *c[:3], (cw * .88, ch * .66), c[3] if len(c) > 3 else 1)
        up = i < 2   # keep the boots away from the caption in the middle
        paste_c(cell, b, cw / 2, ch * (.45 if up else .56), shadow=.55, off=(0, 22), blur=20)
        cv.paste(cell, ((i % 2) * (cw + 2), (i // 2) * (ch + 2)))
    title(cv, s["title"], H / 2 - (len(s["title"]) - 1) * W * .04, int(W * .07))
    d = ImageDraw.Draw(cv); ps = {prod(cat, c[0])["price"] for c in s["cells"]}
    if len(ps) == 1:
        d.text((W / 2, H * .962), price_str(ps.pop()), font=inter("Bold", int(W * .04)), fill="white", anchor="mm", stroke_width=5, stroke_fill="black")
    cv.save(out, quality=95)

def ai_slide(cat, s, out, size):
    """Finished AI picture (WORK/ai/<file>) + caption, price of the listed products, optional logo on the cover."""
    im = Image.open(os.path.join(WORK, "ai", s["ai"])).convert("RGB"); W, H = size; k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - W) // 2, (im.height - H) // 2
    cv = im.crop((x, y, x + W, y + H))
    if s.get("logo"): logo(cv, W / 2, H * .09, W * .3, light=True)
    title(cv, s["title"], H * s["ty"] if "ty" in s else H / 2 - (len(s["title"]) - 1) * W * .04, int(W * s.get("ts", .07)), s.get("emoji", ()))
    ps = {prod(cat, h)["price"] for h in s.get("products", [])}
    if len(ps) == 1:
        ImageDraw.Draw(cv).text((W / 2, H * .962), price_str(ps.pop()), font=inter("Bold", int(W * .04)), fill="white", anchor="mm", stroke_width=5, stroke_fill="black")
    cv.save(out, quality=95)

def cover(cat, s, out, size):
    W, H = size; cv = backdrop(W, H, *s["bg"], floor=False)
    logo(cv, W / 2, H * .09, W * .3, light=True)
    for h, j, rot, x, y, k in s["boots"]: paste_c(cv, boot(cat, h, j, rot, (W * k, H * k)), W * x, H * y, shadow=.45, off=(0, 26), blur=26)
    title(cv, s["title"], H * s.get("ty", .5), int(W * .083), s.get("emoji", ())); cv.save(out, quality=95)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); cat = catalog(); O = os.path.join(WORK, spec["out"]); os.makedirs(O, exist_ok=True); size = tuple(spec["size"])
    for i, s in enumerate(spec["slides"]):
        o = f"{O}/slide{i + 1}.jpg"
        if "ai" in s and not os.path.exists(os.path.join(WORK, "ai", s["ai"])): print("missing AI picture", s["ai"]); continue
        if "ai" in s: ai_slide(cat, s, o, size)
        elif "boots" in s: cover(cat, s, o, size)
        elif "cells" in s: pack_slide(cat, s, o, size)
        elif os.path.exists(os.path.join(WORK, "shots", s["store"])): store_slide(os.path.join(WORK, "shots", s["store"]), o, size)
        else: print("missing store screenshot"); continue
        print(o)
