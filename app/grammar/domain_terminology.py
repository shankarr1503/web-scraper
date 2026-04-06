"""
Domain-specific terminology validation.
Catches incorrect usage of technical terms per academic domain.
"""
from __future__ import annotations

import re
from typing import Dict, List

from .suggestion_model import GrammarIssue
from app.domains import DOMAIN_REGISTRY


class DomainTerminologyChecker:
    """Flags incorrect domain-specific terminology."""

    def check(self, text: str, domain: str) -> List[GrammarIssue]:
        domain_obj = DOMAIN_REGISTRY.get(domain)
        if not domain_obj:
            return []

        issues = []
        rules  = domain_obj.config.domain_term_rules
        for rule in rules:
            wrong   = rule.get("wrong", "")
            correct = rule.get("correct", "")
            note    = rule.get("note", "")
            if not wrong:
                continue
            pattern = re.compile(r'\b' + re.escape(wrong) + r'\b', re.IGNORECASE)
            for match in pattern.finditer(text):
                # Only flag if the match is NOT already the correct form
                if match.group(0) == correct:
                    continue
                issues.append(GrammarIssue(
                    start=match.start(), end=match.end(),
                    severity="warning", category="domain",
                    message=f"Terminology: use '{correct}' instead of '{match.group(0)}'. {note}",
                    suggestions=[correct],
                    rule_id=f"DOMAIN_{domain.upper()}_{wrong[:15].upper().replace(' ','_')}",
                ))

        return issues
