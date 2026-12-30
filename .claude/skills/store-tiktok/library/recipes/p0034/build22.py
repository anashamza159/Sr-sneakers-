"""Christmas (DE): 'All I want for Christmas' pairs (side over sole) with the reference's foliage, SR badge with the
Santa hat cut from the reference, wallet 'Kein Geld ??' (text inpainted out), store 'Wir regeln das 😌😙'."""
import sys, os; from scipy import ndimage as ndi; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O, SHOT, BADGE = sys.argv[1:5]; os.makedirs(O, exist_ok=True); cat = catalog()
SL = [("Alles, was ich zu Weihnachten will", [(529, 2), (539, 2), (329, 2), (31, 3)]),
      ("Hör mich an, Weihnachtsmann", [(310, 2), (309, 2), (582, 2), (14, 3)])]
def nonwhite(im, thr=235): a = np.array(im.convert("RGB")).astype(int); return (a.min(2) < thr) | ((a.max(2) - a.min(2)) > 30)
for n, (txt, ks) in enumerate(SL):
    ref = Image.open(f"{R}/img{n}.jpg").convert("RGB").resize((1206, 1680)); W, H = ref.size
    cv = Image.new("RGB", (W, H), "white"); tl = ref.crop((0, 0, 680, 495))     # top-left foliage, pasted by mask (ref bg is off-white)
    mm = nonwhite(tl, 240); mm[:4] = mm[:, :4] = False; m = Image.fromarray((mm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)); cv.paste(tl, (0, 0), m)
    br = tl.rotate(180); bm = m.rotate(180)                                                     # same foliage, bottom-right
    hat = ref.crop((955, 30, 1206, 150)); hm = Image.fromarray((nonwhite(hat, 225) * 255).astype(np.uint8))
    hm = Image.fromarray((np.array(hm) * (np.arange(120)[:, None] < 92)).astype(np.uint8))       # stop above the SD circle
    for i, (k, s) in enumerate(ks):
        p = prod(cat, k); cx = 290 if i % 2 == 0 else 860; y0 = 705 if i < 2 else 1165
        paste_c(cv, fit(cut(p, 0), 480, 200), cx, y0, shadow=.25, off=(0, 14), blur=10)
        paste_c(cv, fit(cut(p, s), 450, 165), cx, y0 + 195, shadow=.2, off=(0, 12), blur=10)
    cv.paste(br, (W - 680, H - 495), bm)
    b = Image.open(BADGE).convert("RGBA"); b = fit(b, 230, 230); cv.paste(b, (1075 - b.width // 2, 205 - b.height // 2), b)
    cv.paste(hat, (955 + 18, 30 + 5), hm)
    tt_text(cv, txt, W // 2, 540, 62, emos=("1f629",), sw=6); cv.save(f"{O}/slide{n + 1}.jpg", quality=94)
w = Image.open(f"{R}/img2.jpg").convert("RGB"); W, H = w.size; a = np.array(w)
y0, y1, x0, x1 = int(H * .17), int(H * .26), int(W * .17), int(W * .68); f = a.astype(float)
g = f[y0:y1, x0:x1]; t = np.zeros(a.shape[:2], bool); t[y0:y1, x0:x1] = (g.min(2) > 205) | (g.max(2) < 70)
t = ndi.binary_dilation(ndi.binary_opening(t), iterations=6); known = (~t).astype(float)
for sg in (3, 6, 12, 24):   # fill only the old caption strokes, small blur first
    num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
    ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
w = Image.fromarray(f.clip(0, 255).astype(np.uint8))
tt_text(w, "Kein Geld ??", W // 2, int(H * .21), 80, sw=7); w.save(f"{O}/slide3.jpg", quality=94)
s = Image.open(SHOT).convert("RGB"); hdr = s.crop((0, 0, 1640, 560)); grid = s.crop((0, 1230, 1640, 2420))
st = Image.new("RGB", (1640, 1750 + 0), "white"); st.paste(hdr, (0, 0)); st.paste(grid, (0, 560)); st = st.resize((1206, int(1750 * 1206 / 1640)))
c = Image.new("RGB", (1206, 1680), "white"); c.paste(st, (0, (1680 - st.height) // 2)); st = c
tt_text(st, "Wir regeln das", 603, 1048, 72, emos=("1f60c", "1f619"), sw=7); st.save(f"{O}/slide4.jpg", quality=94); print("ok")
