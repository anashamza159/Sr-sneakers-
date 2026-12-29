"""Colours and small widget helpers shared by all screens."""

from __future__ import annotations

import customtkinter as ctk

BLACK = "#0d0d0f"
PANEL = "#141416"
CARD = "#1c1c20"
RAISED = "#2a2a30"
BORDER = "#34343b"
TEXT = "#eceae5"
MUTED = "#a8a49c"
GOLD = "#dba842"
GOLD_HOVER = "#c29232"
DANGER = "#a63d3b"
DANGER_HOVER = "#8a302e"
STATUS = {"GREEN": "#5cc98a", "YELLOW": "#e8c04f", "RED": "#ef6f6c"}

_STYLES = {
    "primary": dict(fg_color=GOLD, hover_color=GOLD_HOVER, text_color="#17130a",
                    text_color_disabled="#5c5238"),
    "normal": dict(fg_color=RAISED, hover_color=BORDER, text_color=TEXT, text_color_disabled="#6d6a64"),
    "danger": dict(fg_color=DANGER, hover_color=DANGER_HOVER, text_color="#ffffff",
                   text_color_disabled="#c9a3a2"),
}


SCROLL = dict(fg_color="transparent", scrollbar_button_color=BORDER,
              scrollbar_button_hover_color=MUTED)


def button(parent, text, command, style="normal", **options) -> ctk.CTkButton:
    return ctk.CTkButton(parent, text=text, command=command,
                         **{"height": 36, "corner_radius": 9, **_STYLES[style], **options})


def card(parent, **options) -> ctk.CTkFrame:
    return ctk.CTkFrame(parent, **{"fg_color": CARD, "corner_radius": 14, "border_width": 1,
                                   "border_color": BORDER, **options})


def label(parent, text="", size=13, color=TEXT, bold=False, **options) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=text, text_color=color, **{
        "font": ctk.CTkFont(size=size, weight="bold" if bold else "normal"),
        "anchor": "w", "justify": "left", **options})


def menu(parent, values, variable, **options) -> ctk.CTkOptionMenu:
    return ctk.CTkOptionMenu(parent, values=values, variable=variable, **{
        "fg_color": RAISED, "button_color": BORDER, "button_hover_color": GOLD_HOVER,
        "text_color": TEXT, "dropdown_fg_color": CARD, "dropdown_text_color": TEXT,
        "dropdown_hover_color": BORDER, "corner_radius": 8, "height": 34, **options})


def combo(parent, values, variable, **options) -> ctk.CTkComboBox:
    return ctk.CTkComboBox(parent, values=values, variable=variable, **{
        "fg_color": RAISED, "border_color": BORDER, "button_color": BORDER, "text_color": TEXT,
        "dropdown_fg_color": CARD, "dropdown_text_color": TEXT, "dropdown_hover_color": BORDER,
        "corner_radius": 8, "height": 34, **options})


def entry(parent, variable=None, **options) -> ctk.CTkEntry:
    return ctk.CTkEntry(parent, textvariable=variable, **{
        "fg_color": RAISED, "border_color": BORDER, "text_color": TEXT, "corner_radius": 8,
        "height": 34, **options})


def switch(parent, text, variable) -> ctk.CTkSwitch:
    return ctk.CTkSwitch(parent, text=text, variable=variable, progress_color=GOLD,
                         fg_color=BORDER, button_color=TEXT, text_color=TEXT)
