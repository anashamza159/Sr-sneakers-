"""Create, launch and select isolated Chrome profiles for automated checks.

    python browser_manager.py create desktop-fr --lang fr-FR --timezone Europe/Paris
    python browser_manager.py use desktop-fr
    python browser_manager.py launch
    python browser_manager.py list
    python browser_manager.py stop

Another script connects to the running browser with attach(); see attach_example.py.
State is kept in %LOCALAPPDATA%\\browser-checks (override: BROWSER_CHECKS_HOME).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

HOME = Path(
    os.environ.get("BROWSER_CHECKS_HOME")
    or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "browser-checks"
)
STATE_FILE = HOME / "profiles.json"
PROFILES_DIR = HOME / "profiles"
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


class BrowserError(RuntimeError):
    """An expected failure with a message meant for the user."""


# ---------------------------------------------------------------- JSON state

def load_state() -> dict[str, Any]:
    if not STATE_FILE.exists():
        return {"active": None, "profiles": {}}
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> None:
    """Write to a temp file, then swap, so a crash never leaves half a file."""
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(tmp, STATE_FILE)


def resolve(name: str | None = None) -> tuple[str, dict[str, Any]]:
    """Return (name, settings) for the given profile, or for the active one."""
    state = load_state()
    name = name or state["active"]
    if not name:
        raise BrowserError("No active profile. Run 'create' first.")
    if name not in state["profiles"]:
        raise BrowserError(f"Unknown profile: {name}")
    return name, state["profiles"][name]


def create_profile(name: str, *, lang: str = "en-US", timezone: str = "UTC",
                   width: int = 1366, height: int = 768,
                   ua_suffix: str = "") -> None:
    if not NAME_RE.fullmatch(name):
        raise BrowserError("Use only letters, digits, '-' and '_' in a profile name.")
    state = load_state()
    if name in state["profiles"]:
        raise BrowserError(f"Profile already exists: {name}")
    (PROFILES_DIR / name).mkdir(parents=True, exist_ok=True)
    state["profiles"][name] = {
        "lang": lang,
        "timezone": timezone,
        "viewport": {"width": width, "height": height},
        "ua_suffix": ua_suffix,
    }
    state["active"] = state["active"] or name
    save_state(state)


def use_profile(name: str) -> None:
    resolve(name)
    state = load_state()
    state["active"] = name
    save_state(state)


# ------------------------------------------------------------------- launch

def find_chrome() -> str:
    override = os.environ.get("CHROME_PATH")
    if override:
        if not Path(override).is_file():
            raise BrowserError(f"CHROME_PATH does not exist: {override}")
        return override
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if base := os.environ.get(var):
            exe = Path(base) / "Google/Chrome/Application/chrome.exe"
            if exe.is_file():
                return str(exe)
    if found := shutil.which("google-chrome") or shutil.which("chrome"):
        return found
    raise BrowserError("Chrome not found. Set CHROME_PATH to chrome.exe.")


def debugger_address(name: str) -> str | None:
    """Return host:port if this profile's Chrome is running, else None.

    Chrome writes the port it chose, then its browser id, to DevToolsActivePort.
    Comparing the id avoids attaching to another program on a reused port.
    """
    try:
        port, ws_path = (
            (PROFILES_DIR / name / "DevToolsActivePort").read_text().split()[:2]
        )
        address = f"127.0.0.1:{int(port)}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://{address}/json/version", timeout=2) as response:
            info = json.load(response)
        return address if info["webSocketDebuggerUrl"].endswith(ws_path) else None
    except (OSError, ValueError, KeyError):
        return None


def launch(name: str | None = None, *, url: str = "about:blank",
           extra: list[str] | None = None, timeout: float = 20) -> str:
    """Start Chrome for a profile (or reuse it) and return host:port."""
    name, cfg = resolve(name)
    if address := debugger_address(name):
        return address

    data_dir = (PROFILES_DIR / name).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "DevToolsActivePort").unlink(missing_ok=True)
    view = cfg["viewport"]
    args = [
        find_chrome(),
        f"--user-data-dir={data_dir}",
        "--remote-debugging-port=0",
        f"--lang={cfg['lang']}",
        f"--window-size={view['width']},{view['height']}",
        "--no-first-run",
        "--no-default-browser-check",
        *(extra or []),
        url,
    ]
    options: dict[str, Any] = {}
    if sys.platform == "win32":  # keep Chrome alive after this script or terminal ends
        options["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        options["start_new_session"] = True
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, **options)

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if address := debugger_address(name):
            return address
        time.sleep(0.2)
    raise BrowserError(
        f"No debugging port after {timeout:.0f}s. Close any Chrome window already "
        f"using {data_dir}, then retry."
    )


# ------------------------------------------------------------------- attach

def _connect(address: str):
    from selenium import webdriver  # only attach/stop need Selenium

    options = webdriver.ChromeOptions()
    options.debugger_address = address
    return webdriver.Chrome(options=options)


def apply_settings(driver, cfg: dict[str, Any]) -> None:
    """Apply a profile's settings to the current tab.

    CDP overrides belong to one tab and one connection, so call this again
    after opening a new tab. attach() calls it for the first one.
    """
    cdp = driver.execute_cdp_cmd
    cdp("Emulation.setDeviceMetricsOverride",
        {**cfg["viewport"], "deviceScaleFactor": 0, "mobile": False})
    cdp("Emulation.setTimezoneOverride", {"timezoneId": cfg["timezone"]})
    cdp("Emulation.setLocaleOverride", {"locale": cfg["lang"]})
    # Keep Chrome's real User-Agent; the suffix only adds a label to it.
    agent = cdp("Browser.getVersion", {})["userAgent"]
    cdp("Emulation.setUserAgentOverride", {
        "userAgent": f"{agent} {cfg['ua_suffix']}".strip(),
        "acceptLanguage": cfg["lang"],
    })


def attach(name: str | None = None):
    """Connect Selenium to a running profile and apply its settings."""
    name, cfg = resolve(name)
    address = debugger_address(name)
    if not address:
        raise BrowserError(f"Profile '{name}' is not running. Launch it first.")
    driver = _connect(address)
    try:
        apply_settings(driver, cfg)
    except Exception:
        driver.quit()
        raise
    return driver


def stop(name: str | None = None) -> None:
    """Close Chrome cleanly so cookies and storage are flushed to disk."""
    name, _ = resolve(name)
    address = debugger_address(name)
    if not address:
        return
    from selenium.common.exceptions import WebDriverException

    driver = _connect(address)
    try:
        driver.execute_cdp_cmd("Browser.close", {})
    except WebDriverException:
        pass  # the connection can drop before Chrome replies
    finally:
        driver.quit()
    deadline = time.monotonic() + 10
    while debugger_address(name):
        if time.monotonic() > deadline:
            raise BrowserError(f"Profile '{name}' did not close.")
        time.sleep(0.2)


# ---------------------------------------------------------------------- CLI

def main() -> int:
    parser = argparse.ArgumentParser(description="Manage Chrome profiles for checks.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create", help="create a profile")
    p.add_argument("name")
    p.add_argument("--lang", default="en-US")
    p.add_argument("--timezone", default="UTC", help="IANA name, e.g. Europe/Paris")
    p.add_argument("--width", type=int, default=1366)
    p.add_argument("--height", type=int, default=768)
    p.add_argument("--ua-suffix", default="", help="label added to the User-Agent")

    sub.add_parser("use", help="set the active profile").add_argument("name")
    sub.add_parser("list", help="show all profiles")

    p = sub.add_parser("launch", help="start Chrome")
    p.add_argument("name", nargs="?")
    p.add_argument("--url", default="about:blank")
    p.add_argument("--extra", action="append", metavar="FLAG",
                   help="extra Chrome flag, e.g. --extra=--headless=new")

    sub.add_parser("stop", help="close Chrome").add_argument("name", nargs="?")

    a = parser.parse_args()
    try:
        if a.command == "create":
            create_profile(a.name, lang=a.lang, timezone=a.timezone, width=a.width,
                           height=a.height, ua_suffix=a.ua_suffix)
        elif a.command == "use":
            use_profile(a.name)
        elif a.command == "launch":
            print(launch(a.name, url=a.url, extra=a.extra))
        elif a.command == "stop":
            stop(a.name)
        else:
            state = load_state()
            for name in state["profiles"]:
                mark = "*" if name == state["active"] else " "
                print(f"{mark} {name}  {debugger_address(name) or 'stopped'}")
    except BrowserError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
