"""
Orchestrates all grammar checkers into a single pipeline.
Optionally integrates LanguageTool for deeper grammar checking.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from .suggestion_model   import GrammarIssue
from .rule_checker       import RuleChecker
from .style_checker      import StyleChecker, StyleChecker as _SC
from .domain_terminology import DomainTerminologyChecker


class GrammarEngine:
    """
    Grammarly-style writing quality engine.

    Usage:
        engine = GrammarEngine()
        issues = engine.check(text, domain="pmp")
        metrics = engine.get_metrics(text)
    """

    def __init__(self, use_language_tool: bool = True) -> None:
        self._rule_checker   = RuleChecker()
        self._style_checker  = StyleChecker()
        self._domain_checker = DomainTerminologyChecker()
        self._lt             = None
        if use_language_tool:
            self._init_lt()

    # ── LanguageTool init (optional) ──────────────────────────────────────

    def _init_lt(self) -> None:
        try:
            import language_tool_python  # type: ignore
            self._lt = language_tool_python.LanguageTool("en-US")
        except Exception:
            pass  # LT not available – rule-based checks still work

    @property
    def language_tool_available(self) -> bool:
        return self._lt is not None

    # ── Main check ────────────────────────────────────────────────────────

    def check(
        self,
        text:           str,
        domain:         str = "general",
        audience_level: str = "professional",
    ) -> List[GrammarIssue]:
        if not text.strip():
            return []

        issues: List[GrammarIssue] = []
        issues.extend(self._rule_checker.check(text))
        issues.extend(self._style_checker.check(text, audience_level))
        issues.extend(self._domain_checker.check(text, domain))
        if self._lt:
            issues.extend(self._lt_check(text))

        return self._deduplicate(issues)

    def check_incremental(
        self,
        text:         str,
        changed_span: Tuple[int, int],
        domain:       str = "general",
    ) -> List[GrammarIssue]:
        """
        Re-check only sentences overlapping `changed_span`.
        Returns full updated issue list.
        """
        start, end   = changed_span
        # expand to sentence boundaries
        sent_start   = max(0, text.rfind('.', 0, start) + 1)
        sent_end     = text.find('.', end)
        sent_end     = sent_end + 1 if sent_end != -1 else len(text)
        snippet      = text[sent_start:sent_end]
        snippet_issues = self.check(snippet, domain)
        # adjust offsets back to full text
        for issue in snippet_issues:
            issue.start += sent_start
            issue.end   += sent_start
        return snippet_issues

    # ── Metrics ───────────────────────────────────────────────────────────

    def get_metrics(self, text: str) -> dict:
        return _SC.get_metrics(text)

    def get_summary(self, issues: List[GrammarIssue]) -> dict:
        return {
            "total":       len(issues),
            "errors":      sum(1 for i in issues if i.severity == "error"),
            "warnings":    sum(1 for i in issues if i.severity == "warning"),
            "suggestions": sum(1 for i in issues if i.severity == "suggestion"),
            "by_category": {
                cat: sum(1 for i in issues if i.category == cat)
                for cat in {"grammar", "style", "spelling", "domain", "readability"}
            },
        }

    # ── LanguageTool integration ──────────────────────────────────────────

    def _lt_check(self, text: str) -> List[GrammarIssue]:
        issues = []
        try:
            matches = self._lt.check(text)
            for m in matches:
                issues.append(GrammarIssue(
                    start=m.offset,
                    end=m.offset + m.errorLength,
                    severity=self._lt_severity(m.ruleIssueType),
                    category="grammar",
                    message=m.message,
                    suggestions=list(m.replacements[:3]),
                    rule_id=f"LT_{m.ruleId}",
                ))
        except Exception:
            pass
        return issues

    @staticmethod
    def _lt_severity(issue_type: str) -> str:
        if issue_type in ("misspelling", "typographical"):
            return "error"
        if issue_type == "grammar":
            return "warning"
        return "suggestion"

    # ── Deduplication ─────────────────────────────────────────────────────

    @staticmethod
    def _deduplicate(issues: List[GrammarIssue]) -> List[GrammarIssue]:
        """Remove issues whose spans are fully contained in a higher-severity issue."""
        severity_rank = {"error": 3, "warning": 2, "suggestion": 1}
        sorted_issues = sorted(issues, key=lambda i: -severity_rank.get(i.severity, 0))
        kept: List[GrammarIssue] = []
        dominated_spans: set = set()
        for issue in sorted_issues:
            span = (issue.start, issue.end)
            if span not in dominated_spans:
                kept.append(issue)
                dominated_spans.add(span)
        return sorted(kept, key=lambda i: i.start)
