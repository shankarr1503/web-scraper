"""
Style and readability checker.
Covers: clichés, hedge words, transition density, readability scoring.
"""
from __future__ import annotations

import re
from typing import List

from .suggestion_model import GrammarIssue


# ── Cliché list ────────────────────────────────────────────────────────────

_CLICHES = [
    "at the end of the day", "think outside the box", "paradigm shift",
    "low-hanging fruit", "move the needle", "circle back", "touch base",
    "take it to the next level", "game changer", "on the same page",
    "synergy", "value-added", "leverage", "bandwidth", "deep dive",
    "boil the ocean", "hit the ground running", "burning platform",
    "bleeding edge", "best of breed", "mission critical", "drill down",
    "peel back the onion", "move the goalposts", "par for the course",
    "reinventing the wheel", "elephant in the room", "herding cats",
    "drinking the kool-aid", "drinking from a firehose",
]

_CLICHE_PATTERNS = [(re.compile(r'\b' + re.escape(c) + r'\b', re.IGNORECASE), c) for c in _CLICHES]

# ── Hedge word list ────────────────────────────────────────────────────────

_HEDGE_WORDS = [
    "perhaps", "maybe", "somewhat", "rather", "quite", "fairly", "pretty",
    "sort of", "kind of", "a bit", "slightly", "in some ways",
    "it could be argued", "one might say", "arguably",
]

_HEDGE_PATTERNS = [(re.compile(r'\b' + re.escape(h) + r'\b', re.IGNORECASE), h) for h in _HEDGE_WORDS]

# ── Transition words ───────────────────────────────────────────────────────

_TRANSITIONS = [
    "however", "therefore", "furthermore", "moreover", "consequently",
    "in addition", "in contrast", "on the other hand", "as a result",
    "for example", "for instance", "similarly", "in summary",
    "in conclusion", "first", "second", "third", "finally", "next",
    "subsequently", "meanwhile", "nevertheless", "although", "since",
    "because", "thus", "hence", "accordingly",
]

_TRANSITION_RE = re.compile(
    r'\b(' + '|'.join(re.escape(t) for t in _TRANSITIONS) + r')\b',
    re.IGNORECASE,
)


def _flesch_reading_ease(text: str) -> float:
    """Flesch Reading Ease score (higher = easier, 60–70 is standard)."""
    words     = re.findall(r'\b\w+\b', text)
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    syllables = sum(_count_syllables(w) for w in words)

    if not sentences or not words:
        return 0.0

    asl = len(words) / len(sentences)   # average sentence length
    asw = syllables / len(words)        # average syllables per word
    return 206.835 - 1.015 * asl - 84.6 * asw


def _flesch_kincaid_grade(text: str) -> float:
    """Flesch-Kincaid Grade Level."""
    words     = re.findall(r'\b\w+\b', text)
    sentences = [s for s in re.split(r'[.!?]+', text) if s.strip()]
    syllables = sum(_count_syllables(w) for w in words)

    if not sentences or not words:
        return 0.0

    asl = len(words) / len(sentences)
    asw = syllables / len(words)
    return 0.39 * asl + 11.8 * asw - 15.59


def _count_syllables(word: str) -> int:
    word  = word.lower().rstrip('esz')
    vowels = re.findall(r'[aeiou]+', word)
    return max(1, len(vowels))


