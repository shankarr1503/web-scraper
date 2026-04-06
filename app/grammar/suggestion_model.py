"""
Core data model for grammar issues and suggestions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class GrammarIssue:
    """A single detected writing issue."""
    start:       int                # character offset in original text
    end:         int                # exclusive end offset
    severity:    str                # "error" | "warning" | "suggestion"
    category:    str                # e.g. "grammar", "style", "spelling", "domain"
    message:     str                # human-readable description
    suggestions: List[str] = field(default_factory=list)  # replacement options
    rule_id:     str        = ""

    @property
    def span_text(self) -> str:
        return f"[{self.start}:{self.end}]"
