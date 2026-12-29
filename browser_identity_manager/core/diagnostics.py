"""Self-test of the whole chain, run against throw-away profiles.

The selected profile's *configuration* is copied into a temporary folder, so the
user's cookies, storage and running browser are never involved.
"""

from __future__ import annotations

import copy
import platform
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import psutil
import selenium

from .browser_manager import browser_processes
from .errors import IdentityManagerError
from .files import write_json
from .identity_config import describe_host, validate_profile
from .local_pages import LocalPages
from .logs import log_event
from .network_privacy import RED, YELLOW, describe_policy
from .profile_manager import now
from .service import IdentityService
from .settings import Paths

PASS, WARN, FAIL, SKIP = "PASS", "WARN", "FAIL", "SKIP"

NAMES = {
    "startup": "Browser startup",
    "selenium": "Selenium connection",
    "loading": "Profile loading",
    "profile_persistence": "Profile persistence",
    "consistency": "Browser configuration consistency",
    "timezone": "Timezone",
    "language": "Language",
    "screen": "Screen resolution",
    "webrtc": "WebRTC configuration",
    "cookies": "Cookie persistence",
    "storage": "LocalStorage persistence",
    "isolation": "Profile isolation",
    "restart": "Browser restart behavior",
}

_WRITE = """document.cookie = 'diagnostic=A; max-age=3600; path=/';
localStorage.setItem('diagnostic', 'A');"""
_READ = "return [document.cookie.includes('diagnostic=A'), localStorage.getItem('diagnostic')];"


@dataclass
class Result:
    id: str
    name: str
    status: str
    detail: str


@dataclass
class DiagnosticsReport:
    created_at: str
    profile: str
    system: dict
    results: list[Result]
    privacy: dict | None
    duration_seconds: float

    @property
    def overall(self) -> str:
        found = {r.status for r in self.results}
        return FAIL if found & {FAIL, SKIP} else WARN if WARN in found else PASS

    def to_dict(self) -> dict:
        return {"overall": self.overall, **asdict(self)}

    def to_text(self) -> str:
        lines = ["BROWSER IDENTITY MANAGER - DIAGNOSTICS REPORT", "=" * 45, "",
                 f"Created:  {self.created_at}", f"Profile:  {self.profile}",
                 *(f"{k + ':':<9} {v}" for k, v in self.system.items()),
                 f"Overall:  {self.overall}  ({self.duration_seconds:.1f} s)", "", "CHECKS", "-" * 6]
        for number, r in enumerate(self.results, 1):
            lines.append(f"{number:>2}. [{r.status}] {r.name}")
            lines += [f"           {part}" for part in r.detail.splitlines()]
        if self.privacy:
            lines += ["", "NETWORK PRIVACY", "-" * 15,
                      f"{self.privacy['status']}: {self.privacy['summary']}"]
            lines += [f"- {m}" for m in self.privacy["messages"]]
            lines += ["", "Network interfaces:"]
            lines += [f"- {i['name']} ({'up' if i['up'] else 'down'}): {', '.join(i['addresses'])}"
                      + ("  [possibly VPN]" if i["looks_like_vpn"] else "")
                      for i in self.privacy["interfaces"]]
        lines += ["", "Note: these checks cover JavaScript-visible settings, storage and WebRTC. TLS, TCP/IP,",
                  "HTTP/2 and GPU characteristics cannot be changed or verified by this application."]
        return "\n".join(lines) + "\n"


