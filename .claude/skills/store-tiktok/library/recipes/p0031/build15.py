"""Statue meme (German): „Ich liebe adidas Schuhe“ (soft statue, F50s) / „Ich auch“ (muscular statue, Predators).
Statues cut from the reference (grey component touching the bottom); boots = side over sole (picks.side_sole)."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from scipy import ndimage
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); cat = catalog()
POS = [[(525, 270), (1770, 300), (430, 960), (960, 645), (1770, 900), (440, 1575), (1710, 1740)],
       [(540, 285), (1764, 375), (430, 1005), (1020, 810), (1764, 990), (440, 1680), (1710, 1710)]]
SLIDES = [(0, "„Ich liebe adidas Schuhe“", [(242, 2), (333, 2), (558, 3), (258, 2), (335, 2), (358, 2), (556, 2)], -18),
          (1, "„Ich auch“", [(87, 3), (543, 2), (533, 3), (43, 3), (241, 3), (534, 2), (243, None)], -18)]
for n, (src, quote, ks, ang) in enumerate(SLIDES):
    ref = Image.open(f"{R}/img{src}.jpg").convert("RGB"); a = np.array(ref).astype(int); W, H = ref.size
    nonw = (a.mean(2) < 238) | ((a.max(2) - a.min(2)) > 25)
    lab, nl = ndimage.label(ndimage.binary_closing(nonw, iterations=2)); bottom = set(np.unique(lab[-3:, :])) - {0}
    grey = ((a.max(2) - a.min(2)) < 28)
    st = np.isin(lab, list(bottom)) & (np.arange(H)[:, None] > H * .44)
    st = ndimage.binary_fill_holes(st) & (grey | ndimage.binary_erosion(st, iterations=4))
    al = Image.fromarray((ndimage.gaussian_filter(st.astype(float), 1.2) * 255).clip(0, 255).astype(np.uint8))
    cv = Image.new("RGB", (W, H), "white"); cv.paste(ref, (0, 0), al)
    for (k, s), (x, y) in zip(ks, POS[n]):
        p = prod(cat, k); s = s if s is not None else sole_index(p)
        b = side_sole(p, angle=ang, sole=s); paste_c(cv, fit(b, 700, 560), x, y, shadow=.22, off=(0, 20), blur=16)
    cv.paste(ref, (0, 0), al)   # statue stays in front, like the reference
    tt_text(cv, quote, W // 2, 1215, 118, sw=10); cv.save(f"{O}/slide{n + 1}.jpg", quality=93)
print("ok")
