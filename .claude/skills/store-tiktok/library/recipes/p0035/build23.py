"""Colour grid (EN): colour bar with the player silhouette (cut from the reference) + 4x2 boots per colour."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); cat = catalog()
SETS = [[438, 509, 113, 431, 513, 367, 517, 338], [422, 540, 281, 420, 552, 341, 388, 301], [138, 401, 425, 285, 583, 239, 343, 456],
        [347, 403, 262, 318, 519, 127, 448, 370], [128, 480, 287, 453, 50, 148, 12, 476], [15, 325, 324, 81, 348, 377, 270, 294]]
for n, ks in enumerate(SETS):
    ref = Image.open(f"{R}/img{n}.jpg").convert("RGB"); W, H = ref.size; a = np.array(ref).astype(int)
    bar = tuple(int(v) for v in np.median(a[600:1200, 20:380].reshape(-1, 3), 0))
    cv = Image.new("RGB", (W, H), "white"); cv.paste(ref.crop((0, 0, 400, H)), (0, 0))   # colour bar + silhouette as in the ref
    d = ImageDraw.Draw(cv)
    for y in (305, 638, 960): d.rectangle((440, y - 5, W, y + 5), fill="black")
    for i, k in enumerate(ks):
        x = 625 if i % 2 == 0 else 1050; y = [150, 470, 795, 1110][i // 2]
        paste_c(cv, fit(cut(prod(cat, k)), 390, 230), x, y)
    cv.save(f"{O}/slide{n + 1}.jpg", quality=94)
print("ok")
