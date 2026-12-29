"""Isolation between profiles, identity in every context, and WebRTC."""

import pytest
from conftest import wait_until

from core.errors import BrowserError, ProfileLockedError, ProfileValidationError
from core.identity_config import OS_INFO
from core.service import IdentityService

SESSION = ("return [document.cookie, localStorage.getItem('who'), sessionStorage.getItem('who')]")


def sign_in(driver, url, who):
    driver.get(url)
    driver.execute_script("document.cookie = `who=${arguments[0]}; max-age=3600`;"
                          "localStorage.setItem('who', arguments[0]); sessionStorage.setItem('who', arguments[0]);",
                          who)


def restored_tab(service, url):
    """The tab the application reopened by itself."""
    driver = service.browser.driver
    for handle in driver.window_handles:
        driver.switch_to.window(handle)
        if driver.current_url == url:
            return driver
    raise AssertionError("tab was not restored")


def test_profiles_are_isolated_and_restored(service, site):
    a, b = service.create_profile("Profile A"), service.create_profile("Profile B")
    service.switch_profile(a.id, headless=True)
    sign_in(service.browser.driver, site.url, "A")

    service.switch_profile(b.id, headless=True)
    service.browser.driver.get(site.url)
    assert service.browser.driver.execute_script(SESSION) == ["", None, None]
    sign_in(service.browser.driver, site.url, "B")

    service.switch_profile(a.id, headless=True)
    assert service.active_id == a.id
    assert restored_tab(service, site.url).execute_script(SESSION) == ["who=A", "A", "A"]

    service.switch_profile(b.id, clear_cookies=True, headless=True)
    assert restored_tab(service, site.url).execute_script(SESSION) == ["", "B", "B"]

    service.switch_profile(a.id, clear_cookies=True, clear_storage=True, headless=True)
    service.browser.driver.get(site.url)
    assert service.browser.driver.execute_script(SESSION) == ["", None, None]

    service.switch_profile(b.id, headless=True)  # clearing A left B alone
    assert restored_tab(service, site.url).execute_script(SESSION)[1:] == ["B", "B"]


def test_running_profile_is_protected(service, home):
    service.launch(headless=True)
    with pytest.raises(BrowserError):
        service.launch(headless=True)
    with pytest.raises(BrowserError):
        service.delete_profile(service.active_id)
    other = IdentityService(home)  # a second copy of the application
    assert other.recovered == [] and service.status.running
    with pytest.raises(ProfileLockedError):
        other.launch(headless=True)
    assert service.status.running


def test_invalid_target_does_not_close_current_browser(service, home):
    b = service.create_profile("B")
    file = home.profiles / b.id / "identity.json"
    file.write_text(file.read_text().replace('"platform": null', '"platform": "Amiga"'))
    service.launch(headless=True)
    with pytest.raises(ProfileValidationError):
        service.switch_profile(b.id, headless=True)
    assert service.status.running and service.status.profile_id == service.active_id == "profile_001"


@pytest.mark.parametrize("template", ["windows-laptop", "macbook-air", "linux-desktop"])
def test_identity_is_the_same_in_every_context(service, site, template):
    p = service.create_profile("P", template)
    service.load_profile(p.id).identity.timezone = "Asia/Tokyo"
    service.save_profile(p.id)
    status = service.launch(p.id, headless=True)
    assert [c for c in status.checks if c.status != "ok"] == []
    driver, info = service.browser.driver, OS_INFO[p.identity.os]

    for number in range(3):  # first tab, then two new ones, each navigated twice
        if number:
            driver.switch_to.new_window("tab")
        driver.get(site.url)
        driver.get(site.url + "contexts")
        assert wait_until(lambda: driver.execute_script("return !!(seen.frame && seen.worker)"))
        page, frame, worker = driver.execute_script("return [top_, seen.frame, seen.worker]")
        assert info.ua_token in page[0] and page[1:] == [
            info.navigator_platform, p.identity.hardware_concurrency, p.identity.device_memory, "Asia/Tokyo"]
        assert frame == [*page, p.identity.screen_width]
        assert worker == page

    driver.close()  # a closing sibling must not take the timezone with it
    driver.switch_to.window(driver.window_handles[0])
    assert wait_until(lambda: driver.execute_script(
        "return Intl.DateTimeFormat().resolvedOptions().timeZone") == "Asia/Tokyo", 3)
    path, headers = site.requests[-1]
    assert info.ua_token in headers["User-Agent"]
    assert headers["sec-ch-ua-platform"] == f'"{info.ch_platform}"'


def test_native_profile_changes_nothing_and_automation_is_not_hidden(service, site):
    service.launch(headless=True)
    driver = service.browser.driver
    driver.get(site.url)
    assert driver.execute_script("return navigator.webdriver") is True
    assert "[native code]" in driver.execute_script(
        "return Object.getOwnPropertyDescriptor(Navigator.prototype, 'deviceMemory')?.get.toString() "
        "?? '[native code]'")


@pytest.mark.parametrize("policy, expected", [("disable_non_proxied_udp", "GREEN"), ("default", "RED")])
def test_webrtc_policy_against_a_real_stun_server(service, stun, policy, expected):
    server, address = stun
    service.settings.update(stun_server=server)
    service.load_profile("profile_001").webrtc_policy = policy
    service.save_profile("profile_001")
    service.launch(headless=True)
    report = service.browser.open_diagnostics(wait=15)
    assert report.status == expected, report
    assert (address in str(report.messages)) == (expected == "RED")


@pytest.mark.parametrize("mode", ["software", "disabled"])
def test_webgl_modes(service, mode):
    service.load_profile("profile_001").identity.webgl = mode
    service.save_profile("profile_001")
    checks = {c.name: c for c in service.launch(headless=True).checks}
    assert checks["WebGL"].status == "ok", checks["WebGL"]
