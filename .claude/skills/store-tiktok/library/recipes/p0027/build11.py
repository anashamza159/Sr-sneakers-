"""'5 Sexy Boots Every CM Should Own' (English): cover (KICKSOR's own hand photo) + 5 slides (2x2 gallery shots on moody
gradients + centre card with cutout, serif name, colour line) + store slide 'Link In Bio 😍'."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
O, HOME, SHOT = sys.argv[1:4]; os.makedirs(O, exist_ok=True); cat = catalog(); W, H = 2160, 2880
PF = lambda s, w=800: var_font("PlayfairDisplay", s, w)
def serif(cv, t, cx, cy, size, emo=None):
    d = ImageDraw.Draw(cv); f = PF(size)
    while d.textlength(t, font=f) > cv.width * .9: size -= 6; f = PF(size)
    tw = d.textlength(t, font=f) + (size * 1.1 if emo else 0)
    d.text((cx - tw / 2, cy), t, font=f, fill="white", anchor="lm", stroke_width=max(4, size // 14), stroke_fill="black")
    if emo: e = emoji(emo, int(size * .95)); cv.paste(e, (int(cx - tw / 2 + d.textlength(t, font=f) + size * .12), int(cy - e.height / 2)), e)
def radial(w, h, c0, c1):
    yy, xx = np.mgrid[:h, :w]; r = np.clip(np.sqrt(((xx - w / 2) / (w / 1.4)) ** 2 + ((yy - h / 2) / (h / 1.4)) ** 2), 0, 1)[..., None]
    return Image.fromarray((np.array(c0) * (1 - r) + np.array(c1) * r).astype(np.uint8))
BOOTS = [  # index, name, colour line, gallery shots, gradient centre/edge
  (43, "Adidas Predator Elite FT", "Core Black / Silver / Mint", [2, 6, 4, 5], (70, 90, 88), (12, 16, 16)),
  (89, "Nike Phantom 6 Low Elite", "Black / Green Glow", [5, 2, 4, 3], (60, 82, 70), (10, 18, 14)),
  (241, "Adidas Predator Elite FT", "Ice Blue / Lime / Royal", [2, 5, 4, 3], (160, 190, 215), (40, 60, 90)),
  (13, "Nike Phantom 6 Low Elite", "Light Blue / Orange", [2, 4, 5, 1], (175, 205, 230), (45, 75, 110)),
  (252, "F50 x Lamine Yamal", "White / Black / Red", [4, 3, 2, 1], (225, 150, 160), (90, 25, 35)),
]
# cover: KICKSOR's own lifestyle photo from the homepage
h = Image.open(HOME).convert("RGB"); hh = min(h.height, 3150) - 1330; ph = h.crop((0, 1330, int(hh * 3 / 4), 1330 + hh)).resize((W, H), Image.LANCZOS)   # 3:4, leaves out the chat button
serif(ph, "5 Sexy Boots", W // 2, int(H * .45), 190); serif(ph, "Every CM Should Own", W // 2, int(H * .52), 140); ph.save(f"{O}/slide1.jpg", quality=93)
for n, (k, name, colour, shots, c0, c1) in enumerate(BOOTS):
    p = prod(cat, k); cv = Image.new("RGB", (W, H), "black"); tw, th = W // 2 - 4, H // 2 - 4
    for q, j in enumerate(shots):
        t = radial(tw, th, c0, c1); paste_c(t, fit(cut(p, j), tw * .82, th * .7), tw / 2, th / 2, shadow=.45, off=(0, 30), blur=24)
        cv.paste(t, ((q % 2) * (tw + 8), (q // 2) * (th + 8)))
    cw, ch = int(W * .38), int(H * .28); x0, y0 = (W - cw) // 2, (H - ch) // 2; d = ImageDraw.Draw(cv)
    d.rectangle((x0, y0, x0 + cw, y0 + ch), fill="white")
    paste_c(cv, fit(cut(p), cw * .78, ch * .42), W / 2, y0 + ch * .3, shadow=.2, off=(0, 10), blur=8)
    f = PF(62, 800); s = 62
    while d.textlength(name, font=f) > cw * .9: s -= 3; f = PF(s, 800)
    d.text((W / 2, y0 + ch * .63), name, font=f, fill=(20, 20, 20), anchor="mm")
    d.text((W / 2, y0 + ch * .76), colour, font=PF(40, 400), fill=(130, 130, 130), anchor="mm")
    d.text((W / 2, y0 + ch * .88), price_str(p["price"]), font=PF(44, 600), fill=(20, 20, 20), anchor="mm")
    cv.save(f"{O}/slide{n + 2}.jpg", quality=93)
st = Image.open(SHOT).convert("RGB"); st = st.resize((1080, int(st.height * 1080 / st.width)), Image.LANCZOS).crop((0, 0, 1080, 1440))
serif(st, "Link In Bio", 540, 700, 95, emo="1f60d"); st.save(f"{O}/slide7.jpg", quality=93); print("ok")
