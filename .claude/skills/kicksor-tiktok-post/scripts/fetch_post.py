"""Download a TikTok post (photos or video) + its sound with tikwm, and make a contact sheet.
usage: python3 -I fetch_post.py <tiktok_url> <out_dir>"""
import json, sys, os, subprocess, glob, urllib.request
from PIL import Image
url, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
r = json.load(urllib.request.urlopen(f"https://www.tikwm.com/api/?url={url}", timeout=60)); d = r.get("data") or {}
if not d: sys.exit(f"tikwm failed: {str(r)[:200]}")
ims = d.get("images") or []
for i, u in enumerate(ims): open(f"{out}/img{i}.jpg", "wb").write(urllib.request.urlopen(u).read())
if not ims:
    open(f"{out}/v.mp4", "wb").write(urllib.request.urlopen(d["play"]).read())
    os.makedirs(f"{out}/fr", exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{out}/v.mp4", "-vf", "fps=1/2.5,scale=240:-1", f"{out}/fr/%02d.jpg"], check=True)
if d.get("music"): open(f"{out}/music.mp3", "wb").write(urllib.request.urlopen(d["music"]).read())
json.dump({"title": d.get("title"), "author": d.get("author", {}).get("unique_id"), "images": len(ims), "duration": d.get("duration"),
           "music": d.get("music_info", {}).get("title")}, open(f"{out}/info.json", "w"), ensure_ascii=False)
fs = sorted(glob.glob(f"{out}/img*.jpg")) or sorted(glob.glob(f"{out}/fr/*.jpg"))
th = [Image.open(f).convert("RGB") for f in fs]; h = 700; th = [i.resize((int(i.width * h / i.height), h)) for i in th]
sh = Image.new("RGB", (sum(i.width for i in th) + 8 * len(th), h), "red"); x = 0
for i in th: sh.paste(i, (x, 0)); x += i.width + 8
sh.save(f"{out}/sheet.jpg", quality=85)
print(json.load(open(f"{out}/info.json")))