def run_diagnostics(service: IdentityService, profile_id: str | None = None, headless: bool = True,
                    progress: Callable[[str], None] = lambda text: None) -> DiagnosticsReport:
    began, results, privacy = time.monotonic(), {}, None
    source = service.profiles.get(profile_id or service.active_id)
    system = {"System": describe_host(), "Python": platform.python_version(),
              "Selenium": selenium.__version__, "Browser": "not started"}

    def record(key: str, status: str, detail: str) -> None:
        results[key] = Result(key, NAMES[key], status, detail)
        progress(f"{NAMES[key]}: {status}")

    def verdict(key: str, good: bool, detail: str) -> None:
        record(key, PASS if good else FAIL, detail)

    with tempfile.TemporaryDirectory(prefix="bim-diagnostics-", ignore_cleanup_errors=True) as temp:
        # One origin for all launches: localStorage is separate for every port.
        site = LocalPages(lambda: {}, lambda result: {})
        lab = IdentityService(Paths(Path(temp).resolve()), configure_logging=False)
        try:
            wanted = service.settings.data
            lab.settings.update(browser_path=wanted.browser_path, driver_path=wanted.driver_path,
                                stun_server=wanted.stun_server, public_ip_url=wanted.public_ip_url)
            a = lab.active_id
            b = lab.create_profile("Diagnostic B").id
            working = lab.load_profile(a)
            working.identity = copy.deepcopy(source.identity)
            working.webrtc_policy = source.webrtc_policy
            issues = validate_profile(source)
            lab.save_profile(a)
            before = lab.profiles.get(a)
            verdict("loading", before.identity == source.identity,
                    f"Configuration of '{source.name}' loaded and validated"
                    + "".join(f"\nNote - {i}" for i in issues))

            progress("Starting the browser...")
            status = lab.launch(a, headless)
            system["Browser"] = f"Chrome/Chromium {status.browser_version}"
            verdict("startup", bool(browser_processes(lab.profiles.browser_data(a))),
                    f"Version {status.browser_version} started")
            driver = lab.browser.driver
            driver.get(site.blank_url)
            verdict("selenium", driver.execute_script("return 6 * 7") == 42, "Commands are answered")

            bad = [c for c in status.checks if c.status != "ok"]
            record("consistency", PASS if not bad else
                   FAIL if any(c.status == "mismatch" for c in bad) else WARN,
                   "\n".join(f"{c.name}: expected {c.expected}, got {c.actual} ({c.status})" for c in bad)
                   or f"All {len(status.checks)} configured values are in effect")
            by_name = {c.name: c for c in status.checks}
            seen = driver.execute_script(
                "return [Intl.DateTimeFormat().resolvedOptions().timeZone, navigator.languages.join(', '),"
                " screen.width + 'x' + screen.height]")
            for key, names, actual in (("timezone", ("Timezone",), seen[0]),
                                       ("language", ("Languages", "Locale"), seen[1]),
                                       ("screen", ("Screen", "Device scale factor"), seen[2])):
                configured = [by_name[n] for n in names if n in by_name]
                record(key, FAIL if any(c.status != "ok" for c in configured) else PASS,
                       f"{actual} ({'as configured' if configured else 'real system value, not overridden'})")

            progress("Testing WebRTC...")
            report = lab.browser.open_diagnostics(wait=20)
            if report is None:
                record("webrtc", FAIL, "The WebRTC test page did not answer")
            else:
                privacy = report.to_dict()
                record("webrtc", {RED: FAIL, YELLOW: WARN}.get(report.status, PASS),
                       f"Policy: {describe_policy(report.policy)}\n{report.status}: {report.summary}")

            driver.execute_script(_WRITE)
            written = driver.execute_script(_READ) == [True, "A"]
            lab.close()
            verdict("profile_persistence", _settings(lab, a) == _settings_of(before),
                    "Settings on disk are unchanged after a browser session")

            progress("Checking isolation with a second profile...")
            lab.switch_profile(b, headless=headless)
            lab.browser.driver.get(site.blank_url)
            other = lab.browser.driver.execute_script(_READ)
            verdict("isolation", written and other == [False, None],
                    "A second profile cannot see the first profile's cookie or localStorage"
                    if other == [False, None] else f"Data leaked between profiles: {other}")

            progress("Restarting the first profile...")
            again = lab.switch_profile(a, headless=headless)
            lab.browser.driver.get(site.blank_url)
            cookie, storage = lab.browser.driver.execute_script(_READ)
            verdict("cookies", written and cookie, "Cookie survived closing the browser" if cookie
                    else "The cookie was lost")
            verdict("storage", written and storage == "A", "localStorage survived closing the browser"
                    if storage == "A" else "localStorage was lost")
            same = [(c.name, c.actual) for c in again.checks] == [(c.name, c.actual) for c in status.checks]
            lab.close()
            left = browser_processes(lab.profiles.browser_data(a)) + \
                browser_processes(lab.profiles.browser_data(b))
            left = [p for p in left if p.is_running() and p.status() != psutil.STATUS_ZOMBIE]
            verdict("restart", same and not left and _settings(lab, a) == _settings_of(before),
                    "Same configuration after restart; no processes left behind" if same and not left
                    else f"Same configuration: {same}; processes left behind: {len(left)}")
        except Exception as exc:
            if not isinstance(exc, IdentityManagerError):
                log_event("diagnostics_error", 40, exc_info=True)
            missing = [k for k in NAMES if k not in results]
            record(missing[0] if missing else "restart", FAIL, str(exc) or type(exc).__name__)
        finally:
            lab.close()
            site.close()

    ordered = [results.get(k) or Result(k, NAMES[k], SKIP, "Not reached because an earlier check failed")
               for k in NAMES]
    report = DiagnosticsReport(now(), source.name, system, ordered, privacy, time.monotonic() - began)
    log_event("diagnostics_finished", overall=report.overall,
              failed=[r.id for r in ordered if r.status == FAIL])
    return report


def _settings_of(profile) -> tuple:
    return profile.name, profile.webrtc_policy, profile.identity


def _settings(lab: IdentityService, profile_id: str) -> tuple:
    return _settings_of(lab.profiles.get(profile_id))


def save_report(report: DiagnosticsReport, folder: Path) -> tuple[Path, Path]:
    """Write the JSON and TXT versions and return their paths."""
    stem = "diagnostics-" + report.created_at[:19].replace(":", "").replace("T", "-")
    json_path, text_path = folder / f"{stem}.json", folder / f"{stem}.txt"
    write_json(json_path, report.to_dict())
    text_path.write_text(report.to_text(), encoding="utf-8")
    return json_path, text_path
