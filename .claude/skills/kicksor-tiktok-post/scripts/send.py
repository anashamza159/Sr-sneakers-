"""Deliver a finished post to Telegram: photo album (+videos), the same files as documents, the sound, the caption.
usage: python3 -I send.py <folder> <audio.mp3|-> <audio title> <album caption> <post caption>
env: TG_TOKEN, TG_CHAT (from the user's message). Files: <folder>/slide*.jpg and <folder>/*.mp4"""
import sys, json, glob, subprocess, os
T, C = os.environ["TG_TOKEN"], os.environ["TG_CHAT"]; API = f"https://api.telegram.org/bot{T}"
out, audio, atitle, head, caption = sys.argv[1:6]
fs = sorted(glob.glob(out + "/slide*.jpg")) + sorted(glob.glob(out + "/*.mp4"))
def call(method, fields, files):
    cmd = ["curl", "-s", f"{API}/{method}"]
    for k, v in fields.items(): cmd += ["--form-string", f"{k}={v}"]
    for k, v in files.items(): cmd += ["-F", f"{k}=@{v}"]
    r = subprocess.run(cmd, capture_output=True, text=True).stdout; print(method, r[:40])
for kind in ("photo", "document"):
    for i in range(0, len(fs), 10):
        grp = fs[i:i + 10]; media = []; files = {}
        for j, f in enumerate(grp):
            t = kind if kind == "document" else ("video" if f.endswith(".mp4") else "photo")
            m = {"type": t, "media": f"attach://f{j}"}
            if j == 0 and i == 0 and kind == "photo": m["caption"] = head
            media.append(m); files[f"f{j}"] = f
        if len(grp) == 1:
            t = media[0]["type"]; call("send" + t.capitalize(), {"chat_id": C, "caption": head}, {t: grp[0]})
        else: call("sendMediaGroup", {"chat_id": C, "media": json.dumps(media)}, files)
if audio != "-": call("sendAudio", {"chat_id": C, "title": atitle}, {"audio": audio})
call("sendMessage", {"chat_id": C, "text": caption}, {})
