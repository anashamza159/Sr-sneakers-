"""'F50 are better than Mercurials' -> Spanish. 1:1 video, sole + side toe-up pairs on white, cut timing and audio
taken from the reference (frames at 30 fps, detected with b/cuts.py)."""
import sys, os, json, subprocess; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, OUT = sys.argv[1], sys.argv[2]; cat = catalog(); S = 1080; FPS = 30; N = 419
FI = "/usr/share/fonts/opentype/inter/Inter-BoldItalic.otf"
# picked by eye on sole sheets (gallery photo 2 = soleplate on these listings; pair/heel shots rejected)
F = [(k, 2) for k in (556, 242, 93, 45, 333, 258, 545, 335, 358)]
M = [(k, 2) for k in (248, 329, 240, 86, 587, 231, 269, 270, 426, 324, 314, 313, 236, 232, 586, 253, 423, 424, 579)]
B = [0, 12, 25, 39, 53, 67, 81, 94, 108, 127, 166, 196, 202, 216, 229, 243, 257, 270, 284, 298, 311, 325, 339, 352, 366, 380, 394, 407, 419]
CAPS = [(0, 126, "“Las F50 son mejores que las Mercurial”", "white"), (126, 132, "Habla", "white"), (132, 144, "Habla, habla, habla", "white"),
        (144, 151, "pero", "white"), (151, 168, "pero no serás", "white"), (168, 196, "Yo", (230, 20, 20))]
def toe_left_side(im):      # side view: heel (collar) is the taller end -> put toe on the left
    a = np.array(im.split()[3]) > 40; col = a.sum(0); w = len(col)
    return im if col[: w // 4].mean() < col[-w // 4:].mean() else im.transpose(Image.FLIP_LEFT_RIGHT)
def toe_left_sole(im):      # sole: forefoot is the wider end
    a = np.array(im.split()[3]) > 40; col = a.sum(0); w = len(col)
    return im if col[: w // 3].max() >= col[-w // 3:].max() else im.transpose(Image.FLIP_LEFT_RIGHT)
def pair(k, s):
    p = prod(cat, k); cv = Image.new("RGB", (S, S), "white")
    so = toe_left_sole(cut(p, s)).rotate(-90, expand=True); si = toe_left_side(cut(p, 0)).rotate(-90, expand=True)
    paste_c(cv, fit(so, 250, 610), 420, 545); paste_c(cv, fit(si, 250, 610), 655, 545); return cv
def caption(cv, t, col):
    d = ImageDraw.Draw(cv); f = ImageFont.truetype(FI, 50); tw = d.textlength(t, font=f)
    d.rectangle((S / 2 - tw / 2 - 26, 916, S / 2 + tw / 2 + 26, 1018), fill="black")
    d.text((S / 2, 967), t, font=f, fill=col, anchor="mm")
seq = F + M; frames = []
pairs = [pair(k, s) for k, s in seq[: len(B) - 1]]
ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S}x{S}", "-r", str(FPS), "-i", "-",
                       "-i", f"{R}/v.mp4", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac",
                       "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
for i in range(N):
    seg = max(j for j in range(len(B) - 1) if B[j] <= i); cv = pairs[seg].copy()
    for a, b, t, c in CAPS:
        if a <= i < b: caption(cv, t, c)
    ff.stdin.write(cv.tobytes())
ff.stdin.close(); ff.wait(); json.dump([k for k, _ in seq[: len(B) - 1]], open(OUT + ".json", "w")); print("ok", len(pairs))
