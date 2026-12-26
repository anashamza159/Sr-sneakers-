"""Recipe: 'PHANTOM / MERCURIAL / PREDATOR / F50' emoji tier ranking (4 slides) + store slide 'LINK IN BIO 🤫'.
Reference: a post with 4 coloured emoji panels on the left of each slide and 6 boots per row on dark panels.
usage: BRAND=srsneakers WORK=... python3 -I ranking.py <ref_dir with img0..img3> <out_dir> <store_screenshot.png> [seed]
The brand square (top-left) shows the brand's light logo; boots are toe-up cutouts (vertical())."""
import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from picks import *
from scipy import ndimage
D, O, SHOT = sys.argv[1], sys.argv[2], sys.argv[3]; seed = int(sys.argv[4]) if len(sys.argv) > 4 else 19
os.makedirs(O, exist_ok=True); cat = catalog(); PANEL = (48, 48, 48)
def slide(i, kws, out):
    cv = Image.open(f"{D}/img{i}.jpg").convert("RGB").resize((1080, 1440), Image.LANCZOS)
    a = np.array(cv).astype(int); sat = a.max(2) - a.min(2)
    lab, n = ndimage.label(sat[:, 60:70].mean(1) > 45)          # the 4 coloured emoji panels give the row positions
    rows = [(s[0].start, s[0].stop) for s in ndimage.find_objects(lab) if s[0].stop - s[0].start > 60][:4]
    d = ImageDraw.Draw(cv); d.rectangle((26, 24, 295, 162), fill=PANEL)   # covers the competitor's square
    logo(cv, 160, 93, 230, light=True)
    cand = boots(cat, kws, "94.99"); random.Random(seed + len(out)).shuffle(cand)
    ks = diverse(cat, cand, 24); random.Random(5).shuffle(ks); print(out, len(ks))
    for ri, (y0, y1) in enumerate(rows):
        x0, x1 = 320, 1057; d.rectangle((x0, y0, x1, y1 - 1), fill=PANEL); cw = (x1 - x0) / 6; ch = y1 - y0 - 34
        for ci in range(6):
            b = fit(vertical(cat[ks[(ri * 6 + ci) % len(ks)]]), cw - 14, ch)
            paste_c(cv, b, x0 + cw * (ci + .5), (y0 + y1) / 2, shadow=.5, off=(5, 8), blur=8)
    cv.save(f"{O}/{out}", quality=95)
for i, (kw, out) in enumerate(((["phantom"], "slide1.jpg"), (["mercurial"], "slide2.jpg"), (["predator"], "slide3.jpg"), (["f50"], "slide4.jpg"))): slide(i, kw, out)
st = Image.open(SHOT).convert("RGB"); w = st.width; st = st.crop((0, int(w * .6), w, int(w * .6) + int(w * 4 / 3))).resize((1080, 1440), Image.LANCZOS)
tt_text(st, "LINK IN BIO", 540, 690, 120, sw=12); e = emoji("1f92b", 150); st.paste(e, (465, 760), e); st.save(f"{O}/slide5.jpg", quality=95); print("ok")
