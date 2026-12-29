"""Drives the real desktop interface. Skipped where no display is available."""

import time

import pytest

tkinter = pytest.importorskip("tkinter")
pytest.importorskip("customtkinter")


@pytest.fixture
def app(service):
    from gui.dashboard import App

    try:
        window = App(service)
    except tkinter.TclError as exc:
        pytest.skip(f"no display: {exc}")
    # The interface shows a browser window; tests keep it hidden.
    launch, switch = service.launch, service.switch_profile
    service.launch = lambda profile_id=None, headless=True: launch(profile_id, headless=True)
    service.switch_profile = lambda *args: switch(*args, headless=True)
    window.failures = []
    window.report_callback_exception = lambda *error: window.failures.append(error)
    yield window
    failures = window.failures
    window.destroy()
    assert failures == []


def pump(app, condition, timeout=30):
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "timed out"
        app.update()
        time.sleep(0.02)


def answer(app, action):
    """Act on the next dialog once it is open."""
    from gui.dialogs import Dialog

    def attempt():
        dialogs = [w for w in app.winfo_children() if isinstance(w, Dialog)]
        action(dialogs[-1]) if dialogs else app.after(50, attempt)
    app.after(300, attempt)


def test_launch_switch_and_close(app, service):
    b = service.create_profile("B")
    app.refresh()
    app.launch()
    pump(app, lambda: not app.busy)
    assert service.status.running
    assert app.views["Dashboard"].values["state"].cget("text") == "Running"

    answer(app, lambda w: w.destroy())  # cancelling changes nothing
    app.switch_profile(b.id)
    assert service.status.profile_id == "profile_001" and not app.busy

    answer(app, lambda w: w.choose((True, True)))
    app.switch_profile(b.id)
    pump(app, lambda: not app.busy)
    assert service.active_id == b.id and service.status.running

    app.close_browser()
    pump(app, lambda: not app.busy)
    assert not service.status.running


def test_profile_dialogs(app, service):
    answer(app, lambda w: (w.name.set("New"), w.submit()))
    app.create_profile()
    profile_id = service.profiles.resolve("New")

    def edit(window):
        window.vars["os"].set("Windows")
        window.vars["screen"].set("1470x956")  # not a Windows size
        window.submit()
        assert window.winfo_exists()
        window.vars["screen"].set("1920x1080")
        window.vars["timezone"].set("Europe/Madrid")
        window.submit()
    answer(app, edit)
    app.edit_profile(profile_id)
    saved = service.profiles.get(profile_id).identity
    assert (saved.os, saved.screen_width, saved.timezone) == ("windows", 1920, "Europe/Madrid")

    answer(app, lambda w: w.destroy())
    app.delete_profile(service.profiles.get(profile_id))
    assert len(service.list_profiles()) == 2
    answer(app, lambda w: w.finish(True))
    app.delete_profile(service.profiles.get(profile_id))
    pump(app, lambda: not app.busy)
    assert len(service.list_profiles()) == 1


def test_settings_are_validated(app, service):
    view = app.views["Settings"]
    view.vars["default_timezone"].set("Mars/Base")
    view.save()
    assert service.settings.data.default_timezone == ""
    view.vars["default_timezone"].set("Asia/Tokyo")
    view.save()
    assert service.create_profile("T").identity.timezone == "Asia/Tokyo"
