"""SR's own 'life / My Mum / Me' bus meme + chat cards -> German new angle: labels Das Leben / Mama / Ich (stroke fill),
chat product cards swapped to F50 Hyperfast Evo + Mercurial Vapor 17 Elite SE. Crying meme kept."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from scipy import ndimage as ndi
R, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); cat = catalog()
def unlabel(im, boxes):
    f = np.array(im).astype(float); g = f.astype(int); H, W = g.shape[:2]; box = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in boxes: box[y0:y1, x0:x1] = True
    wh = (g.min(2) > 205) & box; bk = (g.max(2) < 70) & box
    t = (wh & ndi.binary_dilation(bk, iterations=5)) | (bk & ndi.binary_dilation(wh, iterations=5)); t = ndi.binary_dilation(ndi.binary_closing(t, iterations=2), iterations=3)
    known = (~t).astype(float)
    for sg in (2, 4, 8, 16, 32):
        num = np.stack([ndi.gaussian_filter(f[..., c] * known, sg) for c in range(3)], -1); den = ndi.gaussian_filter(known, sg)[..., None]
        ok = (den[..., 0] > .15) & (known == 0); f[ok] = (num / np.maximum(den, 1e-4))[ok]; known[ok] = 1
    return Image.fromarray(f.clip(0, 255).astype(np.uint8))
P = [(239, ("F50 Hyperfast Evo", "FG Football Boots")), (228, ("Mercurial Vapor 17", "Elite SE Football..."))]
BLUE = (40, 82, 160); fn = ImageFont.truetype(A + "Inter.ttf", 29)
def names(im, y0):
    d = ImageDraw.Draw(im)
    for (k, lines), x0 in zip(P, (285, 556)):
        a = np.array(im)[y0 - 5:y0 + 80, x0:x0 + 245].reshape(-1, 3); bg = tuple(int(v) for v in np.median(a, 0))
        d.rectangle((x0 - 2, y0 - 8, x0 + 245, y0 + 78), fill=bg)
        for j, l in enumerate(lines): d.text((x0, y0 + 2 + j * 41), l, font=fn, fill=BLUE)
# 1 cover
cv = unlabel(Image.open(f"{R}/img0.jpg").convert("RGB"), [(330, 130, 480, 225), (320, 620, 680, 730), (680, 1290, 840, 1384)])
tt_text(cv, "Das Leben", 420, 176, 78, sw=8); tt_text(cv, "Mama", 498, 678, 84, sw=8); tt_text(cv, "Ich", 757, 1336, 80, sw=8); cv.save(f"{O}/slide1.jpg", quality=94)
# 2 chat: inner meme labels + product cards
cv = unlabel(Image.open(f"{R}/img1.jpg").convert("RGB"), [(405, 175, 490, 225), (400, 430, 580, 480), (590, 760, 660, 800)])
tt_text(cv, "das Leben", 445, 200, 30, sw=4); tt_text(cv, "Mama", 490, 455, 32, sw=4); tt_text(cv, "ich", 620, 782, 30, sw=4)
d = ImageDraw.Draw(cv)
for (k, _), (x0, x1) in zip(P, ((272, 524), (547, 796))):
    d.rectangle((x0, 830, x1, 1090), fill=(255, 255, 255)); paste_c(cv, fit(cut(prod(cat, k)), x1 - x0 - 24, 170), (x0 + x1) / 2, 965, shadow=.2, off=(0, 6), blur=6)
names(cv, 1130); cv.save(f"{O}/slide2.jpg", quality=94)
# 3 chat bottom: names + inner meme labels, crying meme kept
cv = unlabel(Image.open(f"{R}/img2.jpg").convert("RGB"), [(180, 490, 275, 545), (370, 540, 540, 590)])
tt_text(cv, "das Leben", 226, 516, 30, sw=4); tt_text(cv, "Mama", 452, 564, 32, sw=4)
names(cv, 135); cv.save(f"{O}/slide3.jpg", quality=94); print("ok")
