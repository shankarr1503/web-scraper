"""
Left navigation sidebar.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS, DOMAIN_COLORS
from app.core.event_bus import bus, PROJECT_SAVED, PROJECT_LOADED, NAVIGATE_TO
from app.core.app_state import state


_NAV_ITEMS = [
    ("📚", "Content Studio", "professor"),
    ("⚙️", "Settings",       "settings"),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn, **kwargs) -> None:
        kwargs.setdefault("width", 200)
        kwargs.setdefault("corner_radius", 0)
        super().__init__(parent, **kwargs)
        self._navigate = navigate_fn
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active: str = "home"
        self._build()

        bus.subscribe(PROJECT_SAVED, lambda _: self._update_project_label())
        bus.subscribe(PROJECT_LOADED, lambda _: self._update_project_label())

    def _build(self) -> None:
        # App title
        title = ctk.CTkLabel(self, text="Content\nStudio", font=FONTS["heading_lg"],
                             anchor="center")
        title.pack(pady=(20, 4), padx=10)

        divider = ctk.CTkFrame(self, height=1, fg_color="gray40")
        divider.pack(fill="x", padx=10, pady=(0, 10))

        # Nav buttons
        for icon, label, key in _NAV_ITEMS:
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}  {label}",
                anchor="w",
                height=38,
                corner_radius=8,
                font=FONTS["body"],
                fg_color="transparent",
                hover_color=("gray75", "gray25"),
                command=lambda k=key: self._on_nav(k),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._buttons[key] = btn

        # Bottom: version label
        self._project_label = ctk.CTkLabel(
            self, text="W3Schools · IIT · MIT\nDepth Engine", font=FONTS["body_sm"],
            text_color="gray55", wraplength=180, justify="center",
        )
        self._project_label.pack(side="bottom", pady=(0, 14), padx=8)

    def _on_nav(self, key: str) -> None:
        self._set_active(key)
        self._navigate(key)

    def _set_active(self, key: str) -> None:
        for k, btn in self._buttons.items():
            btn.configure(fg_color="transparent")
        if key in self._buttons:
            self._buttons[key].configure(fg_color=("gray80", "gray30"))
        self._active = key

    def _update_project_label(self) -> None:
        pass  # No project tracking in Content Studio mode

    def set_active_from_outside(self, key: str) -> None:
        self._set_active(key)
