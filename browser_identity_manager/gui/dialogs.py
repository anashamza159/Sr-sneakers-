"""Modal dialogs. Each returns its result from ``ask()``; closing one means cancel."""

from __future__ import annotations

import copy

import customtkinter as ctk

from core.identity_config import (CPU_COUNTS, LOCALES, MAC_CPU_COUNTS, MEMORY_SIZES, TEMPLATES,
                                  WEBRTC_POLICIES, Profile, effective_os, errors_only,
                                  languages_for_locale, resolutions_for, validate_profile)

from . import theme as t

SYSTEM = "System default"
COMMON_TIMEZONES = [
    SYSTEM, "UTC", "Africa/Cairo", "Africa/Casablanca", "Africa/Johannesburg", "Africa/Lagos",
    "America/Chicago", "America/Denver", "America/Los_Angeles", "America/Mexico_City",
    "America/New_York", "America/Sao_Paulo", "America/Toronto", "Asia/Dubai", "Asia/Kolkata",
    "Asia/Shanghai", "Asia/Singapore", "Asia/Tokyo", "Australia/Sydney", "Europe/Berlin",
    "Europe/Istanbul", "Europe/London", "Europe/Madrid", "Europe/Paris", "Europe/Rome",
]
OS_LABELS = {"native": "This computer (real system)", "windows": "Windows", "macos": "macOS",
             "linux": "Linux"}
WEBGL_LABELS = {"default": "Default (real GPU)", "software": "Software rendering",
                "disabled": "Disabled"}


def key_of(labels: dict[str, str], text: str) -> str:
    return next(k for k, v in labels.items() if v == text)


class Dialog(ctk.CTkToplevel):
    def __init__(self, parent, title: str, width: int = 480):
        super().__init__(parent, fg_color=t.PANEL)
        self.withdraw()
        self.title(title)
        self.result = None
        self.wrap = width - 56
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=28, pady=24)
        t.label(self.body, title, size=19, bold=True).pack(fill="x")
        self.transient(parent)
        self.resizable(False, False)
        self.bind("<Escape>", lambda _e: self.destroy())

    def finish(self, value) -> None:
        self.result = value
        self.destroy()

    def text(self, message: str, color=t.MUTED, **pack) -> ctk.CTkLabel:
        widget = t.label(self.body, message, color=color, wraplength=self.wrap)
        widget.pack(fill="x", **{"pady": (8, 0), **pack})
        return widget

    def footer(self, *buttons) -> None:
        """Buttons as (text, command, style), the main action last."""
        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x", pady=(22, 0))
        for text, command, style in reversed(buttons):
            t.button(row, text, command, style).pack(side="right", padx=(10, 0))

    def ask(self):
        self.update_idletasks()
        parent = self.master
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.deiconify()
        self.lift()
        self.wait_visibility()
        self.grab_set()
        self.focus_force()
        self.wait_window()
        return self.result


class MessageDialog(Dialog):
    def __init__(self, parent, title, message):
        super().__init__(parent, title)
        self.text(message, t.TEXT)
        self.footer(("OK", self.destroy, "primary"))


class ConfirmDialog(Dialog):
    """Returns True only when the action button was pressed."""

    def __init__(self, parent, title, message, action, danger=False):
        super().__init__(parent, title)
        self.text(message, t.TEXT)
        self.footer(("Cancel", self.destroy, "normal"),
                    (action, lambda: self.finish(True), "danger" if danger else "primary"))


class ChoiceDialog(Dialog):
    """Choices are (value, title, consequence, style)."""

    def __init__(self, parent, title, message, choices):
        super().__init__(parent, title, 520)
        self.text(message)
        self.add_choices(choices)

    def add_choices(self, choices) -> None:
        for value, title, consequence, style in choices:
            t.button(self.body, title, lambda v=value: self.choose(v), style).pack(fill="x", pady=(16, 0))
            t.label(self.body, consequence, size=12, color=t.MUTED,
                    wraplength=self.wrap).pack(fill="x", pady=(4, 0))
        self.footer(("Cancel", self.destroy, "normal"))

    def choose(self, value) -> None:
        self.finish(value)


