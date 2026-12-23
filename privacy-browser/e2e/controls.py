"""Exercises the browser's other controls on the installed release build. Same set-up as scenarios.py.

    python3 controls.py prompts            one step
    python3 controls.py all                every step (about 20 minutes on an emulator without KVM)
"""
import os
import subprocess, sys, time
import scenarios
from scenarios import check, state, open_profiles
from device import *


def has(text):
    return lambda seen: any(text in s for s in seen)


def open_page(path, expect):
    sh(f"am start -a android.intent.action.VIEW -d '{SITE}{path}' -n {MAIN}")
    wait(expect, 60, contains=True)


def menu(item):
    tap("Menu")
    tap(item)


def pop_ups():
    fresh()
    open_page("/popup", "Pop-ups")
    wait("Pop-up blocked", 60)
    print("PASS an automatic pop-up is blocked and announced")
    tap("Always allow here")
    wait("Plain page")
    print("PASS it opens after Always allow here")


def prompts():
    fresh()
    open_page("/prompts", "none")
    tap("ask")
    wait("Proceed?")
    tap("OK")
    wait("confirm true")
    print("PASS confirm() shows a dialog and gets its answer")
    tap("locate")
    wait("Allow localhost to", contains=True)
    tap("Block")
    wait("geo denied 1")
    print("PASS a site must ask for location, and Block refuses it")
    tap("pick", contains=True)
    tap("two")
    wait("picked two")
    print("PASS drop-down lists work")


def downloads():
    fresh()
    open_page("/prompts", "none")
    tap("file")
    wait("Download file?")
    tap("Download")
    time.sleep(4)
    menu("Downloads")
    seen = labels()
    check("a page cannot choose a folder for its download", seen, lambda s: any("test file" in x and "/" not in x for x in s))
    listed = sh("ls -l /sdcard/Download")
    check("the file is complete in the Download folder", listed, lambda s: "300000" in s)


def bookmarks_and_history():
    fresh()
    open_page("/plain?mark", "Plain page")
    menu("Bookmark this page")
    time.sleep(2)
    menu("Bookmarks")
    wait("Plain mark")
    print("PASS bookmark saved and listed")
    back()
    menu("History")
    wait("Plain mark")
    print("PASS history lists the page")
    back()


def private_tab():
    fresh()
    menu("New private tab")
    wait("Private tab")
    tap("Search or enter address")
    sh("input text 'localhost:8099/plain?secret'")
    sh("input keyevent 66")
    wait("Plain page", 60)
    tap("Menu")
    tap("History")
    wait("History")
    time.sleep(1)
    check("a private page is not in history", labels(), lambda s: not any("secret" in x for x in s))
    stop()
    launch()
    wait("Menu", 60)
    check("private tabs are gone after a restart", labels(), lambda s: not any("secret" in x or "Private tab" in x for x in s))


def find_in_page():
    fresh()
    open_page("/plain?find", "Plain page")
    menu("Find in page")
    time.sleep(1)
    sh("input text 'plain'")
    wait("1/1", 30)
    print("PASS find counts its matches")
    tap("Close find")


def site_javascript():
    fresh()
    open_page("/prompts", "none")
    tap("Not secure. Site settings")
    tap("JavaScript")
    tap("Blocked")
    back()
    wait("scripts are off", 60)
    print("PASS JavaScript can be switched off for one site")
    tap("Not secure. Site settings")
    tap("JavaScript")
    tap("Use global setting", contains=True)
    back()
    wait("none", 60)
    print("PASS and on again")


def manage_profiles():
    fresh()
    open_profiles()
    tap("More actions for Default")
    tap("Duplicate")
    scroll_to("More actions for Default copy")
    print("PASS duplicate")
    tap("More actions for Default copy")
    tap("Rename")
    tap("Name")
    sh("input text X")  # lands at either end of the old name
    tap("Save")
    wait("New profile")
    scroll_to("copy", contains=True)
    name = next(x for x in labels() if "copy" in x and "X" in x and not x.startswith("More"))
    print("PASS rename")
    tap(f"More actions for {name}")
    tap("Delete")
    wait(f"Delete {name}?")
    tap("Delete")
    time.sleep(2)
    check("delete", labels(), lambda s: name not in s)


def edit_active(field, choice):
    """Changes the active profile, which restarts the browser."""
    fresh()
    name = wait("Current profile: ", contains=True)["content-desc"].removeprefix("Current profile: ")
    menu("Settings")
    scroll_to(f"{name} profile", 6)
    tap(f"{name} profile")
    wait("Save")
    scroll_to(field, 12)
    tap(field)
    tap(choice)
    old = pid()
    tap("Save")
    tap("Save and restart")
    end = time.time() + 60
    while pid() in ("", old) and time.time() < end:
        time.sleep(1)
    wait("Menu", 60)


def webrtc(choice, expect_local, expect_stun):
    edit_active("WebRTC", choice)
    got = visit("/fp", "fp", 90)
    check(f"WebRTC {choice}: no server", got["iceLocal"], expect_local)
    check(f"WebRTC {choice}: with a STUN server", got["iceStun"], expect_stun)


PUBLIC = "203.0.113.7"
def rtc_standard():
    masked = lambda c: bool(c) and all(".local" in x or PUBLIC in x for x in c)
    webrtc("Standard", masked, lambda c: masked(c) and any(PUBLIC in x for x in c))
