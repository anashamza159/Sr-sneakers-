"""Clown meme post (German): 2 colour slides with adidas/Nike logos kept from the reference + store slide."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); cat = catalog()
SB = ImageFont.truetype(A + "Poppins-SemiBold.ttf", 34); IT = ImageFont.truetype(A + "Poppins-LightItalic.ttf", 25)
SLIDES = [
  (0, "„Ich mag kein Pink“", ("1f921", "1f921"), [(292, "Nike Mercurial", "Vapor Elite"), (342, "Adidas F50", "Elite FG"),
     (239, "Nike Phantom", "Low 6 Elite"), (519, "Adidas Predator", "Elite FG"), (442, "Nike Mercurial", "Superfly Elite"), (545, "Adidas F50+", "Elite FG")]),
  (1, "„Grün ist eine schlechte Farbe“", ("1f921",), [(407, "Nike Mercurial", "Vapor Elite"), (350, "Adidas F50+", "Elite FG"),
     (266, "Nike Mercurial", "Superfly Elite"), (524, "Adidas Predator", "Elite FG"), (89, "Nike Phantom", "Low 6 Black x Green"), (303, "Adidas F50", "Elite FG")]),
]
for n, (src, quote, em, items) in enumerate(SLIDES):
    cv = Image.open(f"{R}/img{src}.jpg").convert("RGB"); W, H = cv.size; bg = cv.getpixel((W // 2, 1400))
    ImageDraw.Draw(cv).rectangle((0, 200, W, H), fill=bg); d = ImageDraw.Draw(cv)
    tt_text(cv, quote, W // 2, 264, 62, emos=em, sw=6)
    for i, (k, t, sub) in enumerate(items):
        r, c = divmod(i, 2); cx = (274, 802)[c]; y = (445, 745, 1045)[r]
        paste_c(cv, fit(cut(prod(cat, k)), 380, 185), cx, y, shadow=.18, off=(0, 12), blur=10)
        d.text((cx, y + 118), t, font=SB, fill=(30, 30, 30), anchor="mm"); d.text((cx, y + 152), sub, font=IT, fill=(140, 140, 140), anchor="mm")
    cv.save(f"{O}/slide{n + 1}.jpg", quality=95)
# store slide: real kicksor home screenshot + quote
st = Image.open(sys.argv[3]).convert("RGB"); st = st.resize((1080, int(st.height * 1080 / st.width)), Image.LANCZOS).crop((0, 0, 1080, 1440))
tt_text(st, "„Ich mag kein ELITE“", 540, 900, 62, emos=("1f921",), sw=6); st.save(f"{O}/slide3.jpg", quality=95); print("ok")
