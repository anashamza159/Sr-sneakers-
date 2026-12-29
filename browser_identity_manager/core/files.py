"""Crash-safe JSON files and cross-process locks."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .errors import ProfileLockedError

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl


def replace_with_retry(source: Path, target: Path) -> None:
    """os.replace, tolerating brief antivirus/indexer locks on Windows."""
    for attempt in range(10):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.05 * (attempt + 1))


def write_json(path: Path, data, backup: bool = False) -> None:
    """Atomically write JSON; a reader sees the old or the new file, never half.

    With ``backup`` the previous file is first copied to ``<name>.bak``, but only
    when it is itself valid JSON, so a good backup is never replaced by a bad one.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if backup and path.exists():
        try:
            read_json(path)
        except ValueError:
            pass
        else:
            staged = path.with_name(path.name + ".bak.tmp")
            shutil.copyfile(path, staged)
            replace_with_retry(staged, path.with_name(path.name + ".bak"))
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(Path(tmp), path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def read_json(path: Path):
    """Read JSON. Raises ValueError for undecodable content, OSError for I/O."""
    # utf-8-sig accepts files re-saved by Windows Notepad with a BOM.
    return json.loads(path.read_text(encoding="utf-8-sig"))


class FileLock:
    """Exclusive lock released by the OS even when the owner process is killed."""

    # On Windows a locked byte cannot be read by others, so the locked byte lies
    # beyond the text that names the owner.
    _WIN_OFFSET = 4096

    def __init__(self, path: Path, busy_message: str):
        self.path = path
        self.busy_message = busy_message
        self._handle = None

    @property
    def held(self) -> bool:
        return self._handle is not None

    def acquire(self) -> "FileLock":
        if self._handle:
            raise ProfileLockedError(self.busy_message)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, "a+", encoding="ascii")
        try:
            if sys.platform == "win32":
                handle.seek(self._WIN_OFFSET)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise ProfileLockedError(self.busy_message) from None
        handle.seek(0)
        handle.truncate()
        handle.write(str(os.getpid()))
        handle.flush()
        self._handle = handle
        return self

    def release(self) -> None:
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            if sys.platform == "win32":
                handle.seek(self._WIN_OFFSET)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)
        finally:
            handle.close()

    __enter__ = acquire

    def __exit__(self, *_exc) -> None:
        self.release()
