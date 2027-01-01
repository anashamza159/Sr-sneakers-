"""Colour grid (EN): colour bar with the player silhouette (cut from the reference) + 4x2 boots per colour."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); cat = catalog()
SETS = [[514, 442, 434, 98, 453, 519, 522, 342], [426, 544, 564, 285, 557, 345, 464, 393], [142, 405, 429, 289, 242, 587, 347, 290],
        [350, 351, 407, 266, 322, 524, 131, 452], [132, 483, 291, 64, 402, 129, 457, 20], [2, 328, 81, 154, 352, 273, 381, 111]]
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
Image.open(sys.argv[3]).convert("RGB").save(f"{O}/slide7.jpg", quality=94)      # cat meme, kept (no branding)
st = Image.open(sys.argv[4]).convert("RGB"); st = st.resize((1290, int(st.height * 1290 / st.width)), Image.LANCZOS).crop((0, 0, 1290, 1502))
tt_text(st, "kein Problem", 645, 751, 92, emos=("1fae1",), sw=8); st.save(f"{O}/slide8.jpg", quality=94); print("ok")
