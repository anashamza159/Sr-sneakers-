"""SR's own 'I like orange/purple/white boots' -> new angle in French: green / blue / red, pastel bgs, SR logo cut from
the ref and recoloured, wallet caption swapped to 'mais on est fauchés 💔', store 't'inquiète 😌'."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from scipy import ndimage as ndi
R, O, SHOT = sys.argv[1:4]; os.makedirs(O, exist_ok=True); cat = catalog()
SL = [("“J’aime les crampons verts”", "1f34f", (222, 242, 222), (40, 165, 80), [347, 403, 262, 318, 519, 448]),
      ("“J’aime les crampons bleus”", "1f499", (218, 232, 250), (40, 105, 215), [15, 325, 324, 81, 348, 294]),
      ("“J’aime les crampons rouges”", "1f353", (250, 222, 222), (215, 40, 45), [240, 228, 542, 575, 536, 564])]
for n, (txt, emo, bg, acc, ks) in enumerate(SL):
    ref = Image.open(f"{R}/img{n}.jpg").convert("RGB"); W, H = ref.size; a = np.array(ref).astype(int)
    rb = a[H - 10, W // 2]; reg = a[: int(H * .11), : int(W * .32)]; m = np.abs(reg - rb).sum(2) > 60
    cv = Image.new("RGB", (W, H), bg); logo = Image.new("RGBA", (m.shape[1], m.shape[0]), acc + (0,))
    al = Image.fromarray((ndi.gaussian_filter(m.astype(float), .8) * 255).clip(0, 255).astype(np.uint8)); logo.putalpha(al); cv.paste(logo, (0, 0), logo)
    tt_text(cv, txt, W // 2, int(H * .145), int(W * .058), emos=(emo,), sw=max(4, W // 200))
    for i, k in enumerate(ks):
        paste_c(cv, fit(cut(prod(cat, k)), W * .45, H * .19), W * (.25 if i % 2 == 0 else .75), H * [.305, .545, .785][i // 2], shadow=.2, off=(0, 10), blur=10)
    cv.save(f"{O}/slide{n + 1}.jpg", quality=94)
w = Image.open(f"{R}/img3.jpg").convert("RGB"); W, H = w.size; f = np.array(w).astype(float); g = f.astype(int)
box = np.zeros((H, W), bool); box[int(H * .3):int(H * .7), int(W * .1):int(W * .92)] = True
wh = (g.min(2) > 222) & box; bk = (g.max(2) < 50) & box; red = (g[..., 0] > 170) & (g[..., 1] < 90) & (g[..., 2] < 100) & box
t = (wh & ndi.binary_dilation(bk, iterations=7)) | (bk & ndi.binary_dilation(wh, iterations=7)) | red
t = ndi.binary_dilation(ndi.binary_closing(t, iterations=2), iterations=4); known = (~t).astype(float)
for sg in (3, 6, 12, 24, 48):
    num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
    ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
w = Image.fromarray(f.clip(0, 255).astype(np.uint8)); w.save(f"{O}/clean4.jpg")
tt_text(w, "mais on est fauchés", W // 2, int(H * .5), int(W * .085), emos=("1f494",), sw=7); w.save(f"{O}/slide4.jpg", quality=94)
s = Image.open(SHOT).convert("RGB"); W, H = 1080, 1854
c = Image.new("RGB", (1640, 1750), "white"); c.paste(s.crop((0, 0, 1640, 560)), (0, 0)); c.paste(s.crop((0, 1230, 1640, 2420)), (0, 560))
c = c.resize((W, int(1750 * W / 1640)), Image.LANCZOS); st = Image.new("RGB", (W, H), "white"); y0 = (H - c.height) // 2; st.paste(c, (0, y0))
tt_text(st, "t’inquiète", W // 2, int(y0 + 1159 * W / 1640), 84, emos=("1f60c",), sw=8); st.save(f"{O}/slide5.jpg", quality=94); print("ok")
