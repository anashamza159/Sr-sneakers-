"""Browser lifecycle: launch, verify, watch, close, recover."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from shutil import which
from typing import Callable

import psutil
from selenium import webdriver
from selenium.common.exceptions import WebDriverException

from . import network_privacy, storage_manager
from .errors import BrowserError, CdpError, IdentityManagerError, ProfileValidationError
from .files import FileLock, read_json, write_json
from .identity_config import (Profile, build_user_agent, effective_os, errors_only, overrides_os,
                              validate_profile)
from .injection import IdentityInjector, origin_of, user_agent_override
from .local_pages import LocalPages
from .logs import log_event
from .network_privacy import PROBE_JS, PrivacyReport
from .profile_manager import ProfileManager, now
from .settings import Settings

SNAPSHOT_SECONDS = 5

# ------------------------------------------------------------- finding the browser


def find_browser(configured: str = "") -> str | None:
    """Path of Chrome/Chromium, or None to let Selenium Manager provide one."""
    if configured:
        if not Path(configured).is_file():
            raise BrowserError(f"The configured browser does not exist: {configured}")
        return configured
    if sys.platform == "win32":
        bases = [os.environ.get(v) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        candidates = [Path(b) / vendor / "Application" / "chrome.exe"
                      for vendor in ("Google/Chrome", "Chromium") for b in bases if b]
    elif sys.platform == "darwin":
        candidates = [Path(root) / f"{app}.app/Contents/MacOS/{app}"
                      for app in ("Google Chrome", "Chromium")
                      for root in ("/Applications", Path.home() / "Applications")]
    else:
        names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
        candidates = [Path(p) for n in names if (p := which(n))]
    return next((str(c) for c in candidates if c.is_file()), None)


def installed_version(browser: str | None) -> str | None:
    """Version without opening a window; None when it cannot be determined."""
    if not browser:
        return None
    pattern = re.compile(r"\d+\.\d+\.\d+\.\d+")
    if sys.platform == "win32":
        # chrome.exe --version opens a window; the version is a folder name instead.
        found = [p.name for p in Path(browser).parent.iterdir() if pattern.fullmatch(p.name)]
        return max(found, key=lambda v: tuple(map(int, v.split("."))), default=None)
    try:
        output = subprocess.run([browser, "--version"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = pattern.search(output)
    return match.group(0) if match else None


# ------------------------------------------------------------------------ results


@dataclass
class Check:
    name: str
    expected: str
    actual: str
    status: str          # ok | mismatch | unsupported


@dataclass
class BrowserStatus:
    running: bool = False
    busy: bool = False
    profile_id: str | None = None
    browser_version: str | None = None
    checks: list[Check] = field(default_factory=list)
    privacy: PrivacyReport = field(default_factory=network_privacy.not_tested)
    last_exit: str | None = None      # closed | closed_by_user | crashed


_READ_IDENTITY_JS = """const done = arguments[arguments.length - 1], zone = arguments[0];
const intl = Intl.DateTimeFormat().resolvedOptions();
let sameZone = null, gl = null, renderer = null;
try { sameZone = zone && new Intl.DateTimeFormat('en', {timeZone: zone}).resolvedOptions().timeZone; } catch (e) {}
try { gl = document.createElement('canvas').getContext('webgl');
  const ext = gl && gl.getExtension('WEBGL_debug_renderer_info');
  renderer = gl && gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER); } catch (e) {}
