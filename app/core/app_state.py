"""
Global application state singleton.
Holds the open project reference, active domain, and unsaved-changes flag.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class AppState:
    """All mutable runtime state lives here so views share a single truth."""

    current_project: Optional[Any] = None   # CourseProject | BookProject | None
    active_domain:   str           = "computer_science"
    dirty:           bool          = False
    running_actors:  dict          = field(default_factory=dict)  # actor_id -> BaseActor
    research_result: Optional[Any] = None   # last SynthesizedResearch, passed to course/book actors
    _lock: threading.Lock          = field(default_factory=threading.Lock, repr=False)

    # ── helpers ───────────────────────────────────────────────────────────

    def mark_dirty(self) -> None:
        with self._lock:
            self.dirty = True

    def mark_clean(self) -> None:
        with self._lock:
            self.dirty = False

    def add_actor(self, actor_id: str, actor: Any) -> None:
        with self._lock:
            self.running_actors[actor_id] = actor

    def remove_actor(self, actor_id: str) -> None:
        with self._lock:
            self.running_actors.pop(actor_id, None)

    def has_running_actors(self) -> bool:
        with self._lock:
            return bool(self.running_actors)


# Module-level singleton
state = AppState()
