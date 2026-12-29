"""Profile storage: one folder per profile, nothing shared between them."""

from __future__ import annotations

import copy
import re
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .errors import (IdentityManagerError, ProfileCorruptedError, ProfileExistsError,
                     ProfileNotFoundError, ProfileValidationError)
from .files import FileLock, read_json, replace_with_retry, write_json
from .identity_config import (Profile, errors_only, identity_from_dict, identity_from_template,
                              languages_for_locale, validate_profile)
from .logs import log_event
from .settings import Settings

_ID = re.compile(r"^profile_\d{3,9}$")
EXPORT_FORMAT = "browser-identity-profile"
MAX_IMPORT_BYTES = 256 * 1024


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ProfileManager:
    def __init__(self, root: Path, settings: Settings):
        self.root = root
        self.settings = settings
        self._guard = threading.RLock()
        self._loaded: dict[str, Profile] = {}   # working copies handed out by load_profile
        root.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ paths

    def directory(self, profile_id: str) -> Path:
        # The strict pattern is also what keeps "../" out of file operations.
        if not isinstance(profile_id, str) or not _ID.match(profile_id):
            raise ProfileNotFoundError(f"Invalid profile ID: {profile_id!r}")
        return self.root / profile_id

    def identity_file(self, profile_id: str) -> Path:
        return self.directory(profile_id) / "identity.json"

    def browser_data(self, profile_id: str) -> Path:
        return self.directory(profile_id) / "browser_data"

    def lock(self, profile_id: str) -> FileLock:
        """Exclusive right to use the profile's browser data, across processes."""
        self.directory(profile_id)
        return FileLock(self.root / ".locks" / f"{profile_id}.lock",
                        f"{profile_id} is in use by a running browser or another copy of this "
                        "application. Close it first.")

    # ----------------------------------------------------------------- reading

    def _read(self, profile_id: str) -> Profile:
        path = self.identity_file(profile_id)
        if not path.parent.is_dir():
            raise ProfileNotFoundError(f"Profile '{profile_id}' does not exist.")
        try:
            return self._parse(path, profile_id)
        except (ValueError, FileNotFoundError) as problem:
            return self._recover(path, profile_id, problem)

    @staticmethod
    def _parse(path: Path, profile_id: str) -> Profile:
        profile = Profile.from_dict(read_json(path))
        if profile.id != profile_id:
            raise ValueError(f"id: file says '{profile.id}'")
        return profile

    def _recover(self, path: Path, profile_id: str, problem: Exception) -> Profile:
        """Fall back to the backup, keeping the damaged file for inspection."""
        try:
            profile = self._parse(path.with_name("identity.json.bak"), profile_id)
        except (ValueError, FileNotFoundError):
            raise ProfileCorruptedError(
                f"The configuration of {profile_id} is damaged and no valid backup exists "
                f"({problem}). Its browsing data was not touched. Fix {path} by hand, or delete "
                "the profile."
            ) from problem
        if path.exists():
            replace_with_retry(path, path.with_name("identity.json.corrupt"))
        write_json(path, profile.to_dict())
        log_event("profile_restored_from_backup", 30, profile=profile_id, error=str(problem))
        return profile

    def get(self, profile_id: str) -> Profile:
        """A fresh, independent copy of what is saved on disk."""
        with self._guard:
            return self._read(profile_id)

    def list_profiles(self) -> list[Profile]:
        """All profiles; a damaged one is listed with status 'corrupted'."""
        result = []
        with self._guard:
            for entry in sorted(self.root.iterdir(), key=lambda p: (len(p.name), p.name)):
                if not entry.is_dir() or not _ID.match(entry.name):
                    continue
                try:
                    result.append(self._read(entry.name))
                except ProfileCorruptedError:
                    result.append(Profile(entry.name, f"{entry.name} (damaged)", "", status="corrupted"))
                except ProfileNotFoundError:
                    continue  # deleted by another process meanwhile
        return result

    def resolve(self, name_or_id: str) -> str:
        wanted = name_or_id.strip().casefold()
        for profile in self.list_profiles():
            if wanted in (profile.name.casefold(), profile.id):
                return profile.id
        raise ProfileNotFoundError(f"No profile named '{name_or_id}'. Use --list-profiles to see them.")

    # ----------------------------------------------------------------- writing

    def _check_name(self, name: str, ignore: str | None = None) -> str:
        name = name.strip()
        for profile in self.list_profiles():
            if profile.id != ignore and profile.name.casefold() == name.casefold():
                raise ProfileExistsError(f"A profile named '{profile.name}' already exists.")
        return name

    def _unique_name(self, name: str) -> str:
        taken = {p.name.casefold() for p in self.list_profiles()}
        base, candidate, number = name.strip()[:50], name.strip(), 2
        while candidate.casefold() in taken:
            candidate, number = f"{base} ({number})", number + 1
        return candidate

    @staticmethod
    def _require_valid(profile: Profile) -> None:
        problems = errors_only(validate_profile(profile))
        if problems:
            raise ProfileValidationError(
                "This profile configuration is not consistent:\n"
                + "\n".join(f"- {p}" for p in problems), problems)

    def _write(self, profile: Profile) -> None:
        write_json(self.identity_file(profile.id), profile.to_dict(), backup=True)

    def _store_new(self, profile: Profile) -> Profile:
        self._require_valid(profile)
        numbers = [int(p.name.split("_")[1]) for p in self.root.iterdir() if _ID.match(p.name)]
        number = max(numbers, default=0) + 1
        while True:
            profile.id = f"profile_{number:03d}"
            try:
                self.directory(profile.id).mkdir()  # atomic claim, also against other processes
                break
            except FileExistsError:
                number += 1
        try:
            self.browser_data(profile.id).mkdir()
            self._write(profile)
        except OSError:
            shutil.rmtree(self.directory(profile.id), ignore_errors=True)
            raise
        return profile

    def create_profile(self, name: str, template: str | None = None) -> Profile:
        with self._guard:
            try:
                identity = identity_from_template(template)
            except ValueError as exc:
                raise ProfileValidationError(str(exc)) from None
            defaults = self.settings.data
            if defaults.default_language:
                identity.locale = defaults.default_language
                identity.languages = languages_for_locale(defaults.default_language)
            if defaults.default_timezone:
                identity.timezone = defaults.default_timezone
            if defaults.default_resolution and identity.template == "native":
                width, _, height = defaults.default_resolution.partition("x")
                if width.isdigit() and height.isdigit():
                    identity.screen_width, identity.screen_height = int(width), int(height)
            profile = self._store_new(Profile("", self._check_name(name), now(), identity=identity,
                                              webrtc_policy=defaults.default_webrtc_policy))
            log_event("profile_created", profile=profile.id, template=identity.template)
            return profile

    def load_profile(self, profile_id: str) -> Profile:
        """Load an editable working copy; persist changes with save_profile."""
        with self._guard:
            self._loaded[profile_id] = profile = self._read(profile_id)
            return profile

    def save_profile(self, profile_id: str) -> Profile:
        """Validate and persist the working copy obtained from load_profile."""
        with self._guard:
            if not self.directory(profile_id).is_dir():
                raise ProfileNotFoundError(f"Profile '{profile_id}' does not exist.")
            profile = self._loaded.get(profile_id)
            if profile is None:
                raise IdentityManagerError(f"{profile_id} is not loaded; call load_profile first.")
            if profile.id != profile_id:
                raise ProfileValidationError("A profile's ID cannot be changed.")
            profile.name = self._check_name(profile.name, ignore=profile_id)
            self._require_valid(profile)
            self._write(profile)
            log_event("profile_saved", profile=profile_id)
            return profile

    def modify(self, profile_id: str, change: Callable[[Profile], None],
               validate: bool = True) -> Profile:
        """Read-modify-write that also keeps an outstanding working copy in step.

        Bookkeeping such as ``status`` passes validate=False, so that it still
        works for a profile whose settings were made inconsistent by hand.
        """
        with self._guard:
            profile = self._read(profile_id)
            change(profile)
            if validate:
                self._require_valid(profile)
            self._write(profile)
            if profile_id in self._loaded:
                change(self._loaded[profile_id])
            return profile

    def rename_profile(self, profile_id: str, name: str) -> Profile:
        with self._guard:
            name = self._check_name(name, ignore=profile_id)
            profile = self.modify(profile_id, lambda p: setattr(p, "name", name))
            log_event("profile_renamed", profile=profile_id)
            return profile

    def duplicate_profile(self, profile_id: str, name: str | None = None) -> Profile:
        """Copy the configuration only: cookies and storage are never copied."""
        with self._guard:
            source = self._read(profile_id)
            new_name = self._check_name(name) if name else self._unique_name(f"{source.name[:45]} copy")
            profile = self._store_new(Profile("", new_name, now(), webrtc_policy=source.webrtc_policy,
                                              identity=copy.deepcopy(source.identity)))
            log_event("profile_duplicated", source=profile_id, profile=profile.id)
            return profile

    def reset_profile(self, profile_id: str) -> Profile:
        """Return settings to the profile's template; browsing data is kept."""
        def change(profile: Profile) -> None:
            try:
                profile.identity = identity_from_template(profile.identity.template)
            except ValueError:
                profile.identity = identity_from_template("native")
            profile.webrtc_policy = "disable_non_proxied_udp"

        profile = self.modify(profile_id, change)
        log_event("profile_reset", profile=profile_id)
        return profile

    def delete_profile(self, profile_id: str) -> None:
        """Permanently delete a profile and all its browsing data."""
        with self._guard:
            directory = self.directory(profile_id)
            if not directory.is_dir():
                raise ProfileNotFoundError(f"Profile '{profile_id}' does not exist.")
            with self.lock(profile_id):
                # Rename first: an interrupted deletion then leaves no half profile.
                trash = self.root / f".trash-{profile_id}-{uuid.uuid4().hex[:8]}"
                try:
                    replace_with_retry(directory, trash)
                except OSError as exc:
                    raise IdentityManagerError(f"Could not delete {profile_id}: {exc}") from exc
            shutil.rmtree(trash, ignore_errors=True)
            self._loaded.pop(profile_id, None)
            log_event("profile_deleted", profile=profile_id)

    def purge_trash(self) -> None:
        for leftover in self.root.glob(".trash-profile_*"):
            shutil.rmtree(leftover, ignore_errors=True)

    # ----------------------------------------------------------- import/export

    def export_profile(self, profile_id: str, destination: str | Path) -> Path:
        """Write the configuration (never cookies or history) to a JSON file."""
        profile = self.get(profile_id)
        target = Path(destination).expanduser()
        if target.is_dir():
            safe = re.sub(r"[^\w\- ]+", "_", profile.name).strip() or profile.id
            target = target / f"{safe}.json"
        body = profile.to_dict()
        try:
            write_json(target, {
                "format": EXPORT_FORMAT, "format_version": 1, "exported_at": now(),
                "profile": {k: body[k] for k in ("name", "webrtc_policy", "identity")},
            })
        except OSError as exc:
            raise IdentityManagerError(f"Could not write {target}: {exc}") from exc
        log_event("profile_exported", profile=profile_id)
        return target

    def import_profile(self, source: str | Path) -> Profile:
        """Create a new profile from an exported file. Never overwrites one."""
        path = Path(source).expanduser()
        try:
            if path.stat().st_size > MAX_IMPORT_BYTES:
                raise ValueError("file is too large to be a profile configuration")
            raw = read_json(path)
            if not isinstance(raw, dict) or raw.get("format") != EXPORT_FORMAT:
                raise ValueError("not a profile exported by this application")
            if raw.get("format_version") != 1 or not isinstance(raw.get("profile"), dict):
                raise ValueError("unsupported export version")
            body = raw["profile"]
            name, policy = body.get("name"), body.get("webrtc_policy")
            if not isinstance(name, str) or not name.strip() or not isinstance(policy, str):
                raise ValueError("name or webrtc_policy is missing")
            identity = identity_from_dict(body.get("identity"))
        except OSError as exc:
            raise IdentityManagerError(f"Could not read {path}: {exc.strerror or exc}") from exc
        except ValueError as exc:
            raise ProfileValidationError(f"Cannot import {path.name}: {exc}") from exc
        with self._guard:
            profile = self._store_new(Profile("", self._unique_name(name), now(),
                                              webrtc_policy=policy, identity=identity))
        log_event("profile_imported", profile=profile.id)
        return profile
