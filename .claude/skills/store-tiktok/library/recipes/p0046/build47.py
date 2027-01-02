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
cv = Image.fromarray(f.clip(0, 255).astype(np.uint8))
paste_c(cv, fit(cut(prod(cat, BLUE[0])).transpose(Image.FLIP_LEFT_RIGHT), 160, 80), 322, 478, shadow=.45, off=(0, 8), blur=6)
paste_c(cv, fit(cut(prod(cat, RED[0])), 160, 80), 400, 528, shadow=.45, off=(0, 8), blur=6)
cv.save(f"{O}/slide1.jpg", quality=94)
def grad(w, h, c0, c1):
    yy, xx = np.mgrid[:h, :w]; r = np.clip(np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h * .45) / h) ** 2) * 1.6, 0, 1)[..., None]
    return Image.fromarray((np.array(c0) * (1 - r) + np.array(c1) * r).astype(np.uint8))
for n, (lab, emos, c0, c1, ks) in enumerate([("you:", ("1fa75", "1fae7"), (238, 246, 255), (170, 205, 240), BLUE),
                                             ("Me:", ("1f525", "2764"), (250, 250, 250), (200, 200, 200), RED)]):
    W, H = 1080, 1386; s = grad(W, H, c0, c1); d = ImageDraw.Draw(s); fnt = ImageFont.truetype(A + "Poppins-SemiBold.ttf", 62)
    d.text((118, 118), lab, font=fnt, fill="black", anchor="lm"); x = 118 + d.textlength(lab, font=fnt) + 16
    for e in emos: im = emoji(e, 60); s.paste(im, (int(x), 88), im); x += 66
    for i, k in enumerate(ks): paste_c(s, fit(cut(prod(cat, k)), 430, 170), W * .52, H * [.27, .40, .525, .65, .775][i], shadow=.3, off=(0, 14), blur=12)
    s.save(f"{O}/slide{n + 2}.jpg", quality=94)
Image.open(f"{R}/img3.jpg").convert("RGB").save(f"{O}/slide4.jpg", quality=94)
s = Image.open(SHOT).convert("RGB"); W, H = 1080, 1854
c = Image.new("RGB", (1640, 1750), "white"); c.paste(s.crop((0, 0, 1640, 560)), (0, 0)); c.paste(s.crop((0, 1230, 1640, 2420)), (0, 560))
c = c.resize((W, int(1750 * W / 1640)), Image.LANCZOS); st = Image.new("RGB", (W, H), "white"); y0 = (H - c.height) // 2; st.paste(c, (0, y0))
d = ImageDraw.Draw(st); fnt = ImageFont.truetype(A + "Poppins-SemiBold.ttf", 60); ty = int(y0 + 1159 * W / 1640)
d.text((W / 2 - 30, ty), "don't worry", font=fnt, fill="black", anchor="mm"); e = emoji("1f60c", 58); st.paste(e, (int(W / 2 + d.textlength("don't worry", font=fnt) / 2 - 14), ty - 30), e)
st.save(f"{O}/slide5.jpg", quality=94); print("ok")
