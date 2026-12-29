"""Application facade shared by the desktop interface, the CLI and scripts.

Scripts can use the module-level functions at the bottom:

    from core.service import create_profile, switch_profile
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from . import storage_manager
from .browser_manager import BrowserManager, BrowserStatus
from .errors import BrowserError, IdentityManagerError, ProfileNotFoundError
from .identity_config import Profile
from .logs import log_event, setup_logging
from .profile_manager import ProfileManager
from .settings import Paths, Settings

DEFAULT_PROFILE_NAME = "Default"


class IdentityService:
    def __init__(self, paths: Paths | None = None, verbose: bool = False,
                 on_change: Callable[[], None] = lambda: None, configure_logging: bool = True):
        self.paths = paths or Paths.default()
        try:
            if configure_logging:
                setup_logging(self.paths.logs, verbose)
            self.settings = Settings(self.paths.settings)
            self.profiles = ProfileManager(self.paths.profiles, self.settings)
        except OSError as exc:
            raise IdentityManagerError(
                f"The application folder is not writable ({exc}). Move it, or set BIM_HOME to a "
                "folder you can write to.") from exc
        self.browser = BrowserManager(self.profiles, self.settings, on_change)
        self._op = threading.RLock()
        self.profiles.purge_trash()
        self.recovered = self.browser.recover_all()
        self._ensure_default()

    def _ensure_default(self) -> None:
        profiles = self.profiles.list_profiles()
        if not profiles:
            profiles = [self.profiles.create_profile(DEFAULT_PROFILE_NAME)]
        if self.settings.data.active_profile not in {p.id for p in profiles}:
            self.settings.update(active_profile=next(
                (p.id for p in profiles if p.status != "corrupted"), profiles[0].id))

    @property
    def active_id(self) -> str:
        return self.settings.data.active_profile

    @property
    def status(self) -> BrowserStatus:
        return self.browser.status

    # ------------------------------------------------------- profile operations

    def create_profile(self, name: str, template: str | None = None) -> Profile:
        return self.profiles.create_profile(name, template)

    def load_profile(self, profile_id: str) -> Profile:
        return self.profiles.load_profile(profile_id)

    def save_profile(self, profile_id: str) -> Profile:
        return self.profiles.save_profile(profile_id)

    def list_profiles(self) -> list[Profile]:
        return self.profiles.list_profiles()

    def export_profile(self, profile_id: str, destination: str | Path) -> Path:
        return self.profiles.export_profile(profile_id, destination)

    def import_profile(self, source: str | Path) -> Profile:
        return self.profiles.import_profile(source)

    def delete_profile(self, profile_id: str) -> None:
        """Permanent. Interfaces must ask for confirmation before calling this."""
        with self._op:
            if self.status.profile_id == profile_id:
                raise BrowserError("Close the browser before deleting the profile it is using.")
            self.profiles.delete_profile(profile_id)
            if self.settings.data.startup_profile == profile_id:
                self.settings.update(startup_profile="")
            self._ensure_default()

    # ------------------------------------------------------- browser operations

    def launch(self, profile_id: str | None = None, headless: bool = False,
               url: str | None = None) -> BrowserStatus:
        with self._op:
            profile_id = profile_id or self.active_id
            status = self.browser.launch(profile_id, headless, url)
            self.settings.update(active_profile=profile_id)
            return status

    def close(self) -> None:
        with self._op:
            self.browser.close()

    def switch_profile(self, profile_id: str, clear_cookies: bool = False,
                       clear_storage: bool = False, headless: bool = False) -> BrowserStatus:
        """Close the current browser, then open ``profile_id``.

        The clear options apply to the profile being opened, never to the one being
        left. The target is fully checked before the current browser is closed.
        """
        with self._op:
            self.browser.check(profile_id)
            log_event("profile_switching", source=self.active_id, target=profile_id,
                      clear_cookies=clear_cookies, clear_storage=clear_storage)
            self.browser.close()
            self._clear_offline(profile_id, clear_cookies, clear_storage)
            return self.launch(profile_id, headless)

    def _clear_offline(self, profile_id: str, cookies: bool, storage: bool) -> None:
        if not cookies and not storage:
            return
        data = self.profiles.browser_data(profile_id)
        if not data.parent.is_dir():
            raise ProfileNotFoundError(f"Profile '{profile_id}' does not exist.")
        with self.profiles.lock(profile_id):
            self.browser._recover_locked(profile_id)
            if cookies:
                storage_manager.clear_cookies(data)
            if storage:
                storage_manager.clear_site_storage(data)

    def clear_cookies(self, profile_id: str) -> None:
        with self._op:
            if self.status.running and self.status.profile_id == profile_id:
                self.browser.clear_cookies_live()
            else:
                self._clear_offline(profile_id, True, False)

    def clear_storage(self, profile_id: str, headless: bool = False) -> None:
        """Clear website storage; a running browser is restarted around it."""
        with self._op:
            running = self.status.running and self.status.profile_id == profile_id
            if running:
                self.browser.close()
            self._clear_offline(profile_id, False, True)
            if running:
                self.launch(profile_id, headless)

    def shutdown(self) -> None:
        self.close()


# ----------------------------------------------------------------- functional API

_default: IdentityService | None = None
_default_guard = threading.Lock()


def service() -> IdentityService:
    """The shared service for this process, created on first use."""
    global _default
    with _default_guard:
        if _default is None:
            _default = IdentityService()
        return _default


def create_profile(name: str, template: str | None = None) -> Profile:
    return service().create_profile(name, template)


def load_profile(profile_id: str) -> Profile:
    return service().load_profile(profile_id)


def switch_profile(profile_id: str, clear_cookies: bool = False,
                   clear_storage: bool = False) -> BrowserStatus:
    return service().switch_profile(profile_id, clear_cookies, clear_storage)


def save_profile(profile_id: str) -> Profile:
    return service().save_profile(profile_id)


def delete_profile(profile_id: str) -> None:
    service().delete_profile(profile_id)


def list_profiles() -> list[Profile]:
    return service().list_profiles()


def export_profile(profile_id: str, destination: str | Path) -> Path:
    return service().export_profile(profile_id, destination)


def import_profile(source: str | Path) -> Profile:
    return service().import_profile(source)
