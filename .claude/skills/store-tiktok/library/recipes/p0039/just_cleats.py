"""'Just Cleats' meme (EN): cover + wallet kept from the reference (no branding), 3 colour slides with the store's boots
on the ref's pastel backgrounds, store slide 'Link In Bio 🤫'. Typo 'To Expensive' fixed."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from scipy import ndimage as ndi
R, O, SHOT = sys.argv[1:4]; SETS = [[int(x) for x in s.split(",")] for s in sys.argv[4:7]]; os.makedirs(O, exist_ok=True); cat = catalog()
Image.open(f"{R}/img0.jpg").convert("RGB").save(f"{O}/slide1.jpg", quality=94)
for n, ks in enumerate(SETS):
    cv = Image.open(f"{R}/img{n + 1}.jpg").convert("RGB"); W, H = cv.size
    bg = tuple(int(v) for v in np.array(cv)[40, 40]); ImageDraw.Draw(cv).rectangle((0, 520, W, H), fill=bg)
    for i, k in enumerate(ks):
        paste_c(cv, fit(cut(prod(cat, k)), 960, 500), 540 if i % 2 == 0 else 1620, [800, 1385, 1965, 2560][i // 2])
    cv.save(f"{O}/slide{n + 2}.jpg", quality=94)
w = Image.open(f"{R}/img4.jpg").convert("RGB"); W, H = w.size; f = np.array(w).astype(float)
y0, y1, x0, x1 = 1320, 1540, 200, 1960; g = f[y0:y1, x0:x1]; t = np.zeros((H, W), bool); t[y0:y1, x0:x1] = (g.min(2) > 205) | (g.max(2) < 70) | ((g.max(2) - g.min(2)) > 90)
t = ndi.binary_dilation(ndi.binary_opening(t), iterations=8); known = (~t).astype(float)
for sg in (3, 6, 12, 24, 48):
    num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
    ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
w = Image.fromarray(f.clip(0, 255).astype(np.uint8)); tt_text(w, "“But it’s too expensive”", W // 2, 1430, 110, emos=("1f644",), sw=9)
w.save(f"{O}/slide5.jpg", quality=94)
s = Image.open(SHOT).convert("RGB"); W, H = 2160, 2872; ty = H // 2
if "search_q" in SHOT:
    c = Image.new("RGB", (1640, 1750), "white"); c.paste(s.crop((0, 0, 1640, 560)), (0, 0)); c.paste(s.crop((0, 1230, 1640, 2420)), (0, 560))
    c = c.resize((W, int(1750 * W / 1640)), Image.LANCZOS); s = Image.new("RGB", (W, H), "white"); s.paste(c, (0, (H - c.height) // 2)); ty = int((H - c.height) / 2 + 1159 * W / 1640)
else: s = s.resize((W, int(s.height * W / s.width)), Image.LANCZOS).crop((0, 0, W, H))
tt_text(s, "Link In Bio", W // 2, ty, 170, emos=("1f92b",), sw=14); s.save(f"{O}/slide6.jpg", quality=94); print("ok")
