"""Abstract base class for all academic domain definitions."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class DomainConfig:
    """Immutable configuration bundle passed to AI and grammar modules."""
    key:                   str
    display_name:          str
    description:           str
    course_levels:         List[str]
    standard_modules:      List[str]
    key_competencies:      List[str]
    certification_frameworks: List[str]
    reference_standards:   List[str]
    seed_urls:             List[str]
    glossary:              Dict[str, str]
    ai_system_prompt:      str
    domain_term_rules:     List[dict]   # for DomainTerminologyChecker
    icon:                  str = "📚"


class BaseDomain(ABC):
    """Each domain subclass exposes its DomainConfig via .config."""

    @property
    @abstractmethod
    def config(self) -> DomainConfig: ...

    # ── convenience passthrough ────────────────────────────────────────────

    @property
    def key(self) -> str:
        return self.config.key

    @property
    def display_name(self) -> str:
        return self.config.display_name

    def get_course_levels(self) -> List[str]:
        return self.config.course_levels

    def get_standard_modules(self) -> List[str]:
        return self.config.standard_modules

    def get_seed_urls(self) -> List[str]:
        return self.config.seed_urls

    def get_glossary(self) -> Dict[str, str]:
        return self.config.glossary

    def get_ai_system_prompt(self) -> str:
        return self.config.ai_system_prompt
