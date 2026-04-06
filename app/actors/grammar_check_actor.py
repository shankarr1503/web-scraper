"""
Grammar Check Actor — runs the full grammar engine in a background thread.
Designed to be submitted with a short debounce delay from the editor.
"""
from __future__ import annotations

from typing import List

import threading

from app.grammar.grammar_engine import GrammarEngine
from app.grammar.suggestion_model import GrammarIssue
from .base_actor import BaseActor

_engine: GrammarEngine | None = None
_engine_lock = threading.Lock()


def _get_engine() -> GrammarEngine:
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:  # double-checked locking
                _engine = GrammarEngine(use_language_tool=True)
    return _engine


class GrammarCheckActor(BaseActor):
    """
    result: list[GrammarIssue]
    """

    def __init__(self, text: str, domain: str = "general", audience: str = "professional") -> None:
        super().__init__(name="Grammar Check")
        self.text     = text
        self.domain   = domain
        self.audience = audience

    def run(self) -> None:
        self._report_progress(0.1, "Initialising grammar engine…")
        engine = _get_engine()
        self._report_progress(0.3, "Checking grammar and style…")
        issues: List[GrammarIssue] = engine.check(
            self.text, domain=self.domain, audience_level=self.audience
        )
        self._report_progress(0.9, f"Found {len(issues)} issues.")
        self.result = issues
