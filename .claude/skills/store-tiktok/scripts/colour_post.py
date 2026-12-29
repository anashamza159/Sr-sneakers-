"""'<COLOUR> BOOTS' carousel (SR's own GOLD/PINK BOOTS format, made again as BLACK and BLUE boots):
1 title + jumping silhouette on a radial gradient, 2 adidas 2x4, 3 Nike 2x4, 4 'All I have' wallet meme (copied from the
reference), 5 store-style grid of 12 boots with name + price and a 'no problem' caption.
The silhouette and the adidas / Nike logos are cut out of the reference (never drawn).

usage: BRAND=srsneakers WORK=... python3 -I colour_post.py spec.json
spec = {"ref": "<dl dir of a GOLD/PINK BOOTS post: img0..img4>", "out": "<out dir>", "word": "BLACK",
        "c0": [250,250,250], "c1": [170,170,175],               # gradient centre / edge colour
        "adidas": [8 indexes], "nike": [8 indexes], "grid": [12 indexes],
        "store_band": true,                                     # true: keep the reference's top band (caption + sticker) on slide 5
        # other languages (defaults = English reference):
        "title": ["PINKE", "SCHUHE"],                           # slide-1 lines (default [word, "BOOTS"])
        "wallet": {"text": "Mehr hab ich nicht", "emoji": "1f972", "box": [90, 190, 520, 300], "y": 245, "size": 50},
                                                                # whites out box on the wallet slide, writes the caption there
        "store_text": "kein Problem", "store_emoji": "1fae1"}
Sizes follow the reference (1428x2176 slides, 1290x1502 store slide)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from picks import *
from sticker import silhouette

def radial(w, h, c0, c1):
    yy, xx = np.mgrid[:h, :w]; r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * .45) / (h / 2)) ** 2) / 1.3
    t = np.clip(r, 0, 1)[..., None] ** 1.2; img = np.array(c0) * (1 - t) + np.array(c1) * t
    return Image.fromarray(np.clip(img + np.random.default_rng(0).normal(0, 1, img.shape), 0, 255).astype(np.uint8))
def dark_alpha(im, thr=90):
    a = np.array(im.convert("L")); al = np.clip((thr + 40 - a.astype(int)) * 255 / 80, 0, 255).astype(np.uint8)
    out = Image.new("RGBA", im.size, (0, 0, 0, 255)); out.putalpha(Image.fromarray(al)); return out.crop(out.getbbox())
def wrap(d, t, f, wmax):
    o, cur = [], ""
    for w_ in t.split():
        if d.textlength((cur + " " + w_).strip(), font=f) <= wmax: cur = (cur + " " + w_).strip()
        else: o.append(cur); cur = w_
    return o + [cur]

if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); K = S["ref"]; O = S["out"]; os.makedirs(O, exist_ok=True); cat = catalog()
    c0, c1 = S["c0"], S["c1"]
    ref0 = Image.open(f"{K}/img0.jpg").convert("RGB")
    SIL = silhouette(ref0.crop((250, 820, 1150, 1810)))
    ADI = dark_alpha(Image.open(f"{K}/img1.jpg").convert("RGB").crop((520, 250, 900, 520)))
    NIK = dark_alpha(Image.open(f"{K}/img2.jpg").convert("RGB").crop((520, 250, 900, 520)))
    cv = radial(1428, 2176, c0, c1); d = ImageDraw.Draw(cv); f = inter("ExtraBold", 200)
    for t, y in zip(S.get("title", [S["word"], "BOOTS"]), (513, 737)):
        ft = f; sz = 200
        while d.textlength(t, font=ft) > 1300: sz -= 8; ft = inter("ExtraBold", sz)
        d.text((709, y), t, font=ft, fill="black", anchor="mm", stroke_width=9, stroke_fill="white")
    cv.paste(SIL, (358, 855), SIL); cv.save(f"{O}/slide1.jpg", quality=95)
    for n, (lg, ks) in enumerate(((ADI, S["adidas"]), (NIK, S["nike"]))):
        cv = radial(1428, 2184, c0, c1); cv.paste(lg, (714 - lg.width // 2, 375 - lg.height // 2), lg)
        for i, k in enumerate(ks):
            r, c = divmod(i, 2); paste_c(cv, fit(cut(prod(cat, k)), 540, 230), [376, 1030][c], [802, 1126, 1462, 1788][r], shadow=.3, off=(0, 18), blur=12)
        cv.save(f"{O}/slide{n + 2}.jpg", quality=95)
    w4 = Image.open(f"{K}/img3.jpg").convert("RGB")
    if S.get("wallet"):
        wl = S["wallet"]; ImageDraw.Draw(w4).rectangle(wl["box"], fill=w4.getpixel((wl["box"][0], wl["box"][1])))
        tt_text(w4, wl["text"], wl.get("cx", (wl["box"][0] + wl["box"][2]) // 2), wl["y"], wl.get("size", 50), emos=(wl["emoji"],) if wl.get("emoji") else (), sw=5)
    w4.save(f"{O}/slide4.jpg", quality=95)
    J = var_font("Jost", 34, 400); JP = var_font("Jost", 26, 400)
    cv = Image.new("RGB", (1290, 1502), "white"); d = ImageDraw.Draw(cv)
    if S.get("store_band", True): cv.paste(Image.open(f"{K}/img4.jpg").convert("RGB").crop((0, 0, 1290, 300)), (0, 0)); rows = (310, 720, 1130)
    else: rows = (40, 560, 1080)
    for i, k in enumerate(S["grid"]):
        r, c = divmod(i, 4); x = 40 + c * 310; y = rows[r]
        paste_c(cv, fit(cut(prod(cat, k)), 250, 140), x + 125, y + 90, shadow=0)
        ls = wrap(d, prod(cat, k)["t"], J, 240)
        for j, l in enumerate(ls): d.text((x, y + 215 + j * 50), l, font=J, fill=(25, 25, 25), anchor="lm")
        d.text((x, y + 215 + len(ls) * 50), price_str(prod(cat, k)["price"]), font=JP, fill=(60, 60, 60), anchor="lm")
    if not S.get("store_band", True): tt_text(cv, S.get("store_text", "no problem"), 645, 735, 96, emos=(S.get("store_emoji", "1fae1"),))
    cv.save(f"{O}/slide5.jpg", quality=95); print("ok", O)
