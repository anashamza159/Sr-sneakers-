"""List the latest posts of a TikTok profile, and optionally download them all with fetch_post.py.
usage: python3 -I fetch_profile.py <@user or profile url> [out_dir_prefix]
The full profile list is blocked for scrapers (tikwm user/posts = Cloudflare, tiktok.com = "Something went wrong"),
so this reads the public creator EMBED (https://www.tiktok.com/embed/@user), which gives the latest ~7 posts.
Tell the user only the latest ones were reachable and ask for links if they want older posts."""
import sys, os, re, json, time, subprocess, urllib.request
u = sys.argv[1]; m = re.search(r"@([\w.]+)", u); user = m.group(1) if m else u.strip("@/")
h = urllib.request.urlopen(urllib.request.Request(f"https://www.tiktok.com/embed/@{user}", headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}), timeout=60).read().decode()
d = json.loads(re.search(r'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', h, re.S).group(1))
vids = []
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "videoList": vids.extend(v)
            walk(v)
    elif isinstance(o, list): [walk(x) for x in o]
walk(d)
posts = [{"id": v["id"], "url": f"https://www.tiktok.com/@{user}/video/{v['id']}", "desc": (v.get("desc") or "").replace("\n", " "), "plays": v.get("playCount")} for v in vids]
for p in posts: print(p["id"], p["plays"], p["desc"][:80])
if len(sys.argv) > 2:
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    json.dump(posts, open(f"{sys.argv[2]}profile.json", "w"), ensure_ascii=False, indent=1)
    here = os.path.dirname(os.path.abspath(__file__))
    for i, p in enumerate(posts):
        subprocess.run([sys.executable, "-I", f"{here}/fetch_post.py", p["url"], f"{sys.argv[2]}{i}"]); time.sleep(2)
