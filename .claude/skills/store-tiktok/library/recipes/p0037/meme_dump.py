"""Meme dump (EN): Distracted Boyfriend (templates from imgflip, not drawn) + Drake + store slide. Works for any BRAND."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
M, O, SHOT, BOOT, OLD, SITE = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
os.makedirs(O, exist_ok=True); cat = catalog(); W, H = 1080, 1350; p = prod(cat, BOOT)
def label(cv, t, x, y, s=54): tt_text(cv, t, x, y, s, sw=6)
# 1 distracted boyfriend
bf = Image.open(f"{M}/boyfriend.jpg").convert("RGB").resize((1080, 720), Image.LANCZOS)
cv = Image.new("RGB", (W, H), "white"); cv.paste(bf, (0, 430))
tt_text(cv, "When the new Mercurials drop", W // 2, 300, 66, emos=("1f440",), fill="black", sw=0)
paste_c(cv, fit(cut(p), 330, 200), 300, 930, shadow=.3, off=(0, 10), blur=10)
label(cv, "Me", 590, 570); label(cv, "My old boots", 900, 660, 48); label(cv, "Mercurial Vapor Elite", 300, 800, 46)
cv.save(f"{O}/slide1.jpg", quality=94)
# 2 drake
dk = Image.open(f"{M}/drake.jpg").convert("RGB"); a = np.array(dk); nz = np.nonzero((a.min(2) < 245).any(0))[0]; dk = dk.crop((nz.min(), 0, nz.max() + 1, dk.height))
dk = dk.resize((540, int(dk.height * 540 / dk.width)), Image.LANCZOS)
cv = Image.new("RGB", (W, H), "white"); y0 = (H - dk.height) // 2; cv.paste(dk, (0, y0)); d = ImageDraw.Draw(cv)
f = ImageFont.truetype(A + "Inter.ttf", 54)
def wrap(t, cx, cy, size=52):
    lines = t.split("\n"); fnt = ImageFont.truetype(A + "Inter.ttf", size)
    for i, l in enumerate(lines): d.text((cx, cy + (i - (len(lines) - 1) / 2) * size * 1.25), l, font=fnt, fill="black", anchor="mm")
wrap("Paying full\nretail price\nfor elite boots", 810, y0 + dk.height * .25)
wrap(f"Elite boots\nfor {price_str(p['price'])}", 810, y0 + dk.height * .62)
paste_c(cv, fit(cut(p), 440, 200), 810, y0 + dk.height * .86, shadow=.25, off=(0, 8), blur=8)
cv.save(f"{O}/slide2.jpg", quality=94)
# 3 store
s = Image.open(SHOT).convert("RGB"); ty = H // 2
if "search_q" in SHOT:   # SR search page: header + product grid, search box left out
    c = Image.new("RGB", (1640, 1750), "white"); c.paste(s.crop((0, 0, 1640, 560)), (0, 0)); c.paste(s.crop((0, 1230, 1640, 2420)), (0, 560))
    c = c.resize((W, int(1750 * W / 1640)), Image.LANCZOS); s = Image.new("RGB", (W, H), "white"); s.paste(c, (0, (H - c.height) // 2)); ty = 862
else: s = s.resize((W, int(s.height * W / s.width)), Image.LANCZOS).crop((0, 0, W, H))
tt_text(s, "Link in bio", W // 2, ty, 96, emos=("1f60d",), sw=9); s.save(f"{O}/slide3.jpg", quality=94); print("ok")
