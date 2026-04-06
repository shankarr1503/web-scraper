"""
Lightweight publish/subscribe event bus.

UI panels subscribe to events; background threads publish them.
All callbacks are delivered on whichever thread publishes the event –
use root.after(0, cb) inside callbacks that touch tkinter widgets.
"""
from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Callable, Dict, List


class EventBus:
    """Global event bus (singleton)."""

    _instance: "EventBus | None" = None
    _lock = threading.Lock()

    def __new__(cls) -> "EventBus":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._subscribers: Dict[str, List[Callable]] = defaultdict(list)
                cls._instance._sub_lock = threading.Lock()
        return cls._instance

    # ── subscribe / unsubscribe ────────────────────────────────────────────

    def subscribe(self, event: str, callback: Callable[[Any], None]) -> None:
        with self._sub_lock:
            if callback not in self._subscribers[event]:
                self._subscribers[event].append(callback)

    def unsubscribe(self, event: str, callback: Callable[[Any], None]) -> None:
        with self._sub_lock:
            try:
                self._subscribers[event].remove(callback)
            except ValueError:
                pass

    # ── publish ────────────────────────────────────────────────────────────

    def publish(self, event: str, data: Any = None) -> None:
        with self._sub_lock:
            handlers = list(self._subscribers.get(event, []))
        for handler in handlers:
            try:
                handler(data)
            except Exception as exc:  # noqa: BLE001
                print(f"[EventBus] Handler error for '{event}': {exc}")

    # ── convenience ───────────────────────────────────────────────────────

    def clear_all(self) -> None:
        with self._sub_lock:
            self._subscribers.clear()


# Module-level singleton
bus = EventBus()

# Known event names (centralised so IDEs can autocomplete)
ACTOR_STARTED    = "actor.started"
ACTOR_PROGRESS   = "actor.progress"
ACTOR_COMPLETED  = "actor.completed"
ACTOR_FAILED     = "actor.failed"
ACTOR_CANCELLED  = "actor.cancelled"
GRAMMAR_RESULT   = "grammar.result"
PROJECT_SAVED    = "project.saved"
PROJECT_LOADED   = "project.loaded"
CONTENT_READY    = "content.ready"
SETTINGS_CHANGED = "settings.changed"
NAVIGATE_TO      = "navigate.to"
ATOMS_UPDATED    = "knowledge.atoms_updated"
GRAPH_UPDATED    = "knowledge.graph_updated"
BOOK_READY       = "knowledge.book_ready"
QUALITY_CHECKED  = "knowledge.quality_checked"
