"""Download a reference video from YouTube (watch / shorts / youtu.be) or any yt-dlp site, plus a timestamped frame sheet.
usage: python3 -I fetch_video.py <url> <out_dir> [sheet_every_seconds]
-> <out>/v.<ext>, <out>/info.json (title, uploader, duration, width, height), <out>/sheet.jpg (labels = seconds).
YouTube sometimes answers "Sign in to confirm you're not a bot": this retries with other player clients
(the plain retry worked before). Shorts URLs are rewritten to watch?v= first."""
import sys, os, re, json, glob, subprocess
from PIL import Image, ImageDraw
url, out = sys.argv[1], sys.argv[2]; every = float(sys.argv[3]) if len(sys.argv) > 3 else 0
os.makedirs(out, exist_ok=True)
m = re.search(r"(?:shorts/|youtu\.be/|v=)([\w-]{11})", url)
if m and "youtu" in url: url = "https://www.youtube.com/watch?v=" + m.group(1)
ok = False
for client in (None, "web_safari", "mweb", "tv", "ios", "android", "web_embedded"):
    cmd = ["yt-dlp", "-q", "--no-playlist", "--no-warnings", "-f", "bv*[height<=2160]+ba/b", "-o", f"{out}/v.%(ext)s", "--write-info-json", url]
    if client: cmd[1:1] = ["--extractor-args", f"youtube:player_client={client}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if glob.glob(f"{out}/v.mkv") + glob.glob(f"{out}/v.mp4") + glob.glob(f"{out}/v.webm"): ok = True; break
    print("retry:", client or "default", (r.stderr.strip().splitlines() or [""])[-1][:120])
if not ok: sys.exit("yt-dlp could not download this video (all clients refused).")
v = [f for f in glob.glob(f"{out}/v.*") if not f.endswith(".json")][0]
d = json.load(open(f"{out}/v.info.json"))
info = {"file": v, "title": d.get("title"), "uploader": d.get("uploader"), "duration": d.get("duration"), "width": d.get("width"), "height": d.get("height")}
json.dump(info, open(f"{out}/info.json", "w"), ensure_ascii=False); os.remove(f"{out}/v.info.json")
dur = float(info["duration"] or 60); every = every or max(1, round(dur / 60, 1))
fr = f"{out}/fr"; os.makedirs(fr, exist_ok=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", v, "-vf", f"fps=1/{every},scale=240:-1", f"{fr}/%03d.jpg"], check=True)
fs = sorted(glob.glob(f"{fr}/*.jpg")); w, h = Image.open(fs[0]).size; c = 12 if w > h else 16
sh = Image.new("RGB", (w * c, h * ((len(fs) + c - 1) // c)))
for i, f in enumerate(fs):
    im = Image.open(f); dr = ImageDraw.Draw(im); dr.rectangle((0, 0, 44, 14), fill="black"); dr.text((2, 1), f"{i * every + every / 2:.0f}s", fill="yellow")
    sh.paste(im, ((i % c) * w, (i // c) * h))
sh.save(f"{out}/sheet.jpg", quality=75); print(info)
