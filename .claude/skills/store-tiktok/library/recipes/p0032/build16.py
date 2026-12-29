"""PHANTOM / MERCURIAL / F50 with the 3 manga characters (kept from the reference), wallet 'DAS PROBLEM 💔😔',
store 'DIE LÖSUNG 💫🔥' (German)."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O, SHOT = sys.argv[1:4]; os.makedirs(O, exist_ok=True); cat = catalog()
AN = A + "Anton-Regular.ttf"
TRIOS = [[11, 89, 90], [384, 328, 329], [244, 340, 547]]
RECTS = [(0, 1080, 655, 1700), (655, 1080, 725, 1660), (690, 880, 1430, 1550), (1430, 720, 2160, 1450)]
CENT = [(350, 1400, 640, 520), (1060, 1210, 700, 520), (1790, 1050, 720, 520)]
for n, trio in enumerate(TRIOS):
    cv = Image.open(f"{R}/img{n}.jpg").convert("RGB"); d = ImageDraw.Draw(cv)
    bgc = tuple(int(v) for v in np.median(np.array(cv)[700:760, :].reshape(-1, 3), 0))
    for r in RECTS: d.rectangle(r, fill=bgc)
    for k, (x, y, w, h) in zip(trio, CENT):
        paste_c(cv, fit(side_sole(prod(cat, k), angle=-20), w, h), x, y, shadow=.2, off=(0, 18), blur=14)
    cv.save(f"{O}/slide{n + 1}.jpg", quality=93)
w = Image.open(f"{R}/img3.jpg").convert("RGB"); ImageDraw.Draw(w).rectangle((0, 1040, 2160, 1380), fill="white")
tt_text(w, "DAS PROBLEM", 1080, 1210, 210, emos=("1f494", "1f614"), sw=14, font=AN); w.save(f"{O}/slide4.jpg", quality=93)
st = Image.open(SHOT).convert("RGB"); st = st.resize((2160, int(st.height * 2160 / st.width)), Image.LANCZOS).crop((0, 0, 2160, 2880))
tt_text(st, "DIE LÖSUNG", 1080, 1300, 210, emos=("1f4ab", "1f525"), sw=14, font=AN); st.save(f"{O}/slide5.jpg", quality=93); print("ok")
