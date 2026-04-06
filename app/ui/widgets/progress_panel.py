"""
Actor progress panel — shows running background jobs with cancel buttons.
Subscribes to EventBus actor events and updates on the main thread.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.event_bus import bus, ACTOR_STARTED, ACTOR_PROGRESS, ACTOR_COMPLETED, ACTOR_FAILED, ACTOR_CANCELLED
from app.actors.actor_registry import registry


class ActorRow(ctk.CTkFrame):
    def __init__(self, parent, actor_id: str, name: str, **kwargs) -> None:
        super().__init__(parent, corner_radius=6, **kwargs)
        self.actor_id = actor_id

        self._name_lbl = ctk.CTkLabel(self, text=name, font=FONTS["body_sm"], anchor="w")
        self._name_lbl.pack(side="top", fill="x", padx=8, pady=(6,2))

        self._bar = ctk.CTkProgressBar(self, height=6)
        self._bar.set(0)
        self._bar.pack(fill="x", padx=8, pady=(0,2))

        self._status_lbl = ctk.CTkLabel(self, text="Starting…", font=FONTS["body_sm"],
                                         text_color="gray60", anchor="w")
        self._status_lbl.pack(side="left", fill="x", expand=True, padx=8, pady=(0,4))

        self._cancel_btn = ctk.CTkButton(
            self, text="✕", width=26, height=20, font=FONTS["badge"],
            fg_color="#EF4444", hover_color="#B91C1C",
            command=lambda: registry.cancel(self.actor_id),
        )
        self._cancel_btn.pack(side="right", padx=8, pady=(0,4))

    def update_progress(self, progress: float, message: str) -> None:
        self._bar.set(progress)
        self._status_lbl.configure(text=message or f"{int(progress*100)}%")

    def mark_done(self, success: bool) -> None:
        self._bar.set(1.0)
        color = "#22C55E" if success else "#EF4444"
        text  = "Done ✓" if success else "Failed ✗"
        self._status_lbl.configure(text=text, text_color=color)
        self._cancel_btn.configure(state="disabled")


class ProgressPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, **kwargs) -> None:
        super().__init__(parent, label_text="  Running Jobs", **kwargs)
        self._rows: dict[str, ActorRow] = {}
        self._app_root = None

        bus.subscribe(ACTOR_STARTED,   self._on_started)
        bus.subscribe(ACTOR_PROGRESS,  self._on_progress)
        bus.subscribe(ACTOR_COMPLETED, self._on_completed)
        bus.subscribe(ACTOR_FAILED,    self._on_failed)
        bus.subscribe(ACTOR_CANCELLED, self._on_cancelled)

        self._empty_lbl = ctk.CTkLabel(self, text="No active jobs", font=FONTS["body_sm"],
                                        text_color="gray50")
        self._empty_lbl.pack(pady=20)

    def bind_app_root(self, root) -> None:
        self._app_root = root

    def _schedule(self, fn, *args) -> None:
        if self._app_root:
            self._app_root.after(0, fn, *args)

    # ── EventBus handlers (called from background threads) ────────────────

    def _on_started(self, data: dict) -> None:
        self._schedule(self._add_row, data["actor_id"], data["name"])

    def _on_progress(self, data: dict) -> None:
        self._schedule(self._update_row, data["actor_id"], data["progress"], data.get("message",""))

    def _on_completed(self, data: dict) -> None:
        self._schedule(self._finish_row, data["actor_id"], True)

    def _on_failed(self, data: dict) -> None:
        self._schedule(self._finish_row, data["actor_id"], False)

    def _on_cancelled(self, data: dict) -> None:
        self._schedule(self._remove_row, data["actor_id"])

    # ── UI mutations (called on main thread) ──────────────────────────────

    def _add_row(self, actor_id: str, name: str) -> None:
        self._empty_lbl.pack_forget()
        row = ActorRow(self, actor_id=actor_id, name=name)
        row.pack(fill="x", padx=4, pady=4)
        self._rows[actor_id] = row

    def _update_row(self, actor_id: str, progress: float, message: str) -> None:
        if actor_id in self._rows:
            self._rows[actor_id].update_progress(progress, message)

    def _finish_row(self, actor_id: str, success: bool) -> None:
        if actor_id in self._rows:
            self._rows[actor_id].mark_done(success)
            # Remove after 3 s
            if self._app_root:
                self._app_root.after(3000, lambda: self._remove_row(actor_id))

    def _remove_row(self, actor_id: str) -> None:
        if actor_id in self._rows:
            self._rows.pop(actor_id).destroy()
        if not self._rows:
            self._empty_lbl.pack(pady=20)
