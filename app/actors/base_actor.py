"""
Abstract base class for all Actors (Apify-inspired pattern).

Every long-running operation (scrape, AI generate, grammar check, export)
is wrapped in an Actor. Actors run in background threads via ActorRegistry.
"""
from __future__ import annotations

import threading
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class ActorStatus(Enum):
    PENDING   = "pending"
    RUNNING   = "running"
    PAUSED    = "paused"
    COMPLETED = "completed"
    FAILED    = "failed"
    CANCELLED = "cancelled"


class BaseActor(ABC):
    """
    Base class for all Actors.

    Subclasses must implement `run()`. They should:
    1. Periodically check `self._cancel_event.is_set()` and return if cancelled.
    2. Update `self.progress` (0.0 → 1.0) and call `self._report_progress()`.
    3. Store the final result in `self.result`.
    """

    def __init__(self, name: str = "") -> None:
        self.actor_id      = str(uuid.uuid4())[:8]
        self.name          = name or self.__class__.__name__
        self.status        = ActorStatus.PENDING
        self.progress      = 0.0
        self.result: Any   = None
        self.error: Optional[Exception] = None
        self._cancel_event = threading.Event()
        self._progress_cb  = None   # set by ActorRegistry

    # ── Contract ──────────────────────────────────────────────────────────

    @abstractmethod
    def run(self) -> None:
        """Implement the actual work here."""

    # ── Control ───────────────────────────────────────────────────────────

    def cancel(self) -> None:
        self._cancel_event.set()
        self.status = ActorStatus.CANCELLED

    @property
    def is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def get_result(self) -> Any:
        if self.status != ActorStatus.COMPLETED:
            raise RuntimeError(f"Actor {self.actor_id} has not completed (status={self.status}).")
        return self.result

    # ── Internal helpers ──────────────────────────────────────────────────

    def _report_progress(self, progress: float, message: str = "") -> None:
        self.progress = min(1.0, max(0.0, progress))
        if self._progress_cb:
            self._progress_cb(self, message)

    def _execute(self) -> None:
        """Called by ActorRegistry in the thread pool."""
        self.status = ActorStatus.RUNNING
        try:
            self.run()
            if not self.is_cancelled:
                self.status = ActorStatus.COMPLETED
                self.progress = 1.0
        except Exception as exc:
            self.error  = exc
            self.status = ActorStatus.FAILED
            raise
