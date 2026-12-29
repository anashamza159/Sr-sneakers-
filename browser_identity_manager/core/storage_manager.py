"""Clearing browsing data on disk, and remembering open tabs.

These functions edit files directly, so the profile's browser must be closed and
the caller must hold the profile lock.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from .errors import IdentityManagerError
from .files import read_json, write_json
from .logs import log_event

# Folder names differ between Chrome versions ("Local Storage" / "LocalStorage"),
# so they are compared without case, spaces and underscores.
_SITE_STORAGE = {
    "localstorage", "sessionstorage", "indexeddb", "serviceworker", "filesystem", "databases",
    "webstorage", "sharedstorage", "blobstorage",
}
_COOKIES = {"cookies", "cookies-journal", "cookies-wal", "cookies-shm"}
MAX_TABS = 30
MAX_STORAGE_CHARS = 1_000_000


def _normal(name: str) -> str:
    return name.casefold().replace(" ", "").replace("_", "")


def _remove(path: Path) -> None:
    for attempt in range(10):
        try:
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            return
        except FileNotFoundError:
            return
        except OSError as exc:
            if attempt == 9:
                raise IdentityManagerError(f"Could not remove '{path.name}': {exc}") from exc
            time.sleep(0.2)  # Windows releases handles slightly after the process exits


def _clear(folders: list[Path], names: set[str]) -> int:
    count = 0
    for folder in folders:
        if folder.is_dir():
            for entry in list(folder.iterdir()):
                if _normal(entry.name) in names:
                    _remove(entry)
                    count += 1
    return count


def clear_cookies(browser_data: Path) -> None:
    """Delete the cookie database only (it is in Default/Network on Windows)."""
    default = browser_data / "Default"
    _clear([default, default / "Network"], _COOKIES)
    log_event("cookies_cleared", profile=browser_data.parent.name, mode="offline")


def clear_site_storage(browser_data: Path) -> None:
    """Delete localStorage, sessionStorage, IndexedDB, caches and service workers.

    Cookies, history, bookmarks and the profile's identity.json are untouched.
    """
    _clear([browser_data / "Default"], _SITE_STORAGE)
    state = browser_data.parent / "session_state.json"
    tabs = load_tabs(state)
    if tabs:
        save_tabs(state, [{"url": t["url"], "storage": []} for t in tabs])
    log_event("site_storage_cleared", profile=browser_data.parent.name)


def save_tabs(path: Path, tabs: list[dict]) -> None:
    write_json(path, {"tabs": tabs[:MAX_TABS]})


def load_tabs(path: Path) -> list[dict]:
    """Saved tabs; damaged data only costs the tab list, so it is ignored."""
    try:
        raw = read_json(path)
        tabs = []
        for tab in raw["tabs"][:MAX_TABS]:
            url, storage = tab["url"], tab.get("storage", [])
            if isinstance(url, str) and url.startswith(("http://", "https://")):
                tabs.append({"url": url, "storage": [
                    [str(k), str(v)] for k, v in storage]})
        return tabs
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