class StyleChecker:
    """Style and readability checks."""

    HEDGE_PER_PARAGRAPH_THRESHOLD = 3
    MAX_GRADE_LEVEL_GENERAL        = 14
    MAX_GRADE_LEVEL_PROFESSIONAL   = 18

    def check(self, text: str, audience_level: str = "professional") -> List[GrammarIssue]:
        issues: List[GrammarIssue] = []
        issues.extend(self._check_cliches(text))
        issues.extend(self._check_hedge_words(text))
        issues.extend(self._check_readability(text, audience_level))
        issues.extend(self._check_transition_density(text))
        return issues

    # ── Clichés ───────────────────────────────────────────────────────────

    def _check_cliches(self, text: str) -> List[GrammarIssue]:
        issues = []
        for pattern, phrase in _CLICHE_PATTERNS:
            for match in pattern.finditer(text):
                issues.append(GrammarIssue(
                    start=match.start(), end=match.end(),
                    severity="warning", category="style",
                    message=f"Cliché: '{phrase}'. Use more specific language.",
                    rule_id="CLICHE",
                ))
        return issues

    # ── Hedge words ───────────────────────────────────────────────────────

    def _check_hedge_words(self, text: str) -> List[GrammarIssue]:
        issues      = []
        paragraphs  = text.split("\n\n")
        para_offset = 0
        for para in paragraphs:
            count = 0
            for pattern, hedge in _HEDGE_PATTERNS:
                for match in pattern.finditer(para):
                    count += 1
                    if count <= self.HEDGE_PER_PARAGRAPH_THRESHOLD:
                        issues.append(GrammarIssue(
                            start=para_offset + match.start(),
                            end=para_offset + match.end(),
                            severity="suggestion",
                            category="style",
                            message=f"Hedge word '{hedge}' weakens authority. Use direct language.",
                            rule_id="HEDGE_WORD",
                        ))
            if count > self.HEDGE_PER_PARAGRAPH_THRESHOLD:
                issues.append(GrammarIssue(
                    start=para_offset, end=para_offset + len(para),
                    severity="warning", category="style",
                    message=f"This paragraph has {count} hedge words. Aim for confident, direct prose.",
                    rule_id="HEDGE_OVERUSE",
                ))
            para_offset += len(para) + 2
        return issues

    # ── Readability ───────────────────────────────────────────────────────

    def _check_readability(self, text: str, audience: str) -> List[GrammarIssue]:
        if len(text.split()) < 50:
            return []
        grade   = _flesch_kincaid_grade(text)
        ease    = _flesch_reading_ease(text)
        max_g   = self.MAX_GRADE_LEVEL_PROFESSIONAL if audience == "professional" else self.MAX_GRADE_LEVEL_GENERAL
        issues  = []
        if grade > max_g:
            issues.append(GrammarIssue(
                start=0, end=len(text),
                severity="suggestion", category="readability",
                message=(
                    f"Grade level {grade:.1f} (Flesch-Kincaid) is high for '{audience}' audience. "
                    f"Aim for ≤ {max_g}. Consider shorter sentences and simpler vocabulary."
                ),
                rule_id="READABILITY_GRADE",
            ))
        if ease < 30:
            issues.append(GrammarIssue(
                start=0, end=len(text),
                severity="suggestion", category="readability",
                message=(
                    f"Flesch Reading Ease score {ease:.0f}/100 is very low (difficult). "
                    "Target 50+ for academic writing, 60+ for general audience."
                ),
                rule_id="READABILITY_EASE",
            ))
        return issues

    # ── Transition density ────────────────────────────────────────────────

    def _check_transition_density(self, text: str) -> List[GrammarIssue]:
        issues     = []
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        consecutive_no_transition = 0
        for para in paragraphs:
            has_transition = bool(_TRANSITION_RE.search(para))
            if not has_transition:
                consecutive_no_transition += 1
            else:
                consecutive_no_transition = 0
            if consecutive_no_transition >= 4:
                issues.append(GrammarIssue(
                    start=text.find(para), end=text.find(para) + len(para),
                    severity="suggestion", category="style",
                    message="Several consecutive paragraphs lack transition words. Add connective language to improve flow.",
                    rule_id="LOW_TRANSITIONS",
                ))
                consecutive_no_transition = 0  # reset to avoid spam
        return issues

    # ── Public metrics ────────────────────────────────────────────────────

    @staticmethod
    def get_metrics(text: str) -> dict:
        words       = re.findall(r'\b\w+\b', text)
        sentences   = [s for s in re.split(r'[.!?]+', text) if s.strip()]
        paragraphs  = [p for p in text.split("\n\n") if p.strip()]
        grade       = _flesch_kincaid_grade(text)
        ease        = _flesch_reading_ease(text)
        reading_time = max(1, len(words) // 200)
        return {
            "word_count":      len(words),
            "sentence_count":  len(sentences),
            "paragraph_count": len(paragraphs),
            "avg_sentence_len": round(len(words) / max(len(sentences), 1), 1),
            "grade_level":     round(grade, 1),
            "reading_ease":    round(ease, 1),
            "reading_time_min": reading_time,
        }
