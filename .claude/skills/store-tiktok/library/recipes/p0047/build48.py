"""SR's own 'This summer' -> new angle (EN): me+you boots on the cover swapped to blue + red, 'you: 🩵🫧' blue stack,
'Me: 🔥❤️' red stack, wallet kept, store 'don't worry 😌'."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from scipy import ndimage as ndi
R, O, SHOT = sys.argv[1:4]; os.makedirs(O, exist_ok=True); cat = catalog()
BLUE, RED = [323, 377, 270, 150, 109], [240, 228, 313, 314, 542]
cv = Image.open(f"{R}/img0.jpg").convert("RGB"); f = np.array(cv).astype(float); H, W = f.shape[:2]
t = np.zeros((H, W), bool); t[430:590, 232:480] = True; g = f[430:590, 232:480].astype(int)
t[430:590, 232:480] = (np.abs(g - np.median(f[400:430, 232:480].reshape(-1, 3), 0)).sum(2) > 45) | (g.max(2) - g.min(2) > 30)
t = ndi.binary_dilation(t, iterations=6) & np.pad(np.ones((160, 248), bool), ((430, H - 590), (232, W - 480)))
known = (~t).astype(float)
for sg in (4, 10, 24, 48):
    num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
    ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
g = f.astype(int); box = np.zeros((H, W), bool)
for (x0, y0, x1, y1) in ((300, 140, 770, 240), (640, 330, 820, 410), (60, 550, 310, 630)): box[y0:y1, x0:x1] = True
wh = (g.min(2) > 215) & box; bk = (g.max(2) < 60) & box
t = (wh & ndi.binary_dilation(bk, iterations=6)) | (bk & ndi.binary_dilation(wh, iterations=6)); t = ndi.binary_dilation(ndi.binary_closing(t, iterations=2), iterations=4)
known = (~t).astype(float)
for sg in (3, 6, 12, 24, 48):
    num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
    ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
cv = Image.fromarray(f.clip(0, 255).astype(np.uint8))
tt_text(cv, "Cet été", 535, 190, 66, sw=7); tt_text(cv, "eux :", 730, 370, 46, sw=6); tt_text(cv, "toi+moi :", 180, 590, 46, sw=6)
paste_c(cv, fit(cut(prod(cat, BLUE[0])).transpose(Image.FLIP_LEFT_RIGHT), 160, 80), 322, 478, shadow=.45, off=(0, 8), blur=6)
paste_c(cv, fit(cut(prod(cat, RED[0])), 160, 80), 400, 528, shadow=.45, off=(0, 8), blur=6)
cv.save(f"{O}/slide1.jpg", quality=94)
def grad(w, h, c0, c1):
    yy, xx = np.mgrid[:h, :w]; r = np.clip(np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h * .45) / h) ** 2) * 1.6, 0, 1)[..., None]
    return Image.fromarray((np.array(c0) * (1 - r) + np.array(c1) * r).astype(np.uint8))
for n, (lab, emos, c0, c1, ks) in enumerate([("toi :", ("1fa75", "1fae7"), (238, 246, 255), (170, 205, 240), BLUE),
                                             ("moi :", ("1f525", "2764"), (250, 250, 250), (200, 200, 200), RED)]):
    W, H = 1080, 1386; s = grad(W, H, c0, c1); d = ImageDraw.Draw(s); fnt = ImageFont.truetype(A + "Poppins-SemiBold.ttf", 62)
    d.text((118, 118), lab, font=fnt, fill="black", anchor="lm"); x = 118 + d.textlength(lab, font=fnt) + 16
    for e in emos: im = emoji(e, 60); s.paste(im, (int(x), 88), im); x += 66
    for i, k in enumerate(ks): paste_c(s, fit(cut(prod(cat, k)), 430, 170), W * .52, H * [.27, .40, .525, .65, .775][i], shadow=.3, off=(0, 14), blur=12)
    s.save(f"{O}/slide{n + 2}.jpg", quality=94)
import shutil; shutil.copy("out46/slide4.jpg", f"{O}/slide4.jpg"); shutil.copy("out46/slide5.jpg", f"{O}/slide5.jpg"); print("ok")