done({userAgent: navigator.userAgent, platform: navigator.platform, languages: [...navigator.languages],
  locale: intl.locale, timezone: intl.timeZone, canonicalZone: sameZone,
  screen: screen.width + 'x' + screen.height, scale: devicePixelRatio,
  cores: navigator.hardwareConcurrency, memory: navigator.deviceMemory ?? null,
  webgl: renderer, brands: navigator.userAgentData ? navigator.userAgentData.platform : null});"""

_BRANDS_JS = """const done = arguments[arguments.length - 1];
if (!navigator.userAgentData) done(null); else
navigator.userAgentData.getHighEntropyValues(['fullVersionList'])
  .then(v => done({brands: v.brands, fullVersionList: v.fullVersionList}), () => done(null));"""


def compare_identity(profile: Profile, version: str, seen: dict, rejected: dict[str, str]) -> list[Check]:
    """Check every *configured* value against what a page really sees."""
    ident, checks = profile.identity, []

    def check(name, expected, actual, method=None, equal=None):
        good = expected == actual if equal is None else equal
        status = "ok" if good else "unsupported" if method in rejected else "mismatch"
        checks.append(Check(name, str(expected), str(actual), status))

    ua_method = "Emulation.setUserAgentOverride"
    if ident.user_agent or overrides_os(ident):
        check("User-Agent", ident.user_agent or build_user_agent(effective_os(ident),
              int(version.split(".")[0])), seen["userAgent"], ua_method)
    else:
        major = version.split(".")[0]
        check("User-Agent", f"Chrome {major} (real browser)", seen["userAgent"],
              equal=f"Chrome/{major}." in seen["userAgent"])
    override = user_agent_override(ident, version, None)
    if override:
        check("Platform", override["platform"], seen["platform"], ua_method)
        check("Client hint platform", override["userAgentMetadata"]["platform"], seen["brands"], ua_method)
    if ident.languages:
        check("Languages", ", ".join(ident.languages), ", ".join(seen["languages"]))
    if ident.locale:
        check("Locale", ident.locale, seen["locale"], "Emulation.setLocaleOverride")
    if ident.timezone:
        check("Timezone", ident.timezone, seen["timezone"], "Emulation.setTimezoneOverride",
              equal=seen["timezone"] in (ident.timezone, seen["canonicalZone"]))
    if ident.screen_width:
        metrics = "Emulation.setDeviceMetricsOverride"
        check("Screen", f"{ident.screen_width}x{ident.screen_height}", seen["screen"], metrics)
        if ident.device_scale_factor:
            check("Device scale factor", f"{ident.device_scale_factor:g}", f"{seen['scale']:g}", metrics)
    if ident.hardware_concurrency:
        check("CPU threads", ident.hardware_concurrency, seen["cores"],
              "Emulation.setHardwareConcurrencyOverride")
    if ident.device_memory:
        check("Device memory (GB)", ident.device_memory, seen["memory"],
              "Page.addScriptToEvaluateOnNewDocument")
    if ident.webgl == "disabled":
        check("WebGL", "disabled", seen["webgl"] or "disabled")
    elif ident.webgl == "software":
        check("WebGL", "software (SwiftShader)", seen["webgl"] or "unavailable",
              equal="swiftshader" in (seen["webgl"] or "").lower())
    return checks


# ------------------------------------------------------------------ process helpers


def browser_processes(user_data_dir: Path) -> list[psutil.Process]:
    """Processes started with exactly this profile folder, and no others."""
    wanted = os.path.normcase(f"--user-data-dir={user_data_dir}")
    found = []
    for process in psutil.process_iter():
        try:
            if any(os.path.normcase(arg) == wanted for arg in process.cmdline()):
                found.append(process)
        except psutil.Error:
            continue
    return found


def wait_gone(processes: list[psutil.Process], timeout: float) -> list[psutil.Process]:
    """Wait for exit and return the survivors. A zombie has exited already."""
    def alive(process: psutil.Process) -> bool:
        try:
            return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
        except psutil.Error:
            return False

    deadline = time.monotonic() + timeout
    while (processes := [p for p in processes if alive(p)]) and time.monotonic() < deadline:
        time.sleep(0.05)
    return processes


def stop_processes(processes: list[psutil.Process], grace: float = 3) -> None:
    for action in ("terminate", "kill"):
        for process in processes:
            try:
                getattr(process, action)()
            except psutil.Error:
                pass
        processes = wait_gone(processes, grace)
        if not processes:
            return


# -------------------------------------------------------------------------- manager


class BrowserManager:
    """Owns at most one running browser."""

    def __init__(self, profiles: ProfileManager, settings: Settings,
                 on_change: Callable[[], None] = lambda: None):
        self.profiles = profiles
        self.settings = settings
        self.on_change = on_change
        self.driver: webdriver.Chrome | None = None
        self.status = BrowserStatus()
        self._op = threading.RLock()
        self._injector: IdentityInjector | None = None
        self._pages: LocalPages | None = None
        self._lock: FileLock | None = None
        self._profile: Profile | None = None
        self._stop_watch = threading.Event()
        self._probe_done = threading.Event()

    # ----------------------------------------------------------------- launch

    def _options(self, profile: Profile, browser: str | None, headless: bool) -> webdriver.ChromeOptions:
        ident, data = profile.identity, self.profiles.browser_data(profile.id)
        options = webdriver.ChromeOptions()
        if browser:
            options.binary_location = browser
        flags = [
            f"--user-data-dir={data}", "--no-first-run", "--no-default-browser-check",
            "--hide-crash-restore-bubble",   # this application restores tabs itself
            *network_privacy.launch_flags(profile.webrtc_policy),
        ]
        if ident.languages:
            flags.append(f"--accept-lang={','.join(ident.languages)}")
        if ident.locale:
            flags.append(f"--lang={ident.locale}")
        if ident.webgl == "disabled":
            flags.append("--disable-3d-apis")
        elif ident.webgl == "software":
            flags += ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        if headless:
            flags.append("--headless=new")
        if ident.screen_width and (headless or not (data / "Default" / "Preferences").exists()):
            flags.append(f"--window-size={min(ident.screen_width, 1280)},{min(ident.screen_height, 800)}")
        if sys.platform.startswith("linux") and os.geteuid() == 0:
            flags.append("--no-sandbox")     # Chrome refuses to start as root otherwise
            log_event("browser_sandbox_disabled_for_root", 30)
        for flag in flags:
            options.add_argument(flag)
        return options

    def _service(self, profile: Profile) -> webdriver.ChromeService:
        env = dict(os.environ)
        if profile.identity.timezone:
            env["TZ"] = profile.identity.timezone   # covers processes CDP cannot reach
        # Its own process group: Ctrl+C in the terminal must not kill the driver
        # before the browser has been closed properly.
        popen = {"start_new_session": True}
        if sys.platform == "win32":
            popen = {"creation_flags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
        return webdriver.ChromeService(
            executable_path=self.settings.data.driver_path or None,
            log_output=subprocess.DEVNULL, env=env, popen_kw=popen)

    def check(self, profile_id: str) -> tuple[Profile, str | None]:
        """Everything that can be refused before touching a running browser."""
        profile = self.profiles.get(profile_id)
        browser = find_browser(self.settings.data.browser_path)
        version = installed_version(browser)
        if self.settings.data.browser_path and not version and sys.platform != "win32":
            # Selenium would otherwise quietly download and use another browser.
            raise BrowserError(f"The configured browser does not work: {browser}\n"
                               "Choose another one in Settings, or leave it empty.")
        problems = errors_only(validate_profile(profile, version))
        if problems:
            raise ProfileValidationError(
                f"'{profile.name}' cannot be launched because its configuration is not consistent:\n"
                + "\n".join(f"- {p}" for p in problems), problems)
        return profile, browser

    def launch(self, profile_id: str, headless: bool = False, url: str | None = None) -> BrowserStatus:
        with self._op:
            if self.status.running:
                raise BrowserError("A browser is already running. Close it or switch profiles.")
            profile, browser = self.check(profile_id)
            lock = self.profiles.lock(profile_id).acquire()
            self._lock, self._profile = lock, profile
            self.status = BrowserStatus(busy=True, profile_id=profile_id)
            self._notify()
            log_event("browser_starting", profile=profile_id, headless=headless)
            try:
                self._recover_locked(profile_id)
                self._start(profile, browser, headless, url)
            except Exception as exc:
                log_event("browser_start_failed", 40, exc_info=True, profile=profile_id)
                self._teardown("start_failed")
                if isinstance(exc, IdentityManagerError):
                    raise
                if isinstance(exc, WebDriverException):
                    detail = (exc.msg or str(exc)).splitlines()[0]
                    raise BrowserError(
                        f"The browser could not be started: {detail}\nCheck that Chrome or Chromium is "
                        "installed, and that a matching ChromeDriver can be downloaded.") from exc
                raise
            log_event("browser_started", profile=profile_id, version=self.status.browser_version)
            self._notify()
            return self.status

    def _start(self, profile: Profile, browser: str | None, headless: bool, url: str | None) -> None:
        folder = self.profiles.directory(profile.id)
        self.driver = webdriver.Chrome(options=self._options(profile, browser, headless),
                                       service=self._service(profile))
        self.driver.set_page_load_timeout(30)
        pid = self.driver.service.process.pid
        write_json(folder / "runtime.json", {"driver_pid": pid,
                                             "driver_started": psutil.Process(pid).create_time()})
        self._injector = IdentityInjector(
            self.driver.capabilities["goog:chromeOptions"]["debuggerAddress"], profile.identity)
        version = self._injector.browser_version()
        mismatch = [i for i in errors_only(validate_profile(profile, version)) if i.field == "user_agent"]
        if mismatch:
            raise ProfileValidationError(str(mismatch[0]), mismatch)

        self._pages = LocalPages(self._page_info, self._on_probe)
        brands = None
        if user_agent_override(profile.identity, version, None):
            # Our own page, before overrides: the only place to read the genuine brands.
            self.driver.get(self._pages.blank_url)
            brands = self.driver.execute_async_script(_BRANDS_JS)
        self._injector.start(user_agent_override(profile.identity, version, brands))

        # Still only our own page: confirm the settings took effect before any website.
        self.driver.get(self._pages.blank_url)
        self.status.browser_version = version
        seen = self.driver.execute_async_script(_READ_IDENTITY_JS, profile.identity.timezone)
        self.status.checks = compare_identity(profile, version, seen, self._injector.unsupported)
        for item in self.status.checks:
            if item.status != "ok":
                log_event("identity_setting_not_effective", 30, profile=profile.id, **asdict(item))
        # Without a STUN server this contacts nobody, so it is safe at every launch.
        probe = self.driver.execute_async_script(
            PROBE_JS + "webrtcProbe(null, 3000).then(arguments[arguments.length - 1]);")
        self.status.privacy = network_privacy.analyse(probe, profile.webrtc_policy, stun_tested=False)

        def started(p: Profile) -> None:
            p.status, p.last_used_at, p.browser_version = "running", now(), version
        self.profiles.modify(profile.id, started, validate=False)
        self.status.running, self.status.busy = True, False
        self._open_first_page(folder, url)
        self._stop_watch = threading.Event()
        threading.Thread(target=self._watch, args=(self._stop_watch, self._injector, folder, self._pages.origin),
                         name="browser-watch", daemon=True).start()

    def _open_first_page(self, folder: Path, url: str | None) -> None:
        settings, first = self.settings.data, url or self.settings.data.start_url
        try:
            self.driver.get(first or self._pages.start_url)
        except WebDriverException as exc:
            log_event("start_page_failed", 30, url=first, error=(exc.msg or "").splitlines()[:1])
        if settings.restore_tabs and not url:
            for tab in storage_manager.load_tabs(folder / "session_state.json"):
                try:
                    self._injector.open_tab(tab["url"], tab["storage"])
                except CdpError as exc:
                    log_event("tab_restore_failed", 30, url=tab["url"], error=str(exc))

    # ------------------------------------------------------------ local pages

    def _page_info(self) -> dict:
        return {"name": self._profile.name, "id": self._profile.id,
                "stun": self.settings.data.stun_server,
                "checks": [asdict(c) for c in self.status.checks]}

    def _on_probe(self, probe: dict) -> dict:
        data, profile = self.settings.data, self._profile
        if profile is None:
            raise ValueError("the browser is closing")
        ip = network_privacy.lookup_public_ip(data.public_ip_url) if data.public_ip_url else None
        report = network_privacy.analyse(probe, profile.webrtc_policy, bool(data.stun_server), ip)
        self.status.privacy = report
        self._probe_done.set()
        self._notify()
        return report.to_dict()

    def open_diagnostics(self, wait: float = 0) -> PrivacyReport | None:
        """Show the diagnostics page; optionally wait for its WebRTC verdict."""
        with self._op:
            self._require_running()
            self._probe_done.clear()
            self._injector.open_tab(self._pages.diagnostics_url)
        if wait:
            return self.status.privacy if self._probe_done.wait(wait) else None
        return None

    # -------------------------------------------------------- watching and closing

    def _snapshot(self, injector: IdentityInjector, folder: Path, own_origin: str,
                  previous: list) -> list:
        """Remember open website tabs and their sessionStorage."""
        if not self.settings.data.restore_tabs:
            return previous
        tabs = []
        open_tabs = injector.tabs()
        for session, url in open_tabs[:storage_manager.MAX_TABS]:
            if not url.startswith(("http://", "https://")) or origin_of(url) == own_origin:
                continue
            try:
                storage = injector.session_storage(session, origin_of(url))
            except CdpError:
                storage = []  # e.g. an error page has no storage
            if sum(len(k) + len(v) for k, v in storage) > storage_manager.MAX_STORAGE_CHARS:
                storage = []
            tabs.append({"url": url, "storage": storage})
        # While a window closes its tabs disappear one by one: keep the last full list.
        if tabs != previous and open_tabs and not injector.client.closed.is_set():
            storage_manager.save_tabs(folder / "session_state.json", tabs)
            return tabs
        return previous

    def _watch(self, stop: threading.Event, injector: IdentityInjector, folder: Path,
               own_origin: str) -> None:
        saved: list = []
        next_snapshot, empty_since = time.monotonic() + SNAPSHOT_SECONDS, None
        while not stop.wait(0.5):
            if injector.client.closed.is_set():
                # A user closing the window detaches every tab first; a crash does not.
                self._ended(stop, "crashed" if injector.tabs() else "closed_by_user")
                return
            moment = time.monotonic()
            if not injector.tabs():
                # macOS keeps Chrome running without windows; treat that as closed.
                empty_since = empty_since or moment
                if moment - empty_since > 3:
                    self._ended(stop, "closed_by_user")
                    return
                continue
            empty_since = None
            if moment >= next_snapshot:
                try:
                    saved = self._snapshot(injector, folder, own_origin, saved)
                except (OSError, CdpError) as exc:
                    log_event("tab_snapshot_failed", 30, error=str(exc))
                next_snapshot = moment + SNAPSHOT_SECONDS

    def _ended(self, stop: threading.Event, reason: str) -> None:
        with self._op:
            if stop.is_set():
                return  # close() got there first
            log_event("browser_ended", 30 if reason == "crashed" else 20, reason=reason,
                      profile=self.status.profile_id)
            self._teardown(reason)

    def close(self) -> None:
        """Close the browser cleanly so that cookies and storage reach the disk."""
        with self._op:
            if not self.status.running:
                return
            self._stop_watch.set()
            try:
                self._snapshot(self._injector, self.profiles.directory(self.status.profile_id),
                               self._pages.origin, [])
            except (OSError, CdpError) as exc:
                log_event("tab_snapshot_failed", 30, error=str(exc))
            self._teardown("closed")

    def _teardown(self, reason: str) -> None:
        """Release everything. Every step runs even if an earlier one fails."""
        self._stop_watch.set()
        profile_id = self._profile.id
        data = self.profiles.browser_data(profile_id)
        if self._injector:
            processes = browser_processes(data)
            self._injector.client.send("Browser.close")
            if wait_gone(processes, 10):
                log_event("browser_close_forced", 30, profile=profile_id)
            self._injector.close()
        if self.driver:
            try:
                self.driver.quit()
            except Exception as exc:
                log_event("driver_quit_failed", 30, error=type(exc).__name__)
        stop_processes(browser_processes(data))
        if self._pages:
            self._pages.close()
        try:
            (self.profiles.directory(profile_id) / "runtime.json").unlink(missing_ok=True)
            self.profiles.modify(profile_id, lambda p: setattr(
                p, "status", "crashed" if reason == "crashed" else "ready"), validate=False)
        except (OSError, IdentityManagerError) as exc:
            log_event("profile_status_not_saved", 40, profile=profile_id, error=str(exc))
        if self._lock:
            self._lock.release()
        self.driver = self._injector = self._pages = self._lock = self._profile = None
        self.status = BrowserStatus(last_exit=reason)
        log_event("browser_stopped", profile=profile_id, reason=reason)
        self._notify()

    def _notify(self) -> None:
        try:
            self.on_change()
        except Exception:
            log_event("status_listener_failed", 40, exc_info=True)

    def _require_running(self) -> None:
        if not self.status.running:
            raise BrowserError("The browser is not running.")

    def clear_cookies_live(self) -> None:
        with self._op:
            self._require_running()
            self._injector.client.call("Storage.clearCookies")
            log_event("cookies_cleared", profile=self.status.profile_id, mode="live")

    # --------------------------------------------------------------- recovery

    def _recover_locked(self, profile_id: str) -> bool:
        """End processes left by a crashed run. The caller holds the profile lock."""
        folder, leftovers = self.profiles.directory(profile_id), []
        runtime = folder / "runtime.json"
        try:
            info = read_json(runtime)
            driver = psutil.Process(int(info["driver_pid"]))
            # The start time guards against a reused process ID.
            if abs(driver.create_time() - float(info["driver_started"])) < 1:
                # Children too: some installations wrap ChromeDriver in a script.
                leftovers += [driver, *driver.children(recursive=True)]
        except (OSError, ValueError, KeyError, TypeError, psutil.Error):
            pass
        data = self.profiles.browser_data(profile_id)
        leftovers += browser_processes(data)
        if leftovers:
            log_event("orphan_processes_stopped", 30, profile=profile_id, count=len(leftovers))
            stop_processes(leftovers)
        runtime.unlink(missing_ok=True)
        if sys.platform != "win32":
            for name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
                (data / name).unlink(missing_ok=True)   # stale: no process uses the folder
        return bool(leftovers)

    def recover_all(self) -> list[str]:
        """Clean up after an application crash. Returns the affected profile IDs."""
        recovered = []
        for profile in self.profiles.list_profiles():
            folder = self.profiles.directory(profile.id)
            if profile.status != "running" and not (folder / "runtime.json").exists():
                continue
            lock = self.profiles.lock(profile.id)
            try:
                lock.acquire()
            except IdentityManagerError:
                continue  # genuinely in use by another copy of the application
            try:
                self._recover_locked(profile.id)
                if profile.status == "running":
                    self.profiles.modify(profile.id, lambda p: setattr(p, "status", "crashed"),
                                         validate=False)
                    recovered.append(profile.id)
            finally:
                lock.release()
        if recovered:
            log_event("profiles_recovered", 30, profiles=recovered)
        return recovered
