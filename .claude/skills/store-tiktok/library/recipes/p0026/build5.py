"""Predator timeline carousel (English): cover 3x6 grid, 6 slides x 3 boots with '| name · price' labels, store slide."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
O = sys.argv[1]; os.makedirs(O, exist_ok=True); cat = catalog(); BG = (248, 244, 238)
KS = [87, 85, 243, 43, 249, 241, 260, 262, 271, 517, 534, 535, 520, 521, 524, 529, 538, 539]
def name(p):
    t = p["t"].replace("Fg", "FG").replace("elite", "Elite").replace("Bape", "BAPE")
    return ("Adidas " + t if not t.lower().startswith("adidas") else t) + "  ·  " + price_str(p["price"])
cv = Image.new("RGB", (1828, 2076), BG)
rows = [(155, 396), (474, 694), (771, 994), (1079, 1301), (1368, 1600), (1681, 1906)]; cols = [(50, 578), (656, 1178), (1257, 1775)]
for i, k in enumerate(KS):
    (y0, y1), (x0, x1) = rows[i // 3], cols[i % 3]
    paste_c(cv, fit(cut(prod(cat, k)), x1 - x0, y1 - y0), (x0 + x1) / 2, (y0 + y1) / 2, shadow=.15, off=(0, 10), blur=8)
cv.save(f"{O}/slide01.jpg", quality=95)
F = var_font("Montserrat", 40, 450)
for s in range(6):
    cv = Image.new("RGB", (1640, 2080), BG); d = ImageDraw.Draw(cv)
    for j, (y0, y1, ly) in enumerate(((150, 563, 668), (801, 1219, 1332), (1444, 1859, 1950))):
        p = prod(cat, KS[s * 3 + j]); paste_c(cv, fit(cut(p), 1040, y1 - y0), 822, (y0 + y1) / 2, shadow=.2, off=(0, 18), blur=12)
        d.line((305, ly - 22, 305, ly + 22), fill=(30, 30, 30), width=3); d.text((325, ly), name(p), font=F, fill=(30, 30, 30), anchor="lm")
    cv.save(f"{O}/slide{s + 2:02d}.jpg", quality=95)
st = Image.open(sys.argv[2]).convert("RGB"); st = st.resize((1640, int(st.height * 1640 / st.width))); h = int(1640 * 2080 / 1640)
st = st.crop((0, st.height - 2080, 1640, st.height)) if st.height >= 2080 else st
tt_text(st, "LINK IN BIO", 820, 900, 170, sw=14); e = emoji("1f92b", 210); st.paste(e, (820 - 105, 1010), e); st.save(f"{O}/slide08.jpg", quality=95); print("ok")
