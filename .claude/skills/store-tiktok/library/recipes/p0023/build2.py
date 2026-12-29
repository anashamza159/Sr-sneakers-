"""Vapor 17 packs carousel (Spanish): cover with 4 packs, one slide per pack (side, sole, top pair, angle), store slide."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
O = sys.argv[1]; os.makedirs(O, exist_ok=True); cat = catalog(); W, H = 1080, 1920
AN = lambda s: ImageFont.truetype(A + "Anton-Regular.ttf", s)
PACKS = [  # handle-index, name, colour, (side, sole, top, angle)
  (245, "Breakout", (236, 64, 150), (0, 2, 4, 5)),
  (234, "Shadow", (40, 185, 75), (0, 2, 5, 4)),
  (236, "Scorpion", (105, 45, 200), (0, 2, 3, 4)),
  (232, "Break", (222, 45, 38), (0, 2, 4, 3)),
]
# cover
cv = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(cv)
d.text((W // 2, 250), "VAPOR 17", font=AN(250), fill="black", anchor="mm")
for i, (k, name, col, g) in enumerate(PACKS):
    y = (570, 920, 1270, 1620)[i]; paste_c(cv, fit(cut(prod(cat, k), g[0]), 520, 230), 300, y, shadow=.15, off=(0, 10), blur=8)
    d.text((575, y), f"Pack {name}", font=var_font("Montserrat", 58, 700), fill=col, anchor="lm")
d.text((W // 2, 1815), "ELITE • €94,99", font=var_font("Montserrat", 62, 700), fill="black", anchor="mm")
cv.save(f"{O}/slide1.jpg", quality=95)
for n, (k, name, col, g) in enumerate(PACKS):
    p = prod(cat, k); cv = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(cv)
    d.text((58, 60), "ELITE", font=AN(190), fill=col, anchor="lt")
    x2 = 58 + d.textlength("ELITE", font=AN(190)) + 40
    d.text((x2, 52), price_str(p["price"]), font=AN(135), fill="black", anchor="lt")
    d.text((x2, 222), f"PACK {name.upper()}", font=AN(72), fill=col, anchor="lt")
    paste_c(cv, fit(cut(p, g[0]), 960, 360), W // 2, 520, shadow=.12, off=(0, 14), blur=10)
    paste_c(cv, fit(cut(p, g[1]), 940, 300), W // 2, 950, shadow=0)
    paste_c(cv, fit(cut(p, g[2]), 400, 640), 255, 1530, shadow=0)
    paste_c(cv, fit(cut(p, g[3]), 470, 330), 790, 1500, shadow=0)
    cv.save(f"{O}/slide{n + 2}.jpg", quality=95)
# store slide
cv = Image.new("RGB", (W, H), "white"); logo(cv, W // 2, 170, 520)
st = Image.open(sys.argv[2]).convert("RGB"); st = st.crop((0, min(860, st.height - int((H - 330) * st.width / W)), st.width, st.height)); st = st.resize((W, int(st.height * W / st.width)), Image.LANCZOS)
cv.paste(st.crop((0, 0, W, H - 330)), (0, 330)); tt_text(cv, "Bienvenido a Kicksor", W // 2, 840, 80, emos=("1f4f2",), sw=8)
cv.save(f"{O}/slide6.jpg", quality=95); print("ok")
