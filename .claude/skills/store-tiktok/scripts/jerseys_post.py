"""'Top 5 <...> Jerseys You Need' carousel: cover + one slide per shirt, each a 2x2 collage of the shirt's own store
photos (flat, close-up, worn, back) with its name in TikTok caption style across the middle.

usage: BRAND=kicksor WORK=... python3 -I jerseys_post.py spec.json
spec = {"out": "<dir>", "title": ["Top 5 Jerseys", "You Need"], "title_emojis": ["1f525"],
        "cover": [59, 2],                                  # [shirt index, photo index] used full-bleed for the cover
        "shirts": [[42, "Argentina 2026 x Messi|Authentic Shirt"], ...],   # '|' = line break
        "photos": [0, 4, 1, 3], "size": [1080, 1350]}"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def crop_fill(im, w, h):
    s = max(w / im.width, h / im.height); im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    x = (im.width - w) // 2; y = (im.height - h) // 2; return im.crop((x, y, x + w, y + h))
if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); O = S["out"]; os.makedirs(O, exist_ok=True); cat = catalog(); W, H = S.get("size", [1080, 1350])
    k, j = S["cover"]; cov = crop_fill(fetch_url(prod(cat, k)["img"][j], 1500).convert("RGB"), W, H); t = S["title"]
    for i, line in enumerate(t):
        tt_text(cov, line, W // 2, int(H * .47) + i * int(H * .078), int(W * .085), emos=tuple(S.get("title_emojis", [])) if i == len(t) - 1 else (), sw=8)
    cov.save(f"{O}/slide1.jpg", quality=95)
    for n, (k, name) in enumerate(S["shirts"]):
        imgs = prod(cat, k)["img"]; cv = Image.new("RGB", (W, H), "white"); tw, th = W // 2 - 2, H // 2 - 2
        for q, jj in enumerate(S.get("photos", [0, 4, 1, 3])):
            cv.paste(crop_fill(fetch_url(imgs[min(jj, len(imgs) - 1)], 1000).convert("RGB"), tw, th), ((q % 2) * (tw + 4), (q // 2) * (th + 4)))
        for li, line in enumerate(name.split("|")): tt_text(cv, line, W // 2, int(H * .474) + li * int(H * .058), int(W * .06), sw=6)
        cv.save(f"{O}/slide{n + 2}.jpg", quality=95)
    print("ok", O)
