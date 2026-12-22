"""Video building blocks (ffmpeg). All outputs are 1080x1920 H.264 TikTok-ready."""
import subprocess, os, tempfile
from common import *
def run(cmd): subprocess.run(cmd, check=True, capture_output=True)
def slideshow(images, durations, out, audio=None):
    """images: list of paths (any size, letterboxed to 1080x1920); durations in seconds. Optional audio (trimmed)."""
    lst = out + ".txt"
    with open(lst, "w") as fh:
        for f, d in zip(images, durations): fh.write(f"file '{os.path.abspath(f)}'\nduration {d}\n")
        fh.write(f"file '{os.path.abspath(images[-1])}'\n")
    vf = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:white,fps=30,format=yuv420p"
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst]
    if audio: cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-shortest"]
    run(cmd + ["-vf", vf, "-c:v", "libx264", "-crf", "18", out]); os.remove(lst); return out
def scroll_video(shot, out, seconds=7, caption=None, emos=(), audio=None):
    """Slow eased scroll down a tall store screenshot, optional TikTok caption on top (POV videos)."""
    full = Image.open(shot).convert("RGB"); full = full.resize((1080, int(full.height * 1080 / full.width)), Image.LANCZOS)
    fr = tempfile.mkdtemp(dir=WORK); n = 30 * seconds
    for i in range(n):
        t = i / (n - 1); y = int(max(0, full.height - 1920) * (t * t * (3 - 2 * t)))
        f = full.crop((0, y, 1080, y + 1920))
        if caption:
            for li, line in enumerate(caption):
                tt_text(f, line, 540, 900 + li * 100 - (len(caption) - 1) * 50, 84, emos=emos if li == len(caption) - 1 else ())
        f.save(f"{fr}/{i:04d}.jpg", quality=90)
    cmd = ["ffmpeg", "-y", "-framerate", "30", "-i", f"{fr}/%04d.jpg"]
    if audio: cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-shortest"]
    run(cmd + ["-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "20", out]); return out
def kenburns(image, out, seconds=4, zoom=1.12):
    """Slow push-in on one image (product reveal)."""
    n = 30 * seconds
    run(["ffmpeg", "-y", "-loop", "1", "-i", image, "-vf",
         f"scale=2160:3840,zoompan=z='1+({zoom}-1)*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30,format=yuv420p",
         "-t", str(seconds), "-c:v", "libx264", "-crf", "18", out]); return out
def concat(videos, out):
    lst = out + ".txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(v)}'\n" for v in videos))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out]); os.remove(lst); return out
def add_audio(video, audio, out):
    run(["ffmpeg", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", out]); return out
def overlay_from_reference(bg_png, ref_video, region, out, scale=1.5, dark_only_above=None):
    """Re-make a reference video on a new background while keeping its animated text (lyrics/karaoke) in sync:
    region=(x0,y0,x1,y1) in reference pixels where the text appears; dark pixels there are copied frame by frame
    (scaled by `scale`) onto bg_png. The reference audio is kept. dark_only_above=y: above that y copy only near-black."""
    import subprocess as sp
    bg = Image.open(bg_png).convert("RGB"); W, H = bg.size
    w0, h0 = [int(v) for v in sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                      "-of", "csv=p=0", ref_video], capture_output=True, text=True).stdout.strip().split(",")]
    rd = sp.Popen(["ffmpeg", "-loglevel", "error", "-i", ref_video, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=sp.PIPE)
    wr = sp.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                   "-i", ref_video, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-shortest", out], stdin=sp.PIPE)
    base = np.array(bg).astype(float); x0, y0, x1, y1 = region
    while True:
        buf = rd.stdout.read(w0 * h0 * 3)
        if len(buf) < w0 * h0 * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(h0, w0, 3)
        reg = np.array(Image.fromarray(fr[y0:y1, x0:x1]).resize((int((x1 - x0) * scale), int((y1 - y0) * scale)), Image.LANCZOS)).astype(float)
        lum = reg.mean(2); al = np.clip((235 - lum) / 100, 0, 1)
        if dark_only_above:
            top = int((dark_only_above - y0) * scale)
            if top > 0: al[:top] = np.clip((110 - lum[:top]) / 60, 0, 1)
        o = base.copy(); Y, X = int(y0 * scale), int(x0 * scale)
        sub = o[Y:Y + reg.shape[0], X:X + reg.shape[1]]; a3 = al[:sub.shape[0], :sub.shape[1], None]
        sub[:] = sub * (1 - a3) + reg[:sub.shape[0], :sub.shape[1]] * a3
        wr.stdin.write(o.astype(np.uint8).tobytes())
    wr.stdin.close(); wr.wait(); return out
def end_card(out, bg="white", text="LINK IN BIO", emos=("1f92b",)):
    """Branded last frame: logo, caption, domain."""
    cv = Image.new("RGB", (1080, 1920), bg); light = bg in ("black", (0, 0, 0))
    logo(cv, 540, 760, 760, light=light); tt_text(cv, text, 540, 1050, 110, emos=emos); footer(cv, 1250, light=light, size=52)
    cv.save(out, quality=95); return out
