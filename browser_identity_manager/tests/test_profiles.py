"""Profile management, validation, file safety and the CLI. No browser needed."""

import json
import subprocess
import sys

import pytest
from conftest import ROOT

from core import logs
from core.errors import (IdentityManagerError, ProfileCorruptedError, ProfileExistsError,
                         ProfileLockedError, ProfileNotFoundError, ProfileValidationError)
from core.identity_config import (TEMPLATES, Identity, Profile, build_user_agent, errors_only,
                                  identity_from_template, validate_profile)
from core.network_privacy import analyse
from core.service import IdentityService
from core.settings import Paths


def make(**identity):
    return Profile("profile_001", "Test", "2025-01-01T00:00:00+00:00", identity=Identity(**identity))


def error_fields(profile, version=None):
    return {i.field for i in errors_only(validate_profile(profile, version))}


# ------------------------------------------------------------------ validation


@pytest.mark.parametrize("template", TEMPLATES)
def test_templates_are_consistent(template):
    profile = make()
    profile.identity = identity_from_template(template)
    assert error_fields(profile) == set()


@pytest.mark.parametrize("identity, field", [
    (dict(os="windows", platform="MacIntel"), "platform"),
    (dict(os="macos", platform="Win32"), "platform"),
    (dict(os="linux", platform="Win32"), "platform"),
    (dict(os="macos", user_agent=build_user_agent("windows", 140)), "user_agent"),
    (dict(user_agent="Mozilla/5.0 Firefox/130.0"), "user_agent"),
    (dict(languages=["fr-FR"], locale="en-US"), "locale"),
    (dict(languages=["en-US"], locale="en-FR"), "locale"),
    (dict(languages=["english"]), "languages"),
    (dict(timezone="Europe/Atlantis"), "timezone"),
    (dict(screen_width=1920), "screen"),
    (dict(os="windows", screen_width=1921, screen_height=1000), "screen"),
    (dict(os="macos", screen_width=1366, screen_height=768), "screen"),
    (dict(os="macos", screen_width=1512, screen_height=982, device_scale_factor=1.25), "device_scale_factor"),
    (dict(hardware_concurrency=7), "hardware_concurrency"),
    (dict(device_memory=12), "device_memory"),
    (dict(webgl="Radeon"), "webgl"),
    (dict(os="amiga"), "os"),
])
def test_contradictions_are_errors(identity, field):
    assert field in error_fields(make(**identity))


def test_user_agent_must_match_installed_browser():
    profile = make(os="windows", user_agent=build_user_agent("windows", 120))
    assert error_fields(profile, "120.0.6000.1") == set()
    assert error_fields(profile, "121.0.6000.1") == {"user_agent"}


# ------------------------------------------------------------------ management


def test_first_start_creates_default_profile(service, home):
    assert [p.name for p in service.list_profiles()] == ["Default"]
    assert service.active_id == "profile_001"
    assert (home.profiles / "profile_001" / "identity.json").is_file()
    assert (home.profiles / "profile_001" / "browser_data").is_dir()


def test_load_edit_save(service, home):
    profile = service.load_profile("profile_001")
    profile.identity.timezone = "Asia/Tokyo"
    service.save_profile("profile_001")
    assert IdentityService(home).profiles.get("profile_001").identity.timezone == "Asia/Tokyo"


def test_invalid_edit_is_refused_and_disk_unchanged(service):
    service.load_profile("profile_001").identity.timezone = "Nowhere"
    with pytest.raises(ProfileValidationError):
        service.save_profile("profile_001")
    assert service.profiles.get("profile_001").identity.timezone is None


def test_names_are_unique_and_rename_works(service):
    a = service.create_profile("A")
    with pytest.raises(ProfileExistsError):
        service.create_profile(" a ")
    service.profiles.rename_profile(a.id, "Renamed")
    assert service.profiles.resolve("renamed") == a.id
    with pytest.raises(ProfileValidationError):
        service.create_profile("profile_001")


def test_duplicate_copies_configuration_not_data(service):
    a = service.create_profile("A", "windows-laptop")
    (service.profiles.browser_data(a.id) / "secret").write_text("cookie")
    copy = service.profiles.duplicate_profile(a.id)
    assert copy.identity == a.identity and copy.id != a.id
    assert list(service.profiles.browser_data(copy.id).iterdir()) == []


def test_reset_keeps_browsing_data(service):
    a = service.create_profile("A", "windows-laptop")
    (service.profiles.browser_data(a.id) / "data").write_text("x")
    service.load_profile(a.id).identity.timezone = "Asia/Tokyo"
    service.save_profile(a.id)
    assert service.profiles.reset_profile(a.id).identity == identity_from_template("windows-laptop")
    assert (service.profiles.browser_data(a.id) / "data").exists()


def test_delete_only_removes_that_profile(service):
    a, b = service.create_profile("A"), service.create_profile("B")
    service.delete_profile(a.id)
    assert {p.id for p in service.list_profiles()} == {"profile_001", b.id}
    with pytest.raises(ProfileNotFoundError):
        service.load_profile(a.id)


def test_deleting_last_profile_recreates_default(service):
    service.delete_profile("profile_001")
    assert [p.name for p in service.list_profiles()] == ["Default"]


@pytest.mark.parametrize("bad", ["..", "../x", "profile_001/..", "profile_1", "", "/etc"])
def test_unsafe_ids_are_refused(service, bad):
    for operation in (service.load_profile, service.delete_profile):
        with pytest.raises(ProfileNotFoundError):
            operation(bad)


