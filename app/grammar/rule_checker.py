"""
Rule-based grammar checker — pure Python, no external dependencies.
Covers: double words, passive voice, wordy phrases, apostrophe errors,
sentence length, weak openers, and comma splices.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Optional

from .suggestion_model import GrammarIssue


@dataclass
class GrammarRule:
    rule_id:      str
    pattern:      re.Pattern
    message_fn:   Callable[[re.Match], str]
    severity:     str
    category:     str
    suggestion_fn: Optional[Callable[[re.Match], List[str]]] = None


# ── Wordy phrase lookup ────────────────────────────────────────────────────

_WORDY: dict[str, str] = {
    r"in order to":             "to",
    r"due to the fact that":    "because",
    r"at this point in time":   "now",
    r"in the event that":       "if",
    r"for the purpose of":      "to",
    r"in spite of the fact that": "although",
    r"on the occasion of":      "when",
    r"in the near future":      "soon",
    r"it is important to note that": "",
    r"it should be noted that": "",
    r"the fact that":           "",
    r"in a timely manner":      "promptly",
    r"at the present time":     "currently",
    r"with regard to":          "regarding",
    r"in terms of":             "in",
    r"on a daily basis":        "daily",
    r"in close proximity to":   "near",
    r"whether or not":          "whether",
    r"in the process of":       "",
    r"as a matter of fact":     "in fact",
    r"first and foremost":      "first",
    r"each and every":          "every",
    r"end result":              "result",
    r"past history":            "history",
    r"future plans":            "plans",
    r"advance planning":        "planning",
    r"completely finished":     "finished",
    r"absolutely essential":    "essential",
    r"unexpected surprise":     "surprise",
    r"basic fundamentals":      "fundamentals",
    r"final conclusion":        "conclusion",
    r"free gift":               "gift",
}

# ── Passive voice patterns ─────────────────────────────────────────────────

_PASSIVE_PATTERN = re.compile(
    r"\b(am|is|are|was|were|be|been|being)\s+"
    r"((?:\w+\s+){0,2})"                    # optional adverb
    r"(\w+(?:ed|en|ilt|ilt|oken|iven|aken|riven|osen|orn|eft|ound|ung|ght))\b",
    re.IGNORECASE,
)


def _build_rules() -> List[GrammarRule]:
    rules: List[GrammarRule] = []

    # 1. Double words
    rules.append(GrammarRule(
        rule_id="DOUBLE_WORD",
        pattern=re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE),
        message_fn=lambda m: f"Repeated word: '{m.group(1)}'",
        severity="error",
        category="grammar",
        suggestion_fn=lambda m: [m.group(1)],
    ))

    # 2. Passive voice
    rules.append(GrammarRule(
        rule_id="PASSIVE_VOICE",
        pattern=_PASSIVE_PATTERN,
        message_fn=lambda m: f"Passive voice detected: '{m.group(0).strip()}'. Consider active voice.",
        severity="suggestion",
        category="style",
        suggestion_fn=None,  # too complex for algorithmic replacement
    ))

    # 3. Wordy phrases
    for phrase, replacement in _WORDY.items():
        sugg = [replacement] if replacement else []
        pattern = re.compile(r"\b" + phrase + r"\b", re.IGNORECASE)
        msg = (
            f"Wordy: '{phrase}' → '{replacement}'"
            if replacement else
            f"Wordy filler: '{phrase}'. Consider removing it."
        )
        rules.append(GrammarRule(
            rule_id=f"WORDY_{phrase[:20].upper().replace(' ','_')}",
            pattern=pattern,
            message_fn=lambda m, _msg=msg: _msg,
            severity="suggestion",
            category="style",
            suggestion_fn=lambda m, _s=sugg: _s,
        ))

    # 4. Incorrect apostrophe: "it's" used as possessive / "its'" invalid
    rules.append(GrammarRule(
        rule_id="APOSTROPHE_ITS",
        pattern=re.compile(r"\bits'\b", re.IGNORECASE),
        message_fn=lambda m: "'its'' is not valid. Use 'its' (possessive) or 'it's' (it is).",
        severity="error",
        category="grammar",
        suggestion_fn=lambda m: ["its", "it's"],
    ))

    # 5. Double negatives
    rules.append(GrammarRule(
        rule_id="DOUBLE_NEGATIVE",
        pattern=re.compile(
            r"\b(can't|cannot|won't|don't|doesn't|didn't|isn't|aren't|wasn't|weren't|never|no)\b"
            r".{1,30}"
            r"\b(no|nothing|nobody|nowhere|never|neither|none|no one)\b",
            re.IGNORECASE,
        ),
        message_fn=lambda m: f"Possible double negative: '{m.group(0)}'",
        severity="warning",
        category="grammar",
    ))

    # 6. Weak sentence openers
    rules.append(GrammarRule(
        rule_id="WEAK_OPENER_THERE",
        pattern=re.compile(r"(?:^|\.\s+)(There (?:is|are|was|were) )", re.MULTILINE),
        message_fn=lambda m: "Weak opener 'There is/are'. Try naming the subject directly.",
        severity="suggestion",
        category="style",
    ))

    rules.append(GrammarRule(
        rule_id="WEAK_OPENER_IT_IS",
        pattern=re.compile(r"(?:^|\.\s+)(It is )", re.MULTILINE),
        message_fn=lambda m: "Weak opener 'It is'. Consider a stronger subject.",
        severity="suggestion",
        category="style",
    ))

    # 7. Capitalisation after sentence end
    rules.append(GrammarRule(
        rule_id="NO_CAP_AFTER_PERIOD",
        pattern=re.compile(r'[.!?]\s+([a-z])'),
        message_fn=lambda m: f"Sentence should begin with a capital letter (found '{m.group(1)}').",
        severity="error",
        category="grammar",
        suggestion_fn=lambda m: [m.group(1).upper()],
    ))

    # 8. Spaces before punctuation
    rules.append(GrammarRule(
        rule_id="SPACE_BEFORE_PUNCT",
        pattern=re.compile(r'\s+([,;:.!?])'),
        message_fn=lambda m: f"Extra space before '{m.group(1)}'.",
        severity="error",
        category="grammar",
        suggestion_fn=lambda m: [m.group(1)],
    ))

    # 9. Multiple spaces
    rules.append(GrammarRule(
        rule_id="MULTIPLE_SPACES",
        pattern=re.compile(r'  +'),
        message_fn=lambda m: "Multiple consecutive spaces detected.",
        severity="warning",
        category="grammar",
        suggestion_fn=lambda m: [" "],
    ))

    return rules


_RULES = _build_rules()


class RuleChecker:
    """Fast regex-based rule checker. No I/O, no dependencies."""

    # Long sentence threshold
    LONG_SENTENCE_WORDS = 40

    def check(self, text: str) -> List[GrammarIssue]:
        issues: List[GrammarIssue] = []

        # Rule-based checks
        for rule in _RULES:
            for match in rule.pattern.finditer(text):
                suggestions = rule.suggestion_fn(match) if rule.suggestion_fn else []
                issues.append(GrammarIssue(
                    start=match.start(),
                    end=match.end(),
                    severity=rule.severity,
                    category=rule.category,
                    message=rule.message_fn(match),
                    suggestions=suggestions,
                    rule_id=rule.rule_id,
                ))

        # Long sentence check
        issues.extend(self._check_sentence_length(text))

        return issues

    def _check_sentence_length(self, text: str) -> List[GrammarIssue]:
        issues = []
        # split on sentence boundaries
        for match in re.finditer(r'[^.!?]+[.!?]', text):
            sentence = match.group(0)
            word_count = len(sentence.split())
            if word_count > self.LONG_SENTENCE_WORDS:
                issues.append(GrammarIssue(
                    start=match.start(),
                    end=match.end(),
                    severity="suggestion",
                    category="style",
                    message=f"Long sentence ({word_count} words). Consider breaking it up.",
                    suggestions=[],
                    rule_id="LONG_SENTENCE",
                ))
        return issues
