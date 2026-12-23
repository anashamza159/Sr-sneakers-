"""Exercises the browser's other controls on the installed release build. Same set-up as scenarios.py.

    python3 controls.py prompts            one step
    python3 controls.py all                every step (about 20 minutes on an emulator without KVM)
"""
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
    open_page("/prompts", "none")
    wait("Pop-up blocked")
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
    tap("one")
    tap("two")
    wait("two")
    print("PASS drop-down lists work")


def downloads():
    fresh()
    open_page("/prompts", "none")
    tap("file")
    wait("downloaded", contains=True)
    menu("Downloads")
    seen = labels()
    check("a page cannot choose a folder for its download", seen, lambda s: any("test file" in x and "/" not in x for x in s))
    listed = sh("ls -l /sdcard/Download")
    check("the file is complete in the Download folder", listed, lambda s: "300000" in s)


def bookmarks_and_history():
    fresh()
    open_page("/plain?mark", "Plain page")
    menu("Bookmark this page")
    wait("Bookmark added")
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
    time.sleep(2)
    check("find counts its matches", labels(), lambda s: "1/1" in s or "1 of 1" in s)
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
    wait("More actions for Default copy")
    print("PASS duplicate")
    scroll_to("More actions for Default copy")
    tap("More actions for Default copy")
    tap("Rename")
    tap("Name")
    sh("input keyevent 123")
    sh("input text X")
    tap("Save")
    wait("More actions for Default copyX")
    print("PASS rename")
    tap("More actions for Default copyX")
    tap("Delete")
    wait("Delete Default copyX?")
    tap("Delete")
    time.sleep(2)
    check("delete", labels(), lambda s: not any("copyX" in x for x in s))


def webrtc(choice, expect_local, expect_stun):
    """Changes the active profile, which restarts the browser, then asks the page what it can see."""
    fresh()
    open_profiles()
    tap("Edit")
    wait("Save")
    scroll_to("WebRTC", 12)
    tap("WebRTC")
    tap(choice)
    old = pid()
    tap("Save")
    tap("Save and restart")
    end = time.time() + 60
    while pid() in ("", old) and time.time() < end:
        time.sleep(1)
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


STEPS = [pop_ups, prompts, downloads, bookmarks_and_history, private_tab, find_in_page, site_javascript, manage_profiles,
         rtc_standard, rtc_relay, rtc_off, rtc_hide]

if __name__ == "__main__":
    for name in [f.__name__ for f in STEPS] if sys.argv[1:] == ["all"] else sys.argv[1:]:
        start = time.time()
        print(f"-- {name}", flush=True)
        globals()[name]()
        print(f"   {time.time() - start:.0f} s", flush=True)
    sys.exit(0 if scenarios.ok else 1)
