"""Restart, clearing data, crashes and recovery with a real browser."""

import os
import subprocess
import sys

import psutil
import pytest
from conftest import ROOT, wait_until

from core.browser_manager import browser_processes
from core.errors import BrowserError
from core.service import IdentityService

STORE = """const done = arguments[0]; localStorage.setItem('k', 'v');
const r = indexedDB.open('db', 1); r.onupgradeneeded = () => r.result.createObjectStore('s');
r.onsuccess = () => { r.result.close(); done(true); };"""
DATABASES = "const done = arguments[0]; indexedDB.databases().then(d => done(d.map(x => x.name)));"


def running(service, profile_id):
    return [p for p in browser_processes(service.profiles.browser_data(profile_id))
            if p.status() != psutil.STATUS_ZOMBIE]


def configure(service, profile_id, **values):
    profile = service.load_profile(profile_id)
    for key, value in values.items():
        setattr(profile.identity, key, value)
    service.save_profile(profile_id)


def test_application_restart_restores_profile_and_configuration(service, home, site):
    a = service.create_profile("A", "windows-laptop")
    configure(service, a.id, timezone="Asia/Kolkata", locale="fr-FR", languages=["fr-FR", "fr"])
    first = service.launch(a.id, headless=True)
    assert [c for c in first.checks if c.status != "ok"] == []
    service.browser.driver.get(site.url)
    service.browser.driver.execute_script("document.cookie = 'login=1; max-age=3600'")
    service.close()
    saved = service.profiles.get(a.id)

    again = IdentityService(home)
    assert again.active_id == a.id
    status = again.launch(headless=True)
    try:
        assert again.profiles.get(a.id).identity == saved.identity
        assert [(c.name, c.actual) for c in status.checks] == [(c.name, c.actual) for c in first.checks]
        again.browser.driver.get(site.url)
        assert again.browser.driver.execute_script("return document.cookie") == "login=1"
    finally:
        again.shutdown()


def test_clearing_cookies_and_storage_is_selective(service, site):
    a = service.active_id
    configure(service, a, timezone="Asia/Tokyo")
    settings = service.profiles.get(a).identity
    service.launch(a, headless=True)
    service.browser.driver.get(site.url)
    service.browser.driver.execute_script("document.cookie = 'login=1; max-age=3600'")
    service.browser.driver.execute_async_script(STORE)

    service.clear_cookies(a)  # while running
    assert service.browser.driver.execute_script("return [document.cookie, localStorage.k]") == ["", "v"]

    service.browser.driver.execute_script("document.cookie = 'login=2; max-age=3600'")
    service.close()
    service.clear_cookies(a)  # while stopped
    service.launch(a, headless=True)
    service.browser.driver.get(site.url)
    assert service.browser.driver.execute_script("return [document.cookie, localStorage.k]") == ["", "v"]
    assert service.browser.driver.execute_async_script(DATABASES) == ["db"]

    service.browser.driver.execute_script("document.cookie = 'login=3; max-age=3600'")
    service.clear_storage(a, headless=True)
    service.browser.driver.get(site.url)
    assert service.browser.driver.execute_script(
        "return [document.cookie, localStorage.length]") == ["login=3", 0]
    assert service.browser.driver.execute_async_script(DATABASES) == []
    assert service.profiles.get(a).identity == settings


def test_browser_crash_is_detected_and_cleaned_up(service, site):
    a = service.active_id
    service.launch(a, headless=True)
    service.browser.driver.get(site.url)
    driver_pid = service.browser.driver.service.process.pid
    main = [p for p in running(service, a) if not any(x.startswith("--type=") for x in p.cmdline())]
    for process in main:
        process.kill()
    assert wait_until(lambda: not service.status.running)
    assert service.status.last_exit == "crashed"
    assert service.profiles.get(a).status == "crashed"
    assert running(service, a) == [] and not psutil.pid_exists(driver_pid)
    service.launch(a, headless=True)  # the lock was released and the profile still works
    assert service.profiles.get(a).status == "running"


def test_user_closing_the_last_tab_is_a_normal_exit(service):
    service.launch(headless=True)
    client = service.browser._injector.client
    for target in client.call("Target.getTargets")["targetInfos"]:
        if target["type"] == "page":
            client.send("Target.closeTarget", {"targetId": target["targetId"]})
    assert wait_until(lambda: not service.status.running)
    assert service.status.last_exit == "closed_by_user"
    assert service.profiles.get(service.active_id).status == "ready"


def test_recovery_after_the_application_is_killed(home, child_env):
    code = ("import sys, time; sys.path.insert(0, sys.argv[1]); from core.service import service;"
            "service().launch(headless=True); print(service().browser.driver.service.process.pid, flush=True);"
            "time.sleep(60)")
    child = subprocess.Popen([sys.executable, "-c", code, str(ROOT)], env=child_env, text=True,
                             stdout=subprocess.PIPE)
    driver_pid = int(child.stdout.readline())
    child.kill()
    child.wait()

    service = IdentityService(home)
    assert service.recovered == ["profile_001"]
    assert running(service, "profile_001") == []
    assert not psutil.pid_exists(driver_pid) or psutil.Process(driver_pid).status() == psutil.STATUS_ZOMBIE
    assert service.profiles.get("profile_001").status == "crashed"
    service.launch(headless=True)
    service.shutdown()
    assert service.profiles.get("profile_001").status == "ready"


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the broken program")
@pytest.mark.parametrize("setting", ["browser_path", "driver_path"])
def test_failed_start_releases_everything(service, tmp_path, setting):
    fake = tmp_path / "fake"
    fake.write_text("#!/bin/sh\nexit 1\n")
    fake.chmod(0o755)
    service.settings.update(**{setting: str(fake)})
    with pytest.raises(BrowserError):
        service.launch(headless=True)
    assert not service.status.running and service.profiles.get(service.active_id).status == "ready"
    service.settings.update(**{setting: ""})
    assert service.launch(headless=True).running


def test_diagnostics_report(service, home):
    from core.diagnostics import run_diagnostics, save_report

    report = run_diagnostics(service)
    assert report.overall == "PASS", report.to_text()
    assert len(report.results) == 13
    for path in save_report(report, home.reports):
        assert path.stat().st_size > 500
