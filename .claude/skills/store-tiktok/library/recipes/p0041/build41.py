"""SR's own 'Adidas Predator 😍' video, new angle: same video (silhouette, lyrics, audio, srsneakers00.com) with
Nike Mercurials and 'Nike Mercurial 😍' in the thought bubble. Static overlay (boots never move), upscaled to 1080x1920."""
import sys, os, subprocess; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, OUT = sys.argv[1], sys.argv[2]; cat = catalog(); k = 1080 / 576; W, H = 1080, 1920
BOX = [(22, 20, 262, 166), (296, 20, 570, 145), (40, 205, 222, 295), (225, 205, 395, 295), (398, 205, 568, 295), (0, 325, 185, 425),
       (190, 328, 268, 515), (15, 445, 195, 525), (398, 595, 568, 688), (195, 722, 378, 828), (398, 735, 568, 828)]
KS = [442, 328, 429, 407, 426, 457, 322, 586, 381, 314, 2]
BG = tuple(int(v) for v in np.median(np.array(Image.open(R + "/f.png").convert("RGB"))[900:1000, 20:556].reshape(-1, 3), 0))
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
for (x0, y0, x1, y1), q in zip(BOX, KS):
    b = [int(v * k) for v in (x0, y0, x1, y1)]; d.rectangle([b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6], fill=BG)
    c = cut(prod(cat, q))
    if q == KS[6]: c = c.rotate(-75, expand=True)
    c = fit(c, (b[2] - b[0]) * .97, (b[3] - b[1]) * .95); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paste_c(lay, c, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, shadow=.25, off=(0, 8), blur=8); ov = Image.alpha_composite(ov, lay); d = ImageDraw.Draw(ov)
d.ellipse([int(v * k) for v in (318, 372, 548, 478)], fill="white")          # old bubble text out (inside the cloud)
f = ImageFont.truetype(A + "Inter.ttf", 50); d.text((W * 0.677, 395 * k), "Nike", font=f, fill="black", anchor="mm")
tw = d.textlength("Mercurial", font=f); e = emoji("1f60d", 46); cx = W * 0.677 - e.width / 2 - 4
d.text((cx, 445 * k), "Mercurial", font=f, fill="black", anchor="mm"); ov.paste(e, (int(cx + tw / 2 + 8), int(445 * k - 23)), e)
d.rectangle([int(v * k) for v in (120, 880, 456, 930)], fill=BG)          # srsneakers00.com -> kicksor.com
d.text((W / 2, 905 * k), "kicksor.com", font=ImageFont.truetype(A + "Poppins-SemiBold.ttf", 40), fill=(55, 55, 55), anchor="mm")
ov.save("ov41.png")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{R}/v.mp4", "-i", "ov41.png", "-filter_complex",
                f"[0:v]scale={W}:{H}:flags=lanczos[v];[v][1:v]overlay=0:0", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "copy", OUT], check=True); print("ok")
