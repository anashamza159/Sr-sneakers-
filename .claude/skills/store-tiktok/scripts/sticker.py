import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
def silhouette(im, thr=90):
    a = np.array(im.convert("RGB")).astype(int); m = a.max(2) < thr
    lab, n = ndimage.label(m); sz = ndimage.sum(m, lab, range(1, n + 1)); keep = lab == (np.argmax(sz) + 1)
    al = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    r = im.convert("RGBA"); r.putalpha(al); return r.crop(r.getbbox())
def inpaint(a, mask, sigma=12):
    a = a.astype(float); w = (~mask).astype(float); out = a.copy()
    for s in (sigma, sigma * 2, sigma * 4):
        num = np.stack([ndimage.gaussian_filter(a[..., c] * w, s) for c in range(3)], -1); den = ndimage.gaussian_filter(w, s)[..., None]
        fillv = num / np.maximum(den, 1e-6); sel = mask & (den[..., 0] > 1e-3)
        out[sel] = fillv[sel]
    return out
def bubble(im, bgc=252, seed=None):
    """cloud/bubble sticker on a near-white background: low-saturation non-white blob containing seed point"""
    a = np.array(im.convert("RGB")).astype(int); sat = a.max(2) - a.min(2); lum = a.mean(2)
    m = (lum < bgc - 4) & (sat < 25)
    m = ndimage.binary_closing(m, iterations=3)
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    big = [i + 1 for i in range(n) if sz[i] > 0.005 * m.size and lum[lab == i + 1].mean() > 170]
    keep = np.isin(lab, big); keep = ndimage.binary_fill_holes(keep)
    al = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    return keep, al
