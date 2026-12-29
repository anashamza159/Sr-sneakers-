"""Profile manager screen: one card per profile."""

from __future__ import annotations

import customtkinter as ctk

from core.identity_config import OS_INFO, Profile, effective_os

from . import theme as t

CARD_WIDTH = 330


def describe(profile: Profile) -> str:
    ident = profile.identity
    os_text = "This computer" if ident.os == "native" else OS_INFO[effective_os(ident)].label
    screen = f"{ident.screen_width}x{ident.screen_height}" if ident.screen_width else "real screen"
    return (f"{os_text}  |  {screen}\n{ident.locale or 'System language'}  |  "
            f"{ident.timezone or 'System timezone'}")


class ProfileView(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.columns = 0
        self.cards: list[ctk.CTkFrame] = []
        self.shown = None
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=28, pady=(26, 12))
        t.label(head, "Profiles", size=24, bold=True).pack(side="left")
        t.button(head, "New profile", app.create_profile, "primary").pack(side="right")
        t.button(head, "Import", app.import_profile, width=90).pack(side="right", padx=10)
        self.area = ctk.CTkScrollableFrame(self, **t.SCROLL)
        self.area.pack(fill="both", expand=True, padx=(18, 8), pady=(0, 12))
        self.bind("<Configure>", lambda event: self._arrange(event.width))

    def refresh(self, profiles: list[Profile]) -> None:
        status = self.app.service.status
        state = (repr(profiles), self.app.service.active_id, status.running, status.profile_id,
                 self.app.busy)
        if state == self.shown:
            return
        self.shown = state
        for old in self.cards:
            old.destroy()
        self.cards = [self._card(p) for p in profiles]
        self.columns = 0
        self._arrange(self.winfo_width())

    def _arrange(self, width: int) -> None:
        scaling = ctk.ScalingTracker.get_widget_scaling(self)
        columns = max(1, int(width / scaling - 40) // CARD_WIDTH)
        if columns == self.columns:
            return
        for index in range(max(columns, self.columns)):
            self.area.grid_columnconfigure(index, weight=1 if index < columns else 0,
                                           uniform="cards" if index < columns else "")
        self.columns = columns
        for index, widget in enumerate(self.cards):
            widget.grid(row=index // columns, column=index % columns, sticky="nsew", padx=10, pady=10)

    def _card(self, profile: Profile) -> ctk.CTkFrame:
        app, service = self.app, self.app.service
        active = profile.id == service.active_id
        in_use = service.status.running and service.status.profile_id == profile.id
        damaged = profile.status == "corrupted"
        frame = t.card(self.area, border_color=t.GOLD if active else t.BORDER)
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=18, pady=16)
        t.label(inner, profile.name, size=16, bold=True, wraplength=270).pack(fill="x")
        state, color = ("Damaged configuration", t.STATUS["RED"]) if damaged else \
            ("Browser running", t.STATUS["GREEN"]) if in_use else \
            ("In use by another window", t.STATUS["YELLOW"]) if profile.status == "running" else \
            ("Selected", t.GOLD) if active else \
            ("Recovered after a crash", t.STATUS["YELLOW"]) if profile.status == "crashed" else \
            ("Ready", t.MUTED)
        t.label(inner, state, size=12, color=color).pack(fill="x")
        if not damaged:
            used = (profile.last_used_at or "never")[:16].replace("T", " ")
            t.label(inner, f"{describe(profile)}\nLast used: {used}", size=12,
                    color=t.MUTED).pack(fill="x", pady=(8, 10))

        enabled = "disabled" if app.busy else "normal"
        if not damaged:
            main = ctk.CTkFrame(inner, fg_color="transparent")
            main.pack(fill="x")
            if in_use:
                action = ("Close browser", app.close_browser, "normal")
            elif active and not service.status.running:
                action = ("Launch", app.launch, "primary")
            else:
                action = ("Switch to", lambda: app.switch_profile(profile.id), "primary")
            t.button(main, *action, state=enabled, width=120).pack(side="left", expand=True, fill="x")
            t.button(main, "Edit", lambda: app.edit_profile(profile.id), state=enabled,
                     width=80).pack(side="left", padx=(8, 0))
        more = ctk.CTkFrame(inner, fg_color="transparent")
        more.pack(fill="x", pady=(8, 0))
        small = dict(height=28, width=64, state=enabled, fg_color="transparent")
        actions = [] if damaged else [("Duplicate", lambda: app.duplicate_profile(profile.id)),
                                      ("Export", lambda: app.export_profile(profile.id)),
                                      ("Reset", lambda: app.reset_profile(profile))]
        actions.append(("Delete", lambda: app.delete_profile(profile)))
        for text, command in actions:
            color = t.STATUS["RED"] if text == "Delete" else t.MUTED
            t.button(more, text, command, **{**small, "text_color": color}).pack(side="left", padx=(0, 4))
        return frame
