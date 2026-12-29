"""Choosing products: visually diverse picks, colour classes, vertical (toe-up) cutouts."""
from concurrent.futures import ThreadPoolExecutor
from common import *
_small = {}
def thumb(p):
    u = p["img"][0]
    if u not in _small:
        f = CC + hashlib.md5(("s" + u).encode()).hexdigest() + ".jpg"
        if os.path.exists(f): _small[u] = Image.open(f).convert("RGB")
        else: im = fetch_url(u, 200); im.save(f); _small[u] = im
    return _small[u]
def _hist(p):
    try: x = np.array(thumb(p).resize((60, 60))).reshape(-1, 3)
    except Exception: return None
    x = x[x.min(1) < 230]
    if len(x) < 50: return None
    h, _ = np.histogramdd(x // 64, bins=(4, 4, 4), range=((0, 4),) * 3); return (h / h.sum()).ravel()
def diverse(cat, ks, n, sort_hue=True):
    """n picks from ks that look as different as possible (colour histograms), sorted by hue."""
    with ThreadPoolExecutor(16) as ex: hs = dict(zip(ks, ex.map(lambda k: _hist(cat[k]), ks)))
    ks = [k for k in ks if hs[k] is not None]
    if not ks: return []
    sel = [ks[0]]
    while len(sel) < min(n, len(ks)):
        sel.append(max((k for k in ks if k not in sel), key=lambda k: min(np.abs(hs[k] - hs[s]).sum() for s in sel)))
    if not sort_hue: return sel
    def hue(k):
        x = np.array(thumb(cat[k]).convert("HSV").resize((60, 60))).reshape(-1, 3); x = x[x[:, 1] > 80]
        return np.median(x[:, 0]) if len(x) > 30 else 999
    return sorted(sel, key=hue)
COLORS = [("red", 345, 15), ("orange", 15, 40), ("yellow", 45, 70), ("green", 75, 160), ("cyan", 170, 210), ("blue", 210, 250), ("purple", 255, 300), ("pink", 300, 345)]
def colour_feats(p):
    try: x = np.array(thumb(p).convert("RGB")).reshape(-1, 3) / 255.
    except Exception: return None
    mx = x.max(1); mn = x.min(1); sat = (mx - mn) / (mx + 1e-6); obj = (mn < 0.9) | (sat > 0.15)
    if obj.sum() < 300: return None
    y = x[obj]; M = y.max(1); d = M - y.min(1) + 1e-9; s = d / (M + 1e-9); r, g, b = y[:, 0], y[:, 1], y[:, 2]
    h = np.where(M == r, ((g - b) / d) % 6, np.where(M == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    col = (s > 0.35) & (M > 0.25)
    f = {"white": float(((s < 0.15) & (M > 0.75)).mean()), "black": float((M < 0.25).mean())}
    for name, lo, hi in COLORS:
        sel = ((h >= lo) | (h < hi)) if lo > hi else ((h >= lo) & (h < hi)); f[name] = float((col & sel).mean())
    return f
def by_colour(cat, ks, colour, n=24):
    """Candidates ranked by how much of the boot is `colour`. ALWAYS check them on a contact_sheet before using."""
    with ThreadPoolExecutor(24) as ex: fs = dict(zip(ks, ex.map(lambda k: colour_feats(cat[k]), ks)))
    return sorted([k for k in ks if fs[k]], key=lambda k: -fs[k][colour])[:n]
def contact_sheet(cat, ks, out, cols=8):
    rows = (len(ks) + cols - 1) // cols; sh = Image.new("RGB", (cols * 200, rows * 220), "white"); d = ImageDraw.Draw(sh)
    for i, k in enumerate(ks):
        im = thumb(cat[k]).copy(); im.thumbnail((200, 200)); x, y = (i % cols) * 200, (i // cols) * 220
        sh.paste(im, (x, y)); d.text((x + 3, y + 202), f"{k} {cat[k]['t'][:22]} {cat[k]['price']}", fill="black")
    sh.save(out); return out
def vertical(p, j=0):
    """Side-view cutout rotated so the toe points up (for the vertical 'ranking grid' layouts)."""
    r = cut(p, j); m = np.array(r.split()[3]) > 0; e = max(1, m.shape[1] // 7)
    hl = m[:, :e].any(1).sum(); hr = m[:, -e:].any(1).sum()
    r = r.rotate(-90 if hl < hr else 90, expand=True, resample=Image.BICUBIC); return r.crop(r.getbbox())

def sole_index(p, tries=(2, 3, 4, 5)):
    """Gallery index of the soleplate photo (boot seen from below): ONE compact convex piece (solidity ~0.9+), long,
    no ankle collar, no studs sticking out of the outline. Returns None if no photo looks like a sole. Check on a sheet."""
    from scipy.spatial import ConvexHull
    from scipy import ndimage as ndi
    best, bi = 0, None
    for j in tries:
        if j >= len(p["img"]): break
        try: m = np.array(cut(p, j).split()[3].resize((240, 240 * cut(p, j).height // max(1, cut(p, j).width)))) > 60
        except Exception: continue
        h, w = m.shape
        if h == 0 or w < h * 2.0: continue
        lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)) if n else [0]
        if n == 0 or (sorted(sz)[-2] if n > 1 else 0) > .08 * max(sz): continue            # two boots -> pair shot
        ys, xs = np.nonzero(lab == np.argmax(sz) + 1)
        try: hull = ConvexHull(np.c_[xs, ys]).volume
        except Exception: continue
        sol = len(xs) / hull
        if sol > best: best, bi = sol, j
    return bi if best > .86 else None
def side_sole(p, angle=-22, sole=None, gap=.32):
    """Boot side view over its soleplate, tilted, like the 'pair shots' fan pages use (side on top, sole behind)."""
    s = sole if sole is not None else sole_index(p)
    a = cut(p, 0); b = cut(p, s) if s is not None else None
    W = a.width; cv = Image.new("RGBA", (int(W * 1.25), int(a.height * 2.6)), (0, 0, 0, 0))
    if b is not None:
        b = b.resize((int(W * .95), int(b.height * W * .95 / b.width)), Image.LANCZOS); cv.paste(b, (int(W * .02), int(a.height * (1 + gap) - b.height * .1)), b)
    cv.paste(a, (int(W * .22), int(a.height * .45)), a)
    r = cv.rotate(angle, expand=True, resample=Image.BICUBIC); return r.crop(r.getbbox())
