"""Christmas tree video: replace the 11 boots hanging on the tree with KICKSOR boots (same colours, positions, tilt,
direction), keep the animated lyrics + sound of the reference (overlay_from_reference)."""
import sys, os; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
from video import overlay_from_reference
from sticker import inpaint
from scipy import ndimage
from rembg import remove, new_session
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); cat = catalog(); S = 1.875
fr = Image.open(f"{R}/f0.png").convert("RGB").resize((1080, 1920), Image.LANCZOS); a = np.array(fr)
# (bbox in 576x1024 ref px, kicksor product)
B = [((222, 190, 378, 275), 34), ((135, 314, 311, 394), 292), ((300, 346, 466, 434), 232), ((66, 420, 263, 540), 8),
     ((303, 476, 488, 564), 281), ((138, 546, 349, 664), 265), ((348, 614, 522, 699), 342), ((28, 640, 250, 784), 437),
     ((251, 693, 449, 801), 90), ((94, 811, 292, 899), 244), ((321, 833, 519, 919), 89)]
ses = new_session("isnet-general-use"); mask = np.zeros(a.shape[:2], bool); info = []
for bi, ((x0, y0, x1, y1), k) in enumerate(B):
    pd = (22, 16) if bi == 0 else (28, 24)
    X0, Y0, X1, Y1 = [int(v * S) for v in (x0 - pd[0], y0 - pd[1], x1 + pd[0], y1 + pd[1])]
    m = np.array(remove(fr.crop((X0, Y0, X1, Y1)), session=ses).split()[3]) > 100
    mg = m.copy()
    cr = np.array(fr.crop((X0, Y0, X1, Y1))).astype(int); lum = cr.mean(2); sat = cr.max(2) - cr.min(2)
    needle = (cr[..., 1] >= cr[..., 0] - 6) & (cr[..., 1] > cr[..., 2] + 6) & (lum < 175)
    beige = (lum > 195) & (sat < 35); light = (lum > 150) & (cr[..., 0] > cr[..., 2] + 40) & (sat < 120) & (cr[..., 1] > 140)
    cm = ndimage.binary_opening(~needle & ~beige & ~light, iterations=3); lab2, n2 = ndimage.label(cm)
    if n2:
        sz2 = ndimage.sum(cm, lab2, range(1, n2 + 1)); cm = np.isin(lab2, [i + 1 for i in range(n2) if sz2[i] > 1500])
        touch = np.unique(lab2[ndimage.binary_dilation(m, iterations=4) & cm]); m = m | (np.isin(lab2, touch[touch > 0]) & cm)
    if bi == 0:   # keep the tree tip: drop needle-green pixels from the top boot's mask
        cr = np.array(fr.crop((X0, Y0, X1, Y1))).astype(int); m &= ~((cr[..., 1] > cr[..., 2] + 8) & (cr[..., 1] >= cr[..., 0] - 5) & (cr.mean(2) < 150))
    lab, n = ndimage.label(m); sz = ndimage.sum(m, lab, range(1, n + 1)) if n else []
    m = np.isin(lab, [i + 1 for i in range(n) if sz[i] > .08 * max(sz)]) if n else m
    mask[Y0:Y1, X0:X1] |= ndimage.binary_dilation(m, iterations=9 if bi == 0 else 14); m = mg & m
    ys, xs = np.nonzero(m); c = np.cov(np.vstack([xs, ys])); ev, evec = np.linalg.eigh(c); v = evec[:, 1]
    ang = np.degrees(np.arctan2(v[1], v[0])); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
    e = max(2, (xs.max() - xs.min()) // 6); hl = m[:, :xs.min() + e].any(1).sum(); hr = m[:, xs.max() - e:].any(1).sum()
    full = np.zeros(a.shape[:2], bool); full[Y0:Y1, X0:X1] = m
    info.append((full, xs.max() - xs.min(), ang, k, (X0 + xs.mean(), Y0 + ys.mean())))
def texfill(a, mask):
    """fill masked pixels with real texture copied from shifted unmasked places (tree stays a tree)"""
    o = a.copy(); todo = mask.copy(); H, W = mask.shape
    f = a.astype(int); g = (f[..., 1] > f[..., 2] + 8) & (f.mean(2) < 170)           # tree needles
    hull = ndimage.binary_fill_holes(ndimage.binary_closing(g | mask, iterations=25))
    for dy, dx in ((190, 0), (-190, 0), (300, 0), (-300, 0), (0, 200), (0, -200), (150, 150), (150, -150), (-150, 150), (-150, -150), (420, 0)):
        src = np.zeros_like(mask); okm = np.ones_like(mask)
        ys, xs = np.nonzero(todo); sy, sx = ys + dy, xs + dx; v = (sy >= 0) & (sy < H) & (sx >= 0) & (sx < W)
        ys, xs, sy, sx = ys[v], xs[v], sy[v], sx[v]; good = ~mask[sy, sx] & (hull[sy, sx] == hull[ys, xs])
        o[ys[good], xs[good]] = a[sy[good], sx[good]]; todo[ys[good], xs[good]] = False
    o = np.clip(inpaint(o, todo, 10), 0, 255).astype(np.uint8) if todo.any() else o
    soft = ndimage.gaussian_filter(mask.astype(float), 3)[..., None]; edge = (soft > .02) & (soft < .98)
    bl = np.stack([ndimage.gaussian_filter(o[..., c].astype(float), 1.5) for c in range(3)], -1)
    return np.where(edge, bl, o).astype(np.uint8)
bg = Image.fromarray(texfill(a, mask))
dd = ImageDraw.Draw(bg); col = bg.getpixel((300, 60)); dd.rectangle((20, 100, 470, 400), fill=col)   # remove first-frame lyric
def place(b, mx, my):
    m = np.zeros(a.shape[:2], bool); bm = np.array(b.split()[3]) > 100; x, y = int(mx - b.width / 2), int(my - b.height / 2)
    ys, xs = np.nonzero(bm); ys, xs = ys + y, xs + x; v = (ys >= 0) & (ys < m.shape[0]) & (xs >= 0) & (xs < m.shape[1]); m[ys[v], xs[v]] = True; return m
for full, w, ang, k, (mx, my) in info:
    b0 = cut(prod(cat, k)); best = None
    for fl in (0, 1):
        bb = b0.transpose(Image.FLIP_LEFT_RIGHT) if fl else b0; bb = bb.resize((int(w * 1.1), int(bb.height * w * 1.1 / bb.width)), Image.LANCZOS)
        for da in (-16, -8, 0, 8, 16):
            r = bb.rotate(-(ang + da), expand=True, resample=Image.BICUBIC); pm = place(r, mx, my)
            iou = (pm & full).sum() / (pm | full).sum()
            if best is None or iou > best[0]: best = (iou, r)
    b = best[1]; print(k, round(best[0], 2))
    sh = Image.new("RGBA", b.size, (0, 0, 0, 0)); sh.putalpha(b.split()[3].point(lambda v: int(v * .35)).filter(ImageFilter.GaussianBlur(8)))
    bg.paste(Image.new("RGB", b.size, (20, 25, 15)), (int(mx - b.width / 2 + 6), int(my - b.height / 2 + 12)), sh)
    bg.paste(b, (int(mx - b.width / 2), int(my - b.height / 2)), b)
bg.save(f"{O}/bg.png"); Image.fromarray((mask * 255).astype(np.uint8)).save(f"{O}/mask.png"); print("bg ok")
overlay_from_reference(f"{O}/bg.png", f"{R}/v.mp4", (12, 60, 300, 215), f"{O}/tree.mp4", scale=S)
print("video ok")
