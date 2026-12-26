"""Ready-made trend videos for the brand (silent: the user adds the trend sound inside TikTok so it counts for the trend).
usage: WORK=<dir> python3 -I trends.py [size]   -> WORK/trends/<name>/*.jpg + <name>.mp4
Trends: dear_santa, full_price, whos_that, its_time, pov. Products and prices are the store's real ones."""
import sys, os, subprocess, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from picks import *
from video import slideshow, scroll_video
SIZE = sys.argv[1] if len(sys.argv) > 1 else "42"
cat = catalog(); O = os.path.join(WORK, "trends"); os.makedirs(O, exist_ok=True)
W, H = 1080, 1920
def blank(c="white"): return Image.new("RGB", (W, H), c)
def mont(sz, w=800):
    f = ImageFont.truetype(A + "Montserrat.ttf", sz); f.set_variation_by_axes([w]); return f
def label(cv, name, price, cy, old=None):
    d = ImageDraw.Draw(cv); sz = 52
    while d.textlength(name.upper(), font=mont(sz)) > W - 120: sz -= 2
    d.text((W / 2, cy), name.upper(), font=mont(sz), fill="black", anchor="mm"); fp = mont(86, 700)
    if old:
        fo = mont(60, 500); to, tn = d.textlength(old, font=fo), d.textlength(price, font=fp); x0 = (W - (to + 40 + tn)) / 2
        d.text((x0, cy + 95), old, font=fo, fill=(150, 150, 150), anchor="lm"); d.line((x0 - 4, cy + 95, x0 + to + 4, cy + 95), fill=(150, 150, 150), width=6)
        d.text((x0 + to + 40, cy + 95), price, font=fp, fill=(200, 20, 30), anchor="lm")
    else: d.text((W / 2, cy + 95), price, font=fp, fill="black", anchor="mm")
def save(cv, folder, n):
    os.makedirs(f"{O}/{folder}", exist_ok=True); p = f"{O}/{folder}/{n:02d}.jpg"; cv.save(p, quality=94); return p
def frames(folder): return sorted(f"{O}/{folder}/{x}" for x in os.listdir(f"{O}/{folder}") if x.endswith(".jpg"))
elite = boots(cat, ["elite"]) or boots(cat)
picks = diverse(cat, elite, 12, sort_hue=False)
disc = sorted([k for k in elite if cat[k]["cmp"] and float(cat[k]["cmp"]) > float(cat[k]["price"])], key=lambda k: float(cat[k]["price"]) / float(cat[k]["cmp"]))
# shop screenshot for the POV / Santa slides
shots = os.path.join(WORK, "shots"); os.makedirs(shots, exist_ok=True)
shot = os.path.join(shots, "search_q_elite_type_product.png")
if not os.path.exists(shot):
    subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "shoot.js"), BRAND["store_url"], shots, "/search?q=elite&type=product"], check=True)
# 1. Dear Santa
f = "dear_santa"; c = blank((180, 20, 30)); tt_text(c, "Dear Santa,", 540, 760, 120); tt_text(c, f"I'm a size {SIZE}…", 540, 900, 120, emos=("1f385",))
ImageDraw.Draw(c).text((W / 2, 1120), "and I've been very good this year", font=mont(46, 600), fill="white", anchor="mm"); logo(c, 540, 1600, 520, light=True); save(c, f, 1)
for n, k in enumerate(picks[:3], 2):
    c = blank(); paste_c(c, fit(cut(cat[k]), 940, 600), W / 2, 820); e = emoji("1f381", 150); c.paste(e, (W - 230, 330), e)
    tt_text(c, "this one please", 540, 420, 84); label(c, cat[k]["t"], price_str(cat[k]["price"]), 1260); footer(c); save(c, f, n)
s = Image.open(shot).convert("RGB"); s = s.resize((W, int(s.height * W / s.width))).crop((0, 0, W, H)); tt_text(s, f"Santa shops at {BRAND['name']}", 540, 960, 84, emos=("1f384",)); save(s, f, 5)
slideshow(frames(f), [2.5, 2, 2, 2, 2.5], f"{O}/{f}.mp4")
# 2. He wanna pay full price (biggest real discount)
f = "full_price"; k = (disc or picks)[0]; p = cat[k]; old = price_str(p["cmp"]) if p["cmp"] else None; b = fit(cut(p), 900, 600)
c = blank(); paste_c(c, b, W / 2, 1000); tt_text(c, "my boy about to pay", 540, 420, 88); tt_text(c, f"{old or 'full price'} for these", 540, 525, 88); save(c, f, 1)
c = blank("black"); tt_text(c, "he wanna pay", 540, 830, 130); tt_text(c, "full price", 540, 985, 130, emos=("1f62d",)); save(c, f, 2)
c = blank(); paste_c(c, b, W / 2, 820); tt_text(c, f"meanwhile at {BRAND['name']}", 540, 420, 90, emos=("1f480",)); label(c, p["t"], price_str(p["price"]), 1260, old=old); footer(c); save(c, f, 3)
slideshow(frames(f), [2.5, 2, 3], f"{O}/{f}.mp4")
# 3. Wait hold on, who's that?
f = "whos_that"; p = cat[picks[3]]; b = fit(cut(p), 960, 640); sil = Image.new("RGBA", b.size, (0, 0, 0, 255)); sil.putalpha(b.split()[3])
c = blank(); paste_c(c, sil, W / 2, 960, shadow=0); tt_text(c, "wait hold on…", 540, 420, 110); tt_text(c, "who's that?", 540, 550, 110, emos=("1f440",)); save(c, f, 1)
c = blank(); paste_c(c, b, W / 2, 900); tt_text(c, p["t"].strip().title(), 540, 430, 100, emos=("1f525",)); label(c, p["t"], price_str(p["price"]), 1330); footer(c); save(c, f, 2)
slideshow(frames(f), [2.2, 3.3], f"{O}/{f}.mp4")
# 4. It's TIME (Christmas)
f = "its_time"; c = blank((22, 90, 50)); tt_text(c, "IT'S TIME", 540, 860, 150, emos=("1f384",))
ImageDraw.Draw(c).text((W / 2, 1080), "Christmas boots season", font=mont(54, 700), fill="white", anchor="mm"); logo(c, 540, 1600, 520, light=True); save(c, f, 1)
for n, k in enumerate(picks[4:7], 2):
    c = blank(); paste_c(c, fit(cut(cat[k]), 940, 600), W / 2, 860)
    for code, x in (("1f381", 90), ("1f384", W - 230)): e = emoji(code, 140); c.paste(e, (x, 330), e)
    label(c, cat[k]["t"], price_str(cat[k]["price"]), 1300); footer(c); save(c, f, n)
slideshow(frames(f), [2, 1.8, 1.8, 2.4], f"{O}/{f}.mp4")
# 5. POV scroll through the real store
scroll_video(shot, f"{O}/pov.mp4", 7, caption=["POV: you found", f"Elite boots for {price_str(cat[picks[0]]['price'])}"], emos=("1f633",))
print("trends ->", O)