class SwitchDialog(ChoiceDialog):
    """Returns (profile id, clear cookies, clear storage)."""

    def __init__(self, parent, profiles: list[Profile], target: str | None):
        Dialog.__init__(self, parent, "Switch Browser Profile?", 520)
        self.text("You are about to switch to another browser profile. This may change browser "
                  "settings and persistent session data. An open browser is closed first; its own "
                  "data is always kept.")
        self.ids = {p.name: p.id for p in profiles}
        chosen = next((p.name for p in profiles if p.id == target), profiles[0].name)
        self.target = ctk.StringVar(value=chosen)
        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x", pady=(14, 0))
        t.label(row, "Switch to").pack(side="left", padx=(0, 12))
        if target:
            t.label(row, chosen, bold=True, color=t.GOLD).pack(side="left")
        else:
            t.menu(row, list(self.ids), self.target, width=300).pack(side="left")
        self.add_choices([
            ((False, False), "Switch and preserve existing data",
             "You stay signed in to websites in that profile.", "primary"),
            ((True, False), "Switch and clear cookies",
             "Deletes that profile's cookies: you are signed out of its websites. Other website "
             "data and all settings stay.", "normal"),
            ((True, True), "Switch and clear cookies and website storage",
             "Also deletes that profile's localStorage, databases and offline website data, such as "
             "unsaved drafts. This cannot be undone. Settings, history and bookmarks stay.", "danger"),
        ])

    def choose(self, value) -> None:
        self.finish((self.ids[self.target.get()], *value))


class NameDialog(Dialog):
    """Returns (name, template) or just the name when no template is offered."""

    def __init__(self, parent, title, action, name="", templates=False):
        super().__init__(parent, title, 440)
        self.templates = templates
        self.name = ctk.StringVar(value=name)
        t.label(self.body, "Profile name", color=t.MUTED).pack(fill="x", pady=(16, 4))
        self.field = t.entry(self.body, self.name, width=380)
        self.field.pack(fill="x")
        self.template = ctk.StringVar(value=TEMPLATES["native"][0])
        if templates:
            t.label(self.body, "Starting configuration", color=t.MUTED).pack(fill="x", pady=(14, 4))
            t.menu(self.body, [text for text, _ in TEMPLATES.values()], self.template).pack(fill="x")
            self.text("'This computer' keeps your real browser values and is the most compatible. "
                      "The others are for testing how websites react to another environment.")
        self.footer(("Cancel", self.destroy, "normal"), (action, self.submit, "primary"))
        self.bind("<Return>", lambda _e: self.submit())
        self.after(150, self.field.focus_set)

    def submit(self) -> None:
        name = self.name.get().strip()
        if not name:
            self.field.configure(border_color=t.STATUS["RED"])
            return
        template = next(k for k, (text, _) in TEMPLATES.items() if text == self.template.get())
        self.finish((name, template) if self.templates else name)


class TextDialog(Dialog):
    def __init__(self, parent, title, content, note=""):
        super().__init__(parent, title, 760)
        if note:
            self.text(note)
        box = ctk.CTkTextbox(self.body, width=720, height=440, fg_color=t.BLACK, text_color=t.TEXT,
                             font=ctk.CTkFont(family="Courier New", size=12), wrap="word")
        box.pack(fill="both", expand=True, pady=(14, 0))
        box.insert("1.0", content)
        box.configure(state="disabled")
        self.footer(("Close", self.destroy, "primary"))


