"""Main window: dashboard, settings, and the bridge to background work.

Browser operations take seconds, so they run in a worker thread. Tk is only ever
touched from the main thread: workers and callbacks put functions in a queue.
"""

from __future__ import annotations

import gc
import queue
import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.diagnostics import run_diagnostics, save_report
from core.errors import IdentityManagerError
from core.identity_config import (LOCALES, WEBRTC_POLICIES, Profile, available_timezones, host_os,
                                  resolutions_for)
from core.logs import log_event
from core.service import IdentityService

from . import dialogs as d
from . import theme as t
from .profile_view import ProfileView, describe

LAST_USED = "Last selected profile"


class DashboardView(ctk.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, **t.SCROLL)
        self.app = app
        t.label(self, "Dashboard", size=24, bold=True).pack(fill="x", padx=18, pady=(20, 10))

        status = t.card(self)
        status.pack(fill="x", padx=16, pady=8)
        status.grid_columnconfigure((0, 1, 2), weight=1, uniform="status")
        self.values = {}
        for column, (key, title) in enumerate((("state", "Browser"), ("profile", "Active profile"),
                                               ("version", "Browser version"))):
            cell = ctk.CTkFrame(status, fg_color="transparent")
            cell.grid(row=0, column=column, sticky="nsew", padx=20, pady=(16, 6))
            t.label(cell, title, size=12, color=t.MUTED).pack(fill="x")
            self.values[key] = t.label(cell, size=17, bold=True, wraplength=230)
            self.values[key].pack(fill="x")
        cell = ctk.CTkFrame(status, fg_color="transparent")
        cell.grid(row=1, column=0, columnspan=3, sticky="ew", padx=20, pady=(6, 16))
        t.label(cell, "Current configuration", size=12, color=t.MUTED).pack(fill="x")
        self.values["config"] = t.label(cell)
        self.values["config"].pack(fill="x")
        self.values["checks"] = t.label(cell, size=12, color=t.MUTED, wraplength=760)
        self.values["checks"].pack(fill="x")

        privacy = t.card(self)
        privacy.pack(fill="x", padx=16, pady=8)
        t.label(privacy, "Network privacy status", size=12, color=t.MUTED).pack(fill="x", padx=20, pady=(16, 0))
        self.privacy = t.label(privacy, size=17, bold=True)
        self.privacy.pack(fill="x", padx=20)
        self.privacy_detail = t.label(privacy, size=12, color=t.MUTED, wraplength=780)
        self.privacy_detail.pack(fill="x", padx=20, pady=(2, 16))

        actions = t.card(self)
        actions.pack(fill="x", padx=16, pady=8)
        t.label(actions, "Quick actions", size=16, bold=True).pack(fill="x", padx=20, pady=(16, 6))
        grid = ctk.CTkFrame(actions, fg_color="transparent")
        grid.pack(fill="x", padx=14, pady=(0, 16))
        grid.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="actions")
        self.buttons = {}
        for index, (key, text, command, style) in enumerate((
            ("launch", "Launch browser", app.launch, "primary"),
            ("close", "Close browser", app.close_browser, "normal"),
            ("switch", "Switch profile", app.switch_profile, "normal"),
            ("diagnostics", "Open diagnostics", app.diagnostics, "normal"),
            ("cookies", "Clear cookies", app.clear_cookies, "normal"),
            ("storage", "Clear website storage", app.clear_storage, "normal"),
            ("export", "Export configuration", app.export_profile, "normal"),
        )):
            self.buttons[key] = t.button(grid, text, command, style, height=42)
            self.buttons[key].grid(row=index // 4, column=index % 4, sticky="ew", padx=6, pady=6)

    def refresh(self, profiles: list[Profile]) -> None:
        app, status = self.app, self.app.service.status
        active = next((p for p in profiles if p.id == app.service.active_id), None)
        damaged = active is None or active.status == "corrupted"
        state = "Working..." if app.busy else "Running" if status.running else "Stopped"
        self.values["state"].configure(text=state, text_color=t.STATUS["GREEN"] if status.running
                                       else t.GOLD if app.busy else t.TEXT)
        self.values["profile"].configure(text=active.name if active else "-")
        version = status.browser_version or (active.browser_version if active else None)
        self.values["version"].configure(text=version or "Known after first launch")
        self.values["config"].configure(text="This profile's configuration is damaged." if damaged
                                        else describe(active).replace("\n", "  |  "))
        bad = [c for c in status.checks if c.status != "ok"]
        checks = "Settings are verified each time the browser starts."
        if status.running:
            checks = ("Verified: the running browser reports this configuration." if not bad
                      else "Not in effect: " + "; ".join(f"{c.name} (page sees {c.actual})" for c in bad))
        self.values["checks"].configure(text=checks, text_color=t.STATUS["YELLOW"] if bad else t.MUTED)
        report = status.privacy
        self.privacy.configure(text=f"{report.status}: {report.summary}", text_color=t.STATUS[report.status])
        self.privacy_detail.configure(text="\n".join(report.messages))
        usable = not app.busy and not damaged
        for key, allowed in {
            "launch": usable and not status.running, "close": status.running and not app.busy,
            "switch": not app.busy and len(profiles) > 1, "diagnostics": usable, "cookies": usable,
            "storage": usable, "export": usable,
        }.items():
            self.buttons[key].configure(state="normal" if allowed else "disabled")
        self.buttons["launch"].configure(fg_color=t.GOLD if usable and not status.running else t.RAISED)


class SettingsView(ctk.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, **t.SCROLL)
        self.app = app
        data = app.service.settings.data
        t.label(self, "Settings", size=24, bold=True).pack(fill="x", padx=18, pady=(20, 10))
        self.vars = {}

        browser = self._section("Browser")
        self._text(browser, "browser_path", "Default browser (empty = find Chrome or Chromium automatically)",
                   data.browser_path)
        t.button(browser, "Browse...", self._browse, width=100).pack(anchor="w", padx=20, pady=(8, 0))

        startup = self._section("Startup")
        self.vars["startup_profile"] = ctk.StringVar(value=LAST_USED)
        self._title(startup, "Default profile")
        self.profile_menu = t.menu(startup, [LAST_USED], self.vars["startup_profile"], width=320)
        self.profile_menu.pack(anchor="w", padx=20)
        for key, text in (("launch_on_start", "Launch the browser when this application starts"),
                          ("restore_tabs", "Reopen the tabs of the last session")):
            self.vars[key] = ctk.BooleanVar(value=getattr(data, key))
            t.switch(startup, text, self.vars[key]).pack(anchor="w", padx=20, pady=(14, 0))
        self._text(startup, "start_url", "Start page (empty = built-in page)", data.start_url)

        defaults = self._section("Defaults for new profiles")
        for key, title, values in (
            ("default_language", "Language", [d.SYSTEM, *sorted(LOCALES)]),
            ("default_timezone", "Timezone (IANA name)", d.COMMON_TIMEZONES),
            ("default_resolution", "Resolution (for profiles of this computer)",
             [d.SYSTEM, *(f"{w}x{h}" for w, h in resolutions_for(host_os()))]),
        ):
            self.vars[key] = ctk.StringVar(value=getattr(data, key) or d.SYSTEM)
            self._title(defaults, title)
            t.combo(defaults, values, self.vars[key], width=320).pack(anchor="w", padx=20)

        network = self._section("Network privacy")
        self.vars["default_webrtc_policy"] = ctk.StringVar(
            value=WEBRTC_POLICIES.get(data.default_webrtc_policy, WEBRTC_POLICIES["disable_non_proxied_udp"]))
        self._title(network, "WebRTC policy for new profiles")
        t.menu(network, list(WEBRTC_POLICIES.values()), self.vars["default_webrtc_policy"],
               width=520).pack(anchor="w", padx=20)
        self._text(network, "stun_server", "STUN server, contacted only when diagnostics run", data.stun_server)
        self._text(network, "public_ip_url", "Public IP service for VPN comparison, https, optional "
                   "(it will see your address)", data.public_ip_url)

        self.message = t.label(self, wraplength=760)
        self.message.pack(fill="x", padx=20, pady=(8, 0))
        t.button(self, "Save settings", self.save, "primary", width=160).pack(anchor="w", padx=16, pady=(8, 24))

    def _section(self, title):
        frame = t.card(self)
        frame.pack(fill="x", padx=16, pady=8, ipady=8)
        t.label(frame, title, size=16, bold=True).pack(fill="x", padx=20, pady=(14, 0))
        return frame

    @staticmethod
    def _title(parent, text):
        t.label(parent, text, size=12, color=t.MUTED).pack(fill="x", padx=20, pady=(12, 2))

    def _text(self, parent, key, title, value):
        self.vars[key] = ctk.StringVar(value=value)
        self._title(parent, title)
        t.entry(parent, self.vars[key]).pack(fill="x", padx=20)

    def _browse(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Choose Chrome or Chromium")
        if path:
            self.vars["browser_path"].set(path)

    def refresh(self, profiles: list[Profile]) -> None:
        self.ids = {LAST_USED: "", **{p.name: p.id for p in profiles if p.status != "corrupted"}}
        self.profile_menu.configure(values=list(self.ids))
        saved = self.app.service.settings.data.startup_profile
        if self.vars["startup_profile"].get() not in self.ids or not self.winfo_ismapped():
            self.vars["startup_profile"].set(next((n for n, i in self.ids.items() if i == saved), LAST_USED))

    def save(self) -> None:
        values = {k: v.get().strip() if isinstance(v.get(), str) else v.get() for k, v in self.vars.items()}
        for key in ("default_language", "default_timezone", "default_resolution"):
            values[key] = "" if values[key] == d.SYSTEM else values[key]
        known = {f"{w}x{h}" for w, h in resolutions_for(host_os())}
        problem = (
            "The browser file does not exist." if values["browser_path"] and not Path(values["browser_path"]).is_file()
            else "Unknown language." if values["default_language"] and values["default_language"] not in LOCALES
            else "Unknown timezone; use a name such as Europe/Paris."
            if values["default_timezone"] and values["default_timezone"] not in available_timezones()
            else "Unknown screen resolution." if values["default_resolution"] and values["default_resolution"] not in known
            else "The start page must begin with http:// or https://."
            if values["start_url"] and not values["start_url"].startswith(("http://", "https://"))
            else "The STUN server must look like stun:host:port."
            if values["stun_server"] and not values["stun_server"].startswith(("stun:", "stuns:"))
            else "The public IP service must begin with https://."
            if values["public_ip_url"] and not values["public_ip_url"].startswith("https://") else "")
        if problem:
            self.message.configure(text=problem, text_color=t.STATUS["RED"])
            return
        values["startup_profile"] = self.ids.get(values["startup_profile"], "")
        values["default_webrtc_policy"] = d.key_of(WEBRTC_POLICIES, values["default_webrtc_policy"])
        try:
            self.app.service.settings.update(**values)
        except OSError as exc:
            self.message.configure(text=f"Could not save the settings: {exc}", text_color=t.STATUS["RED"])
            return
        self.message.configure(text="Settings saved.", text_color=t.STATUS["GREEN"])


class App(ctk.CTk):
    def __init__(self, service: IdentityService | None = None):
        super().__init__(fg_color=t.BLACK)
        self.title("Browser Identity Manager")
        self.geometry("1120x760")
        self.minsize(860, 560)
        self.busy = False
        self.closing = False
        self._calls: queue.SimpleQueue = queue.SimpleQueue()
        self.service = service or IdentityService()
        self.service.browser.on_change = lambda: self._calls.put(self.refresh)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        side = ctk.CTkFrame(self, fg_color=t.PANEL, corner_radius=0, width=200)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.pack_propagate(False)
        t.label(side, "Browser Identity\nManager", size=17, bold=True, color=t.GOLD).pack(
            fill="x", padx=20, pady=(26, 24))
        self.views = {"Dashboard": DashboardView(self, self), "Profiles": ProfileView(self, self),
                      "Settings": SettingsView(self, self)}
        self.tabs = {}
        for name in self.views:
            self.tabs[name] = t.button(side, name, lambda n=name: self.show(n), anchor="w",
                                       fg_color="transparent", height=40)
            self.tabs[name].pack(fill="x", padx=12, pady=2)
        self.notice = t.label(side, size=12, color=t.MUTED, wraplength=164)
        self.notice.pack(side="bottom", fill="x", padx=18, pady=18)

        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.show("Dashboard")
        self.refresh()
        # Tk objects must be finalised on this thread. Automatic collection can run in
        # a worker and freeze it, so it is replaced by a timer here.
        gc.disable()
        self._collect_garbage()
        self.after(50, self._pump)
        self.after(200, self._startup)

    def _startup(self) -> None:
        if self.service.recovered:
            self.say("Recovered after an unexpected shutdown. Profile files are intact.")
        chosen = self.service.settings.data.startup_profile
        if chosen in {p.id for p in self.service.list_profiles()}:
            self.service.settings.update(active_profile=chosen)
            self.refresh()
        if self.service.settings.data.launch_on_start:
            self.launch()

    # --------------------------------------------------------------- plumbing

    def show(self, name: str) -> None:
        for other, view in self.views.items():
            view.grid_forget() if other != name else view.grid(row=0, column=1, sticky="nsew")
            self.tabs[other].configure(fg_color=t.RAISED if other == name else "transparent",
                                       text_color=t.GOLD if other == name else t.TEXT)

    def say(self, text: str, color: str = t.MUTED) -> None:
        self.notice.configure(text=text, text_color=color)

    def refresh(self) -> None:
        try:
            profiles = self.service.list_profiles()
        except OSError as exc:
            self.say(f"Profiles could not be read: {exc}", t.STATUS["RED"])
            return
        for view in self.views.values():
            view.refresh(profiles)
        if self.service.status.last_exit == "crashed" and not self.busy:
            self.say("The browser ended unexpectedly. Your profile is intact; launch it again.",
                     t.STATUS["YELLOW"])

    def _collect_garbage(self) -> None:
        gc.collect()
        self.after(5000, self._collect_garbage)

    def destroy(self) -> None:
        super().destroy()
        gc.collect()
        gc.enable()

    def _pump(self) -> None:
        # Rescheduled first: a call may open a dialog and only return when it closes.
        self.after(50, self._pump)
        try:
            while True:
                self._calls.get_nowait()()
        except queue.Empty:
            pass

    def report_callback_exception(self, _kind, error, trace) -> None:
        if isinstance(error, (IdentityManagerError, OSError)):
            d.MessageDialog(self, "That did not work", str(error)).ask()
        else:
            log_event("interface_error", 40, exc_info=(type(error), error, trace))
            self.say("An unexpected error occurred. Details are in the log.", t.STATUS["RED"])

    def work(self, text: str, job, done=None) -> None:
        """Run ``job`` in the background, then ``done(result)`` in the interface."""
        if self.busy:
            return
        self.busy = True
        self.say(text, t.GOLD)
        self.refresh()

        def finish(result, error):
            self.busy = False
            self.say("")
            self.refresh()
            if self.closing:
                return
            if error is None:
                if done:
                    done(result)
            elif isinstance(error, (IdentityManagerError, OSError)):
                d.MessageDialog(self, "That did not work", str(error)).ask()
            else:
                d.MessageDialog(self, "Unexpected error",
                                f"{type(error).__name__}: {error}\nDetails are in the log.").ask()

        def run():
            result = error = None
            try:
                result = job()
            except Exception as exc:
                error = exc
                if not isinstance(exc, IdentityManagerError):
                    log_event("operation_failed", 40, exc_info=True)
            self._calls.put(lambda: finish(result, error))

        threading.Thread(target=run, name="operation", daemon=True).start()

    def _name(self, profile_id: str) -> str:
        return self.service.profiles.get(profile_id).name

    # ---------------------------------------------------------- browser actions

    def launch(self) -> None:
        self.work("Starting the browser...", self.service.launch)

    def close_browser(self) -> None:
        self.work("Closing the browser and saving its data...", self.service.close)

    def switch_profile(self, target: str | None = None) -> None:
        others = [p for p in self.service.list_profiles()
                  if p.status != "corrupted" and (p.id == target or p.id != self.service.active_id)]
        if not others:
            return
        choice = d.SwitchDialog(self, others, target).ask()
        if choice:
            self.work("Switching profile...", lambda: self.service.switch_profile(*choice))

    def clear_cookies(self) -> None:
        profile_id = self.service.active_id
        if d.ConfirmDialog(self, "Clear cookies?", f"All cookies of '{self._name(profile_id)}' are deleted "
                           "and you are signed out of its websites. Settings, website storage and other "
                           "profiles are not affected.", "Clear cookies", danger=True).ask():
            self.work("Clearing cookies...", lambda: self.service.clear_cookies(profile_id),
                      lambda _r: self.say("Cookies cleared."))

    def clear_storage(self) -> None:
        profile_id = self.service.active_id
        restart = "\n\nThe browser will be closed and opened again." if self.service.status.running else ""
        if d.ConfirmDialog(self, "Clear website storage?", "localStorage, databases and offline website data "
                           f"of '{self._name(profile_id)}' are deleted, including unsaved drafts. This cannot "
                           f"be undone. Cookies, settings and other profiles are not affected.{restart}",
                           "Clear storage", danger=True).ask():
            self.work("Clearing website storage...", lambda: self.service.clear_storage(profile_id),
                      lambda _r: self.say("Website storage cleared."))

    def diagnostics(self) -> None:
        choices = []
        if self.service.status.running:
            choices.append(("page", "Show the diagnostics page in the browser",
                            "Tests WebRTC in this profile and lists what websites can read.", "primary"))
        choices.append(("full", "Run the full self-test",
                        "Tests startup, isolation and persistence with temporary profiles in the background, "
                        "then saves a report. Your own data is not touched.",
                        "normal" if choices else "primary"))
        server = self.service.settings.data.stun_server
        choice = d.ChoiceDialog(self, "Diagnostics", f"The WebRTC test contacts {server}." if server else
                                "No STUN server is set, so only local WebRTC exposure is tested.", choices).ask()
        if choice == "page":
            self.work("Testing WebRTC...", lambda: self.service.browser.open_diagnostics(wait=15))
        elif choice == "full":
            def job():
                report = run_diagnostics(self.service, progress=lambda text: self._calls.put(
                    lambda: self.say(text, t.GOLD)))
                return report, save_report(report, self.service.paths.reports)

            def done(result):
                report, (_json_path, text_path) = result
                d.TextDialog(self, f"Diagnostics: {report.overall}", report.to_text(),
                             f"Saved as TXT and JSON in {text_path.parent}").ask()
            self.work("Running the self-test...", job, done)

    # ---------------------------------------------------------- profile actions

    def create_profile(self) -> None:
        answer = d.NameDialog(self, "New profile", "Create", templates=True).ask()
        if answer:
            self.service.create_profile(*answer)
            self.refresh()

    def edit_profile(self, profile_id: str) -> None:
        profile = self.service.load_profile(profile_id)
        in_use = self.service.status.profile_id == profile_id
        edited = d.ProfileEditor(self, profile, in_use).ask()
        if edited:
            # Reload: status fields may have changed while the dialog was open.
            current = self.service.load_profile(profile_id)
            current.name, current.identity = edited.name, edited.identity
            current.webrtc_policy = edited.webrtc_policy
            self.service.save_profile(profile_id)
            self.refresh()

    def duplicate_profile(self, profile_id: str) -> None:
        copy = self.service.profiles.duplicate_profile(profile_id)
        self.refresh()
        self.say(f"Created '{copy.name}'. Settings were copied; cookies and storage were not.")

    def reset_profile(self, profile: Profile) -> None:
        if d.ConfirmDialog(self, "Reset profile settings?", f"The settings of '{profile.name}' return to its "
                           "starting configuration. Cookies, website storage and history are kept.",
                           "Reset settings", danger=True).ask():
            self.service.profiles.reset_profile(profile.id)
            self.refresh()

    def delete_profile(self, profile: Profile) -> None:
        if d.ConfirmDialog(self, "Delete profile?", f"'{profile.name}' is permanently deleted with its settings, "
                           "cookies, history, bookmarks and website data. This cannot be undone.",
                           "Delete profile", danger=True).ask():
            self.work("Deleting the profile...", lambda: self.service.delete_profile(profile.id))

    def export_profile(self, profile_id: str | None = None) -> None:
        profile_id = profile_id or self.service.active_id
        path = filedialog.asksaveasfilename(parent=self, title="Export configuration", defaultextension=".json",
                                            initialfile=f"{profile_id}.json", filetypes=[("Profile", "*.json")])
        if path:
            self.service.export_profile(profile_id, path)
            self.say("Exported. The file contains settings only, no cookies.")

    def import_profile(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Import configuration",
                                          filetypes=[("Profile", "*.json"), ("All files", "*")])
        if path:
            profile = self.service.import_profile(path)
            self.refresh()
            self.say(f"Imported '{profile.name}'.")

    def quit_app(self) -> None:
        """The browser depends on this application, so it is closed properly first."""
        if self.closing:
            return
        self.closing = True

        def finish() -> None:
            if self.busy:
                self.after(100, finish)
            elif self.service.status.running:
                self.work("Closing the browser and saving its data...", self.service.close)
                self.after(100, finish)
            else:
                self.destroy()
        finish()


def run() -> int:
    ctk.set_appearance_mode("dark")
    service = IdentityService()
    app = App(service)
    try:
        app.mainloop()
    finally:
        service.shutdown()
    return 0
