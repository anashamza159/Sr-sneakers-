"""'I like orange / purple / white boots' (EN, from SR's post): ref backgrounds + texts kept, SR logo -> KICKSOR logo in the
slide's accent colour, 3x2 KICKSOR boots, wallet kept, store 'don't worry 😌'."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O, SHOT, LOGO = sys.argv[1:5]; os.makedirs(O, exist_ok=True); cat = catalog()
SETS = [[399, 465, 556, 586, 286, 497], [544, 281, 305, 390, 425, 569], [133, 525, 358, 482, 10, 35]]
lg = Image.open(LOGO).convert("RGBA")
for n, ks in enumerate(SETS):
    cv = Image.open(f"{R}/img{n}.jpg").convert("RGB"); W, H = cv.size; a = np.array(cv).astype(int)
    bg = tuple(int(v) for v in a[H - 10, W // 2]); reg = a[: int(H * .11), : int(W * .3)].reshape(-1, 3)
    far = reg[np.abs(reg - np.array(bg)).sum(1) > 60]; accent = tuple(int(v) for v in np.median(far, 0)) if len(far) else (255, 255, 255)
    d = ImageDraw.Draw(cv); d.rectangle((0, 0, int(W * .32), int(H * .115)), fill=bg); d.rectangle((0, int(H * .2), W, H), fill=bg)
    l = fit(lg, W * .26, H * .075); al = l.split()[3]; col = Image.new("RGBA", l.size, accent + (255,)); col.putalpha(al)
    cv.paste(col, (int(W * .035), int(H * .022)), col)
    for i, k in enumerate(ks):
        paste_c(cv, fit(cut(prod(cat, k)), W * .45, H * .19), W * (.25 if i % 2 == 0 else .75), H * [.305, .545, .785][i // 2], shadow=.2, off=(0, 10), blur=10)
    cv.save(f"{O}/slide{n + 1}.jpg", quality=94)
Image.open(f"{R}/img3.jpg").convert("RGB").save(f"{O}/slide4.jpg", quality=94)
st = Image.open(SHOT).convert("RGB"); st = st.resize((1080, int(st.height * 1080 / st.width)), Image.LANCZOS).crop((0, 0, 1080, 1854))
tt_text(st, "don't worry", 540, 927, 84, emos=("1f60c",), sw=8); st.save(f"{O}/slide5.jpg", quality=94); print("ok")
