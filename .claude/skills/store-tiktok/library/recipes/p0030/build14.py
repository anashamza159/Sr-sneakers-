"""F50 logo video (Spanish post): reference frames kept (logo animation + logo bar), the boot under the logo
replaced with KICKSOR F50 side shots, same cut timing, same audio, 1:1 upscaled to 1080."""
import sys, os, subprocess; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
R, OUT = sys.argv[1], sys.argv[2]; cat = catalog(); S0, S = 576, 1080
SEG = [106, 118, 146, 167, 196, 220, 228, 249, 259, 270, 280, 302]
KS = [550, 335, 556, 242, 45, 333, 258, 93, 545, 358, 306]
shots = [fit(cut(prod(cat, k), 0), 500, 230) for k in KS]
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{R}/v.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, S0, S0, 3); n = len(fr)
ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S}x{S}", "-r", "30", "-i", "-",
                       "-i", f"{R}/v.mp4", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac",
                       "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
for i in range(n):
    im = Image.fromarray(fr[i])
    if SEG[0] <= i < SEG[-1]:
        j = max(q for q in range(len(SEG) - 1) if SEG[q] <= i)
        ImageDraw.Draw(im).rectangle((0, 150, S0, S0), fill="white"); paste_c(im, shots[j], S0 / 2, 340)
    ff.stdin.write(im.resize((S, S), Image.LANCZOS).tobytes())
ff.stdin.close(); ff.wait(); print("ok", n)
