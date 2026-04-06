"""
Domain-specific prompt engineering library.
Each domain has a tailored system instruction used by CourseAI and BookAI.
"""
from __future__ import annotations

from app.domains import DOMAIN_REGISTRY


def get_domain_system_prompt(domain: str) -> str:
    """Return the AI system prompt for the given domain."""
    domain_obj = DOMAIN_REGISTRY.get(domain)
    if domain_obj:
        return domain_obj.config.ai_system_prompt
    return (
        "You are a knowledgeable subject-matter expert and experienced educator. "
        "Provide accurate, well-structured, academically rigorous responses."
    )


def get_course_prompt_template(domain: str, level: str) -> str:
    base = get_domain_system_prompt(domain)
    return (
        f"{base}\n\n"
        f"You are designing a course for {level}-level students. "
        f"Use Bloom's taxonomy verbs for learning objectives. "
        f"Structure content progressively: foundational → applied → advanced. "
        f"Include practical examples and real-world applications."
    )


def get_book_prompt_template(domain: str, audience: str) -> str:
    base = get_domain_system_prompt(domain)
    return (
        f"{base}\n\n"
        f"You are writing an authoritative textbook for '{audience}'. "
        f"Use formal academic writing style. "
        f"Include worked examples, figures descriptions, and end-of-chapter summaries. "
        f"Cite relevant standards, regulations, and seminal works."
    )