def test_export_import_roundtrip(service, tmp_path):
    a = service.create_profile("Profile A", "macbook-air")
    path = service.export_profile(a.id, tmp_path)
    imported = service.import_profile(path)
    assert imported.id != a.id and imported.name == "Profile A (2)" and imported.identity == a.identity
    assert set(json.loads(path.read_text())["profile"]) == {"name", "webrtc_policy", "identity"}


@pytest.mark.parametrize("content", [
    "not json", "[]", "{}", '{"format": "browser-identity-profile", "format_version": 1, "profile": {}}',
    '{"format": "browser-identity-profile", "format_version": 1, "profile": {"name": "x", '
    '"webrtc_policy": "default", "identity": {"os": "windows", "platform": "MacIntel"}}}',
    '{"format": "browser-identity-profile", "format_version": 1, "profile": {"name": "x", '
    '"webrtc_policy": "default", "identity": {"device_memory": "8"}}}',
])
def test_bad_imports_are_refused(service, tmp_path, content):
    path = tmp_path / "bad.json"
    path.write_text(content)
    with pytest.raises(IdentityManagerError):
        service.import_profile(path)
    assert len(service.list_profiles()) == 1


# ----------------------------------------------------------------- file safety


def test_damaged_file_is_restored_from_backup(service, home):
    service.profiles.rename_profile("profile_001", "Second")  # first version becomes the backup
    file = home.profiles / "profile_001" / "identity.json"
    file.write_text(file.read_text()[:40])
    assert service.profiles.get("profile_001").name == "Default"
    assert (file.parent / "identity.json.corrupt").exists()


def test_unrecoverable_profile_is_listed_and_does_not_block_others(service, home):
    a = service.create_profile("A")
    (home.profiles / a.id / "identity.json").write_text("{")
    with pytest.raises(ProfileCorruptedError):
        service.load_profile(a.id)
    assert {p.id: p.status for p in IdentityService(home).list_profiles()} == {
        "profile_001": "ready", a.id: "corrupted"}


def test_corrupt_settings_do_not_prevent_start(service, home):
    home.settings.write_text("{{{")
    home.settings.with_name("settings.json.bak").unlink(missing_ok=True)
    assert IdentityService(home).active_id == "profile_001"


def test_lock_is_exclusive(service):
    with service.profiles.lock("profile_001"):
        with pytest.raises(ProfileLockedError):
            service.delete_profile("profile_001")
        with pytest.raises(ProfileLockedError):
            service.clear_cookies("profile_001")
    service.clear_cookies("profile_001")


def test_logs_never_contain_secrets(service, home):
    logs.log_event("test", password="hunter2", nested={"auth_token": "abc123"}, cookie_value="c00kie",
                   note="failed at https://user:pw@example.com/reset?key=s3cret")
    text = (home.logs / "app.log").read_text()
    for secret in ("hunter2", "abc123", "c00kie", "s3cret", "user:pw"):
        assert secret not in text
    assert "https://example.com" in text and '"event": "profile_created"' in text


# ------------------------------------------------------------ privacy verdicts

STRICT = "disable_non_proxied_udp"


def candidate(address, kind="host"):
    return f"candidate:1 1 udp 2113937151 {address} 40000 typ {kind} generation 0"


@pytest.mark.parametrize("lines, policy, public_ip, expected", [
    ([], STRICT, None, "GREEN"),
    ([], "default", None, "YELLOW"),
    ([candidate("abc.local")], "default", None, "YELLOW"),
    ([candidate("192.168.1.20")], "default", None, "RED"),
    ([candidate("fd00::1")], STRICT, None, "RED"),
    ([candidate("8.8.8.8", "srflx")], "default", None, "RED"),
    ([candidate("8.8.8.8", "srflx")], "default", "1.1.1.1", "RED"),
    ([candidate("8.8.8.8", "srflx")], "default", "8.8.8.8", "YELLOW"),
])
def test_privacy_verdicts(lines, policy, public_ip, expected):
    assert analyse({"candidates": lines}, policy, True, public_ip, []).status == expected


def test_failed_probe_is_never_green():
    assert analyse({"candidates": [], "error": "blocked"}, STRICT, True, None, []).status == "YELLOW"
    assert analyse({"candidates": [], "timedOut": True}, STRICT, True, None, []).status == "YELLOW"


# ------------------------------------------------------------------------- CLI


def test_cli(child_env, tmp_path):
    def cli(*args):
        return subprocess.run([sys.executable, str(ROOT / "main.py"), *args], env=child_env, cwd=tmp_path,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert cli("--create-profile", "Profile A").returncode == 0
    assert "Profile A" in cli("--list-profiles").stdout
    assert cli("--export", "Profile A").returncode == 0
    assert "Profile A (2)" in cli("--import", "Profile A.json").stdout
    assert cli("--clear-cookies", "Profile A", "--yes").returncode == 0
    refused = cli("--delete-profile", "Profile A")
    assert refused.returncode == 1 and "--yes" in refused.stderr
    assert cli("--delete-profile", "Profile A", "--yes").returncode == 0
    missing = cli("--profile", "Profile A")
    assert missing.returncode == 1 and "No profile named" in missing.stderr
    assert "Traceback" not in missing.stderr
    assert cli("--nonsense").returncode == 2


def test_functional_api(home, monkeypatch, tmp_path):
    from core import service as api

    monkeypatch.setattr(api, "_default", IdentityService(home))
    profile = api.create_profile("Script", template="linux-desktop")
    api.load_profile(profile.id).name = "Scripted"
    api.save_profile(profile.id)
    path = api.export_profile(profile.id, tmp_path / "out.json")
    assert api.import_profile(path).name == "Scripted (2)"
    api.delete_profile(profile.id)
    assert [p.name for p in api.list_profiles()] == ["Default", "Scripted (2)"]
