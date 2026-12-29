"""Application paths and persistent settings (config/settings.json)."""

from __future__ import annotations

import os
import threading
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .files import read_json, replace_with_retry, write_json
from .logs import log_event

APP_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Paths:
    root: Path

    @classmethod
    def default(cls) -> "Paths":
        """The application folder, unless BIM_HOME points somewhere else."""
        return cls(Path(os.environ.get("BIM_HOME") or APP_DIR).expanduser().resolve())

    @property
    def settings(self) -> Path:
        return self.root / "config" / "settings.json"

    @property
    def profiles(self) -> Path:
        return self.root / "profiles"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    @property
    def reports(self) -> Path:
        return self.root / "reports"


@dataclass
class SettingsData:
    # Browser
    browser_path: str = ""           # empty = detect Chrome/Chromium automatically
    driver_path: str = ""            # empty = Selenium Manager
    # Profiles
    active_profile: str = ""         # last selected profile, restored on start
    startup_profile: str = ""        # empty = last selected profile
    # Startup behaviour
    launch_on_start: bool = False
    restore_tabs: bool = True
    start_url: str = ""              # empty = the built-in start page
    # Defaults for new profiles; empty = use the real system value
    default_language: str = ""
    default_timezone: str = ""
    default_resolution: str = ""     # "1920x1080"
    default_webrtc_policy: str = "disable_non_proxied_udp"
    # Network diagnostics
    stun_server: str = "stun:stun.l.google.com:19302"
    public_ip_url: str = ""          # optional plain-text IP echo service


class Settings:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.RLock()
        self.data = self._load()

    def _load(self) -> SettingsData:
        for candidate in (self.path, self.path.with_name(self.path.name + ".bak")):
            try:
                raw = read_json(candidate)
                if not isinstance(raw, dict):
                    raise ValueError("settings must be a JSON object")
            except FileNotFoundError:
                continue
            except ValueError as exc:
                log_event("settings_corrupted", 30, file=candidate.name, error=str(exc))
                if candidate == self.path:
                    replace_with_retry(candidate, candidate.with_name(candidate.name + ".corrupt"))
                continue
            data = SettingsData()
            for field in fields(SettingsData):
                value = raw.get(field.name)
                # Wrongly typed values fall back to the default instead of crashing later.
                if type(value) is type(getattr(data, field.name)):
                    setattr(data, field.name, value)
            return data
        return SettingsData()

    def update(self, **changes) -> None:
        with self._lock:
            before = asdict(self.data)
            for key, value in changes.items():
                if key not in before:
                    raise KeyError(key)
                setattr(self.data, key, value)
            after = asdict(self.data)
            if after != before or not self.path.exists():
                write_json(self.path, after, backup=True)
                log_event("settings_changed", keys=[k for k in after if after[k] != before[k]])
