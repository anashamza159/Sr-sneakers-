"""The acceptance tests from the specification, run against the installed release build.

    python3 scenarios.py create_phone      one step, or
    python3 scenarios.py all               the whole list in order (about 15 minutes on an emulator without KVM)

Needs server.mjs running and `adb reverse tcp:8099 tcp:8099`.
"""
import sys, time
from device import *

ok = True
SITE_KEYS = ["cookie", "httpCookie", "localStorage", "indexedDB", "cacheStorage"]
PHONE, WINDOWS = "Android phone", "Windows desktop"
UA_PHONE = "Mozilla/5.0 (Android 15; Mobile; rv:162.0) Gecko/162.0 Firefox/162.0"
UA_WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:162.0) Gecko/20100101 Firefox/162.0"


def check(what, got, want):
    global ok
    good = want(got) if callable(want) else got == want
    ok &= good
    print(("PASS " if good else "FAIL ") + what + ("" if good else f"\n     got  {got!r}" + ("" if callable(want) else f"\n     want {want!r}")), flush=True)


def open_profiles():
    tap("Menu")
    tap("Manage profiles")
    wait("New profile")


def create(template, language, zone):
    fresh()
    open_profiles()
    tap("New profile")
    tap("Template")
    tap(template)
    tap("Languages")
    type_into("Search", language[0])
    tap(language[1])
    scroll_to("Time zone", 3)
    tap("Time zone")
    type_into("Search", zone.split("/")[-1].replace("_", " "))
    tap(zone)
    wait(zone)
    tap("Create")
    wait(f"More actions for {template}")
    print("PASS profile created:", template)


def site_user(user):
    """What /state reports when this profile is signed in as [user], or signed out when empty."""
    cookie = f"user={user}" if user else ""
    return dict(cookie=cookie, httpCookie=cookie, localStorage=user, indexedDB=user, cacheStorage=user, serviceWorkers=1 if user else 0)


def state(what, user):
    got = visit("/state", "state")
    check(what, {k: got[k] for k in site_user(user)}, site_user(user))
    return got


def fingerprint(name, want):
    got = visit("/fp", "fp", 90)
    for key, value in want.items():
        check(f"{name}: {key}", got[key], value)
    for key in ("userAgent", "platform", "appVersion", "hardwareConcurrency", "languages", "timezone", "offset"):
        check(f"{name}: worker agrees on {key}", got["worker"][key], got[key])
    check(f"{name}: request header has the same user agent", got["headers"]["userAgent"], got["userAgent"])
    check(f"{name}: Accept-Language starts with the page language", got["headers"]["acceptLanguage"].split(",")[0], got["languages"].split(",")[0])
    return got


WANT_PHONE = dict(userAgent=UA_PHONE, platform="Linux armv81", timezone="Asia/Tokyo", offset=-540, hardwareConcurrency=lambda n: 1 <= n <= 8,
                  languages=lambda s: s.startswith("de"), screen=lambda s: s.startswith("414x920x2.608"), touch=5, webgl=["Qualcomm"] + ["Adreno (TM) 650, or similar"] * 2, deviceMemory="undefined", iceLocal=[])
WANT_WINDOWS = dict(userAgent=UA_WINDOWS, platform="Win32", oscpu="Windows NT 10.0; Win64; x64", timezone="America/New_York", offset=300,
                    languages=lambda s: s.startswith("fr"), screen="1920x1080x1", touch=0, touchEvents=False, fine=True, hover=True,
                    webgl=["Google Inc. (Intel)"] + ["ANGLE (Intel, Intel(R) HD Graphics Direct3D11 vs_5_0 ps_5_0), or similar"] * 2,
                    deviceMemory="undefined", iceLocal=[])


# Test 1. Fresh install: the default profile is usable at once
def install():
    sh(f"pm clear {PKG}")
    launch()
    wait("Current profile: Default", 60)
    got = visit("/login?user=dora", "login")
    check("default profile opens pages", got["user"], "dora")
    state("default profile keeps website data", "dora")


def create_phone(): create(PHONE, ("German", "German (Germany)"), "Asia/Tokyo")
def create_windows(): create(WINDOWS, ("French", "French (France)"), "America/New_York")


# Test 3. The dialog has the exact wording, Cancel changes nothing, Continue applies
def switch_cancel():
    fresh()
    before = pid()
    tap("Switch profile")
    tap(PHONE)
    wait("Switching your browser profile will change your browser privacy configuration. Some websites may recognize this as "
         "a different browser environment. Do you want to continue?")
    tap("Cancel")
    wait("Current profile: Default")
    check("Cancel leaves the browser running as it was", pid(), before)


def switch_phone():
    fresh()
    switch_to(PHONE)
    state("the new profile sees nothing from Default", "")
    fingerprint(PHONE, WANT_PHONE)


def login_phone():
    visit("/login?user=paul", "login")
    got = state("Android phone is signed in", "paul")
    check("HTTP cache entry is reused", visit("/state", "state")["httpCache"], got["httpCache"])


# Test 2 and 6. Force-stop, reopen: same profile, same values, same website data
def restart():
    first = visit("/fp", "fp", 90)
    stop()
    launch()
    wait(f"Current profile: {PHONE}", 60)
    print("PASS active profile survived a force stop")
    again = fingerprint(PHONE, WANT_PHONE)
    skip = ("canvas", "canvasAgain", "canvasLength", "iceStun")
    check("every reported value is the same after a restart", {k: v for k, v in again.items() if k not in skip}, {k: v for k, v in first.items() if k not in skip})
    state("website data survived", "paul")


# Test 4. Website data stays apart
def switch_windows():
    fresh()
    switch_to(WINDOWS)
    state("Windows desktop sees nothing from the others", "")
    fingerprint(WINDOWS, WANT_WINDOWS)


def keep():
    fresh()
    switch_to("Default")
    state("Default still has its own data after switching with Keep", "dora")


def clear():
    fresh()
    switch_to(PHONE, clear=True)
    state("Clear removed the data of the profile being opened", "")
    switch_to("Default")
    state("and left the data of Default alone", "dora")


# Test 7, by the app itself
def self_check():
    fresh()
    tap("Menu")
    tap("Start page")
    tap("Check profile")
    time.sleep(8)
    print(labels())


STEPS = [install, create_phone, create_windows, switch_cancel, switch_phone, login_phone, restart, switch_windows, keep, clear]

if __name__ == "__main__":
    names = [f.__name__ for f in STEPS] if sys.argv[1:] == ["all"] else sys.argv[1:]
    for name in names:
        start = time.time()
        print(f"-- {name}", flush=True)
        globals()[name]()
        print(f"   {time.time() - start:.0f} s", flush=True)
    sys.exit(0 if ok else 1)
