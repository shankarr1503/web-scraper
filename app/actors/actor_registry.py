"""
Central Actor registry — manages lifecycle and threading.
Mirrors Apify's platform-level actor management.
"""
from __future__ import annotations

import concurrent.futures
from typing import Dict, List, Optional

from app.core.event_bus import bus, ACTOR_STARTED, ACTOR_PROGRESS, ACTOR_COMPLETED, ACTOR_FAILED, ACTOR_CANCELLED
from app.core.app_state import state
from .base_actor import BaseActor, ActorStatus


class ActorRegistry:
    """Singleton — submit() actors, get status, cancel them."""

    _instance: "ActorRegistry | None" = None

    def __new__(cls) -> "ActorRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._pool    = concurrent.futures.ThreadPoolExecutor(max_workers=4)
            cls._instance._actors: Dict[str, BaseActor] = {}
        return cls._instance

    # ── Submit ────────────────────────────────────────────────────────────

    def submit(self, actor: BaseActor) -> str:
        """Start an actor in the thread pool. Returns actor_id."""
        actor._progress_cb = self._on_progress

        self._actors[actor.actor_id] = actor
        state.add_actor(actor.actor_id, actor)

        bus.publish(ACTOR_STARTED, {
            "actor_id": actor.actor_id,
            "name":     actor.name,
        })

        future = self._pool.submit(actor._execute)
        future.add_done_callback(lambda f: self._on_done(actor, f))
        return actor.actor_id

    # ── Query ─────────────────────────────────────────────────────────────

    def get_actor(self, actor_id: str) -> Optional[BaseActor]:
        return self._actors.get(actor_id)

    def get_status(self, actor_id: str) -> Optional[ActorStatus]:
        actor = self._actors.get(actor_id)
        return actor.status if actor else None

    def get_all_running(self) -> List[BaseActor]:
        return [a for a in self._actors.values() if a.status == ActorStatus.RUNNING]

    # ── Cancel ────────────────────────────────────────────────────────────

    def cancel(self, actor_id: str) -> None:
        actor = self._actors.get(actor_id)
        if actor:
            actor.cancel()
            state.remove_actor(actor_id)
            bus.publish(ACTOR_CANCELLED, {"actor_id": actor_id, "name": actor.name})

    def cancel_all(self) -> None:
        for actor_id in list(self._actors.keys()):
            self.cancel(actor_id)

    # ── Callbacks ─────────────────────────────────────────────────────────

    def _on_progress(self, actor: BaseActor, message: str) -> None:
        bus.publish(ACTOR_PROGRESS, {
            "actor_id": actor.actor_id,
            "name":     actor.name,
            "progress": actor.progress,
            "message":  message,
        })

    def _on_done(self, actor: BaseActor, future: concurrent.futures.Future) -> None:
        state.remove_actor(actor.actor_id)
        if actor.is_cancelled:
            return
        exc = future.exception()
        if exc:
            bus.publish(ACTOR_FAILED, {
                "actor_id": actor.actor_id,
                "name":     actor.name,
                "error":    str(exc),
            })
        else:
            bus.publish(ACTOR_COMPLETED, {
                "actor_id": actor.actor_id,
                "name":     actor.name,
                "result":   actor.result,
            })

    def shutdown(self) -> None:
        self.cancel_all()
        self._pool.shutdown(wait=False)


# Module-level singleton
registry = ActorRegistry()