class ProfileEditor(Dialog):
    """Edits a copy and returns it once it validates."""

    def __init__(self, parent, profile: Profile, running: bool):
        super().__init__(parent, "Edit profile settings", 640)
        self.profile = copy.deepcopy(profile)
        ident = self.profile.identity
        note = "Values left at 'System default' are not changed. " \
               "Only what pages can read is configured, not the real hardware."
        self.text(note + ("\nThe browser is running: changes apply the next time it starts." if running else ""))
        form = ctk.CTkFrame(self.body, fg_color="transparent")
        form.pack(fill="x", pady=(12, 0))
        form.grid_columnconfigure((0, 1), weight=1, uniform="form")

        def text_of(value):
            return SYSTEM if value is None else f"{value:g}" if isinstance(value, float) else str(value)

        self.vars = {
            "name": ctk.StringVar(value=self.profile.name),
            "os": ctk.StringVar(value=OS_LABELS.get(ident.os, ident.os)),
            "locale": ctk.StringVar(value=text_of(ident.locale)),
            "timezone": ctk.StringVar(value=text_of(ident.timezone)),
            "screen": ctk.StringVar(value=SYSTEM if ident.screen_width is None
                                    else f"{ident.screen_width}x{ident.screen_height}"),
            "scale": ctk.StringVar(value=text_of(None if ident.device_scale_factor is None
                                                 else float(ident.device_scale_factor))),
            "cores": ctk.StringVar(value=text_of(ident.hardware_concurrency)),
            "memory": ctk.StringVar(value=text_of(ident.device_memory)),
            "webgl": ctk.StringVar(value=WEBGL_LABELS.get(ident.webgl, ident.webgl)),
            "webrtc": ctk.StringVar(value=WEBRTC_POLICIES.get(self.profile.webrtc_policy,
                                                              self.profile.webrtc_policy)),
            "user_agent": ctk.StringVar(value=ident.user_agent or ""),
        }
        v = self.vars
        self.menus = {}
        rows = [
            ("Name", lambda p: t.entry(p, v["name"])),
            ("Operating system shown to websites", lambda p: t.menu(p, list(OS_LABELS.values()), v["os"])),
            ("Language and region", lambda p: t.combo(p, [SYSTEM, *sorted(LOCALES)], v["locale"])),
            ("Timezone (IANA name)", lambda p: t.combo(p, COMMON_TIMEZONES, v["timezone"])),
            ("Screen resolution", lambda p: self._menu(p, "screen")),
            ("Display scale", lambda p: self._menu(p, "scale")),
            ("CPU threads", lambda p: self._menu(p, "cores")),
            ("Device memory (GB)", lambda p: t.menu(p, [SYSTEM, *map(str, MEMORY_SIZES)], v["memory"])),
            ("WebGL graphics", lambda p: t.menu(p, list(WEBGL_LABELS.values()), v["webgl"])),
            ("WebRTC privacy", lambda p: t.menu(p, list(WEBRTC_POLICIES.values()), v["webrtc"],
                                                dynamic_resizing=False)),
        ]
        for index, (title, build) in enumerate(rows):
            cell = ctk.CTkFrame(form, fg_color="transparent")
            cell.grid(row=index // 2, column=index % 2, sticky="ew", pady=5,
                      padx=(0, 10) if index % 2 == 0 else (10, 0))
            t.label(cell, title, size=12, color=t.MUTED).pack(fill="x")
            build(cell).pack(fill="x")
        cell = ctk.CTkFrame(form, fg_color="transparent")
        cell.grid(row=len(rows) // 2, column=0, columnspan=2, sticky="ew", pady=5)
        t.label(cell, "User-Agent (empty = automatic, follows browser updates)", size=12,
                color=t.MUTED).pack(fill="x")
        t.entry(cell, v["user_agent"]).pack(fill="x")

        self.issues = self.text("")
        self.footer(("Cancel", self.destroy, "normal"), ("Save", self.submit, "primary"))
        self._refresh_choices()
        for variable in self.vars.values():
            variable.trace_add("write", lambda *_: self._changed())
        self._changed()

    def _menu(self, parent, key):
        self.menus[key] = t.menu(parent, [SYSTEM], self.vars[key])
        return self.menus[key]

    def _refresh_choices(self) -> None:
        ident = copy.copy(self.profile.identity)
        ident.os = key_of(OS_LABELS, self.vars["os"].get())
        name = effective_os(ident)
        mac = name == "macos"
        self.menus["screen"].configure(values=[SYSTEM, *(f"{w}x{h}" for w, h in resolutions_for(name))])
        self.menus["scale"].configure(values=[SYSTEM, *(("1", "2") if mac else
                                                        ("1", "1.25", "1.5", "1.75", "2", "2.5", "3"))])
        self.menus["cores"].configure(values=[SYSTEM, *map(str, MAC_CPU_COUNTS if mac else CPU_COUNTS)])

    def _changed(self) -> None:
        self._refresh_choices()
        issues = validate_profile(self._collect())
        errors = errors_only(issues)
        self.issues.configure(
            text="\n".join(f"{'Fix' if i.level == 'error' else 'Note'} - {i}" for i in (errors or issues)),
            text_color=t.STATUS["RED" if errors else "YELLOW"])

    def _collect(self) -> Profile:
        value = {k: var.get().strip() for k, var in self.vars.items()}
        value = {k: None if text in (SYSTEM, "") else text for k, text in value.items()}
        profile, ident = self.profile, self.profile.identity
        profile.name = value["name"] or ""
        profile.webrtc_policy = key_of(WEBRTC_POLICIES, value["webrtc"])
        ident.os, ident.webgl = key_of(OS_LABELS, value["os"]), key_of(WEBGL_LABELS, value["webgl"])
        if value["locale"] != ident.locale:
            # A hand-made language list survives as long as the locale is unchanged.
            ident.languages = languages_for_locale(value["locale"]) if value["locale"] else None
        ident.locale, ident.timezone = value["locale"], value["timezone"]
        ident.screen_width = ident.screen_height = None
        if value["screen"]:
            ident.screen_width, ident.screen_height = map(int, value["screen"].split("x"))
        ident.device_scale_factor = float(value["scale"]) if value["scale"] else None
        ident.hardware_concurrency = int(value["cores"]) if value["cores"] else None
        ident.device_memory = int(value["memory"]) if value["memory"] else None
        ident.user_agent = value["user_agent"]
        ident.platform = None  # always derived from the operating system
        return profile

    def submit(self) -> None:
        profile = self._collect()
        if not errors_only(validate_profile(profile)):
            self.finish(profile)
