"""Drives the installed app through adb the way a person would: it reads the screen and taps."""
import json, os, re, subprocess, time, urllib.request, xml.etree.ElementTree as ET

PKG = "app.facet.browser"
MAIN = f"{PKG}/.ui.MainActivity"
SITE = "http://localhost:8099"
ADB = ["adb"]


def sh(cmd, timeout=60):
    return subprocess.run(ADB + ["shell", cmd], capture_output=True, text=True, timeout=timeout).stdout


def nodes():
    for _ in range(6):
        text = sh("rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; cat /sdcard/ui.xml 2>/dev/null")
        if "<hierarchy" in text:
            return [n.attrib for n in ET.fromstring(text[text.index("<?xml"):]).iter("node")]
    return []


def find(label, contains=False):
    for n in nodes():
        for value in (n["text"], n["content-desc"]):
            if value == label or (contains and label in value):
                return n
    return None


def wait(label, seconds=40, contains=False):
    end = time.time() + seconds
    while time.time() < end:
        n = find(label, contains)
        if n:
            return n
    raise AssertionError(f"not on screen: {label!r}; saw {[n['text'] or n['content-desc'] for n in nodes() if n['text'] or n['content-desc']][:40]}")


def tap(label, seconds=40, contains=False):
    n = wait(label, seconds, contains)
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n["bounds"]))
    touch((x1 + x2) // 2, (y1 + y2) // 2)


def touch(x, y):
    """On an emulator its console is much faster than `input tap`, which starts a Java process every time."""
    console = [subprocess.run(ADB + ["emu", "event", "mouse", str(x), str(y), "0", down], capture_output=True, text=True) for down in "10"]
    if any(c.returncode for c in console):
        sh(f"input tap {x} {y}")
    time.sleep(0.4)


def scroll_to(label, swipes=8, contains=False):
    for _ in range(swipes):
        if find(label, contains):
            return
        sh("input swipe 360 1100 360 500 400")
    raise AssertionError(f"not found after scrolling: {label!r}")


def reports():
    return json.load(urllib.request.urlopen(f"http://localhost:{os.environ.get('PORT', 8099)}/reports"))


def visit(path, kind, seconds=60):
    """Opens a test page as a link from another app and returns what it reported."""
    before = reports().get(kind, {}).get("n", 0)
    sh(f"am start -a android.intent.action.VIEW -d '{SITE}{path}' -n {MAIN}")
    end = time.time() + seconds
    while time.time() < end:
        r = reports().get(kind)
        if r and r["n"] > before:
            return r["data"]
        time.sleep(1)
    raise AssertionError(f"{path} did not report")


def fresh():
    """Starts from a known screen, whatever an earlier step left open."""
    stop()
    launch()
    wait("Menu", 60)


def launch():
    sh(f"am start -W -n {MAIN}")


def stop():
    sh(f"am force-stop {PKG}")


def pid():
    return sh(f"pidof {PKG}").strip()


def switch_to(name, clear=False):
    """Uses the profile button, the confirmation dialog and its data choice."""
    old = pid()
    tap("Switch profile")
    tap(name)
    wait("Switching your browser profile will change", contains=True)
    if clear:
        tap("Clear website data")
    tap("Continue")
    end = time.time() + 60
    while time.time() < end:
        if pid() not in ("", old):
            wait(f"Current profile: {name}", 60)
            return
        time.sleep(1)
    raise AssertionError("the browser did not restart")


def type_into(label, text):
    tap(label)
    sh(f"input text '{text.replace(' ', '%s')}'")


def back():
    sh("input keyevent 4")
    time.sleep(0.5)


def labels():
    return [n["text"] or n["content-desc"] for n in nodes() if n["text"] or n["content-desc"]]


def shot(path):
    with open(path, "wb") as f:
        f.write(subprocess.run(ADB + ["exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)