def rtc_relay(): webrtc("Relay only", [], [])
def rtc_off(): webrtc("Off", "unavailable", "unavailable")
def rtc_hide(): webrtc("Hide local network", [], lambda c: bool(c) and all(x.startswith(PUBLIC) for x in c))


def go(url):
    sh(f"am start -a android.intent.action.VIEW -d '{url}' -n {MAIN}")


def error_pages():
    """Needs server.mjs started with TLS_KEY and TLS_CERT."""
    fresh()
    go("https://no-such-site.invalid/")
    wait("Address not found", 60)
    print("PASS unknown address has its own page")
    go("https://10.0.2.2:8443/plain")
    wait("Accept the risk and continue", 60)
    print("PASS a false certificate stops the page")
    tap("Accept the risk and continue")
    wait("Plain page", 60)
    print("PASS and can be accepted on purpose")


def https_only():
    """HTTPS only stops a site without encryption until the user agrees. Needs an `adb root` device."""
    # The engine exempts localhost and local addresses, so the test needs a site with a real name.
    sh("cp /system/etc/hosts /data/local/tmp/hosts; echo '127.0.0.1 plain.example.com' >> /data/local/tmp/hosts; "
       "chmod 644 /data/local/tmp/hosts; chcon u:object_r:system_file:s0 /data/local/tmp/hosts; mount --bind /data/local/tmp/hosts /system/etc/hosts")
    try:
        fresh()
        go("http://plain.example.com:8099/plain")
        wait("No secure version of this site", 90)
        print("PASS HTTPS only stops a site without encryption")
        tap("Continue without encryption")
        wait("Plain page", 60)
        print("PASS and opens it when the user agrees")
    finally:
        sh("umount /system/etc/hosts")


def template(name):
    """Opens a new profile made from a template and reads the app's own check page."""
    fresh()
    open_profiles()
    tap("New profile")
    tap("Template")
    scroll_to(name, 3)
    tap(name)
    tap("Create")
    wait("New profile")
    back()
    fresh()
    switch_to(name)
    self_check(name)


def self_check(name):
    """Reads the verdict of the built-in page that compares the profile with what the engine reports."""
    menu("Settings")
    scroll_to("Check what pages see", 6)
    tap("Check what pages see")
    end = time.time() + 60
    while time.time() < end:
        seen = labels()
        if any("The profile is applied" in x or "Differs from" in x for x in seen):
            break
    check(f"{name}: built-in check", seen, has("The profile is applied"))
    return seen


def canvas_modes():
    """Compares three readouts of the same drawing, before and after a restart."""
    def twice(choice):
        edit_active("Canvas", choice)
        first = visit("/fp", "fp", 90)
        fresh()
        second = visit("/fp", "fp", 90)
        if choice != "Block readout":  # which returns different random data every time
            check(f"Canvas {choice}: one page reads the same picture twice", first["canvas"], first["canvasAgain"])
        return first["canvas"], second["canvas"], first["canvasLength"]
    edit_active("Canvas", "Block readout")  # so that each choice below is a change
    plain, noise, blocked = twice("Standard"), twice("Randomise"), twice("Block readout")
    check("Standard is the same after a restart", plain[0], plain[1])
    check("Randomise differs from the real picture and after a restart", len({plain[0], *noise[:2]}), 3)
    check("Block hides the picture", blocked, lambda b: b[0] not in (plain[0], *noise[:2]))
    print("     readouts", plain, noise, blocked)


def compact(): template("Android phone, compact")
def tablet(): template("Android tablet")
def mac(): template("Mac desktop")
def linux(): template("Linux desktop")


def reset_profile():
    """Resets the active profile: real values again, website data untouched."""
    fresh()
    name = wait("Current profile: ", contains=True)["content-desc"].removeprefix("Current profile: ")
    open_profiles()
    scroll_to(f"More actions for {name}")
    tap(f"More actions for {name}")
    tap("Reset to default")
    wait(f"Reset {name}?")
    old = pid()
    tap("Reset")
    end = time.time() + 60
    while pid() in ("", old) and time.time() < end:
        time.sleep(1)
    wait("Menu", 60)
    got = visit("/fp", "fp", 90)
    check("reset brings back the real user agent", got["userAgent"], lambda u: "Android" in u and "Tablet" not in u)
    check("reset brings back the real screen", got["screen"], lambda x: not x.startswith("800x1280"))


def light_theme():
    fresh()
    menu("Settings")
    scroll_to("Theme", 6)
    tap("Theme")
    tap("Light")
    wait("Theme")
    seen = labels()
    check("theme shows the choice", seen, has("Light"))


STEPS = [error_pages, compact, tablet, mac, linux, pop_ups, prompts, downloads, bookmarks_and_history, private_tab, find_in_page, site_javascript, manage_profiles,
         rtc_standard, rtc_relay, rtc_off, rtc_hide,
         canvas_modes, reset_profile, light_theme, https_only]

if __name__ == "__main__":
    for name in [f.__name__ for f in STEPS] if sys.argv[1:] == ["all"] else sys.argv[1:]:
        start = time.time()
        print(f"-- {name}", flush=True)
        globals()[name]()
        print(f"   {time.time() - start:.0f} s", flush=True)
    sys.exit(0 if scenarios.ok else 1)
