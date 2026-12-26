"""Unboxing / product video from a reference video (YouTube, TikTok, or an AI clip) + the store's end card.
KEEPS THE REFERENCE'S OWN DIMENSIONS (landscape stays 16:9, vertical stays 9:16): never crop a landscape video to
vertical unless the user asks (they said so: "ma bdarora tkhalih btol").

usage: BRAND=kicksor WORK=... python3 -I unboxing.py spec.json
spec = {
  "video": "<path to v.mkv / v.webm / v.mp4>",
  "out": "<out dir>",
  "product": "<handle> or index",               # Shopify handle (preferred) or catalog index of the same boot/colourway for the end card
  "name": "PREDATOR ELITE FT FG",               # end-card title (optional, default = product title upper)
  "segments": [[0.5, 2.5, "Unboxing the|Predator Elite FT", "1f534"], [13, 2.2], ...],
                                                # [start, dur, optional text ('|' = new line), optional emoji codes,...]
                                                # omit "segments" to use the whole clip ("full": [start, dur])
  "full": [0, 11.6], "title": "Unboxing the|Predator Elite FT", "title_emojis": ["1f5a4", "1f49a"], "title_secs": 3,
  "music": "<music.mp3 from a TikTok link>",    # optional: replaces the original sound (fades out at the end)
  "keep_audio": true,                           # keep the original (ASMR) sound when no music is given
  "end_secs": 3.5, "price_colour": [20, 160, 120]
}
Writes <out>/unboxing.mp4 and a preview strip <out>/prev.jpg."""
import sys, os, json, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

def ff(*a): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, a)], check=True)
def probe(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", v],
                       capture_output=True, text=True).stdout.strip().split(",")
    return int(r[0]), int(r[1])
def has_audio(v):
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", v],
                               capture_output=True, text=True).stdout.strip())

def overlay(W, H, text, emos, f):
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if text:
        lines = text.split("|"); size = int(min(W, H) * (.078 if H > W else .075)); y0 = int(H * (.16 if H > W else .11))
        for i, l in enumerate(lines):
            tt_text(cv, l, W // 2, y0 + int(i * size * 1.22), size, emos=tuple(emos) if i == len(lines) - 1 else (), sw=max(6, size // 10))
    cv.save(f)

def end_card(W, H, p, name, domain, f, price_rgb):
    cv = Image.new("RGB", (W, H), (245, 245, 245)); d = ImageDraw.Draw(cv)
    if H >= W:   # vertical: logo / boot / name / price / domain stacked
        logo(cv, W // 2, int(H * .17), int(W * .52)); paste_c(cv, fit(cut(p), W * .85, H * .27), W // 2, int(H * .43), shadow=.25, off=(0, 22), blur=16)
        cx, y = W // 2, int(H * .615); tw = W * .9
    else:        # landscape: boot left, text right
        paste_c(cv, fit(cut(p), W * .47, H * .52), int(W * .27), H // 2, shadow=.25, off=(0, 22), blur=16)
        logo(cv, int(W * .735), int(H * .3), int(W * .27)); cx, y = int(W * .735), int(H * .46); tw = W * .45
    s = int(min(W, H) * .066)
    while d.textlength(name, font=inter("Black", s)) > tw and s > 20: s -= 2
    d.text((cx, y), name, font=inter("Black", s), fill=(15, 15, 15), anchor="mm")
    ps = int(min(W, H) * .06); d.text((cx, y + int(ps * 1.7)), price_str(p["price"]), font=inter("Bold", ps), fill=tuple(price_rgb), anchor="mm")
    bw, bh = int(min(W, H) * .56), int(min(W, H) * .1); by = y + int(ps * 3.6)
    d.rounded_rectangle((cx - bw // 2, by - bh // 2, cx + bw // 2, by + bh // 2), bh // 2, fill=(15, 15, 15))
    d.text((cx, by), domain, font=inter("Bold", int(bh * .45)), fill="white", anchor="mm"); cv.save(f)

if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); O = os.path.abspath(S["out"]); os.makedirs(O, exist_ok=True); V = os.path.abspath(S["video"])
    cat = catalog(); p = prod(cat, S["product"]); W0, H0 = probe(V)
    W, H = (1080, round(1080 * H0 / W0 / 2) * 2) if H0 > W0 else (1920, round(1920 * H0 / W0 / 2) * 2)
    music = S.get("music") and os.path.abspath(S["music"]); keep = S.get("keep_audio", True) and not music and has_audio(V)
    vf = f"scale={W}:{H},setsar=1,fps=30"; parts = []
    segs = S.get("segments") or [[*S.get("full", [0, 9999]), S.get("title", ""), *S.get("title_emojis", [])]]
    for i, sg in enumerate(segs):
        st, du = sg[0], sg[1]; text = sg[2] if len(sg) > 2 else ""; em = sg[3:] if len(sg) > 3 else []
        png = f"{O}/o{i}.png"; overlay(W, H, text, em, png); o = f"{O}/s{i:02d}.mp4"
        en = f":enable='lt(t,{S.get('title_secs', 3)})'" if not S.get("segments") else ""
        a = ["-map", "0:a", "-c:a", "aac", "-ar", "48000", "-ac", "2"] if keep else ["-an"]
        ff("-ss", st, "-t", du, "-i", V, "-i", png, "-filter_complex", f"[0:v]{vf}[v];[v][1:v]overlay=0:0{en}[o]", "-map", "[o]", *a,
           "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", o); parts.append(o)
    end_card(W, H, p, S.get("name") or p["t"].upper(), BRAND["domain"], f"{O}/end.png", S.get("price_colour", [220, 30, 50]))
    es = S.get("end_secs", 3.5); o = f"{O}/s99.mp4"
    if keep: ff("-loop", 1, "-t", es, "-i", f"{O}/end.png", "-f", "lavfi", "-t", es, "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", "-shortest", o)
    else: ff("-loop", 1, "-t", es, "-i", f"{O}/end.png", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "18", o)
    parts.append(o); open(f"{O}/list.txt", "w").write("".join(f"file '{x}'\n" for x in parts))
    ff("-f", "concat", "-safe", "0", "-i", f"{O}/list.txt", "-c", "copy", f"{O}/joined.mp4")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{O}/joined.mp4"], capture_output=True, text=True).stdout)
    if music:
        ff("-i", f"{O}/joined.mp4", "-i", music, "-filter_complex", f"[1:a]atrim=0:{dur},afade=t=out:st={max(0, dur - 1)}:d=1[a]", "-map", "0:v", "-map", "[a]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", f"{O}/unboxing.mp4")
    else: os.replace(f"{O}/joined.mp4", f"{O}/unboxing.mp4")
    ts = [0.8, dur * .4, dur * .7, dur - 1]; ims = []
    for j, t in enumerate(ts):
        ff("-ss", t, "-i", f"{O}/unboxing.mp4", "-frames:v", 1, "-vf", "scale=-1:400", f"{O}/p{j}.jpg"); ims.append(Image.open(f"{O}/p{j}.jpg"))
    strip = Image.new("RGB", (sum(i.width for i in ims), 400)); x = 0
    for i in ims: strip.paste(i, (x, 0)); x += i.width
    strip.save(f"{O}/prev.jpg"); print(f"{O}/unboxing.mp4", round(dur, 1), "s", W, "x", H)
