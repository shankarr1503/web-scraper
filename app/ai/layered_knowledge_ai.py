"""
Layered Knowledge Engine — MIT-level rigor · IIT-level problem-solving · W3Schools-level clarity.

Every concept is taught in three progressive layers:
  LAYER 1 → Simple & intuitive (W3Schools style)
  LAYER 2 → Conceptual depth, first-principles (MIT style)
  LAYER 3 → Application & problem-solving (IIT style)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


# ── Data Models ────────────────────────────────────────────────────────────


@dataclass
class PracticeSet:
    basic:        str = ""
    intermediate: str = ""
    advanced:     str = ""

    def to_dict(self) -> dict:
        return {
            "basic":        self.basic,
            "intermediate": self.intermediate,
            "advanced":     self.advanced,
        }


@dataclass
class LayeredSection:
    section_title:       str
    layer_1_simple:      str   = ""   # W3Schools — 2-4 lines, no jargon
    layer_2_deep:        str   = ""   # MIT — WHY and HOW, first principles
    layer_3_application: str   = ""   # IIT — real-world, engineering, problem-solving
    key_points:          list  = field(default_factory=list)
    formula:             str   = ""
    formula_explanation: str   = ""
    example:             str   = ""
    advanced_insight:    str   = ""
    common_mistakes:     list  = field(default_factory=list)
    practice:            PracticeSet = field(default_factory=PracticeSet)
    diagram:             dict  = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "section_title":       self.section_title,
            "layer_1_simple":      self.layer_1_simple,
            "layer_2_deep":        self.layer_2_deep,
            "layer_3_application": self.layer_3_application,
            "key_points":          self.key_points,
            "formula":             self.formula,
            "formula_explanation": self.formula_explanation,
            "example":             self.example,
            "advanced_insight":    self.advanced_insight,
            "common_mistakes":     self.common_mistakes,
            "practice":            self.practice.to_dict(),
            "diagram":             self.diagram,
        }


@dataclass
class LayeredChapter:
    chapter_title: str
    sections:      list[LayeredSection] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "chapter_title": self.chapter_title,
            "sections":      [s.to_dict() for s in self.sections],
        }


@dataclass
class LayeredDocument:
    title:    str
    topic:    str
    chapters: list[LayeredChapter] = field(default_factory=list)
    overview: str = ""
    prerequisites: list[str] = field(default_factory=list)
    learning_outcomes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "title":             self.title,
            "topic":             self.topic,
            "overview":          self.overview,
            "prerequisites":     self.prerequisites,
            "learning_outcomes": self.learning_outcomes,
            "chapters":          [ch.to_dict() for ch in self.chapters],
        }


# ── Layered Knowledge AI ───────────────────────────────────────────────────


class LayeredKnowledgeAI:
    """
    Generates progressively deep educational content.
    Each section flows: Simple → Deep → Application.
    """

    _SYSTEM_IDENTITY = (
        "You are an elite educational intelligence system. "
        "You combine the conceptual rigor of MIT, the problem-solving depth of IIT Madras, "
        "and the clarity and structure of W3Schools. "
        "Your goal: make every concept simple to start, yet powerful when explored deeply. "
        "Never copy or lightly paraphrase — always rebuild knowledge from first principles "
        "in completely original language."
    )

    def __init__(self, client=None) -> None:
        if client is None:
            from app.ai.gemini_client import get_client
            client = get_client()
        self._client = client

    # ── Step 1: Generate document outline ─────────────────────────────────

    def generate_outline(self, topic: str, num_chapters: int = 4) -> dict:
        """
        Plan the full learning journey for a topic.
        Returns: {title, overview, prerequisites, learning_outcomes,
                  chapters: [{chapter_title, sections: [section_title]}]}
        """
        prompt = (
            f"Topic: {topic}\n\n"
            f"Design a {num_chapters}-chapter learning outline. Each chapter has 3-5 sections.\n"
            "The learning path must:\n"
            "  • Start with the simplest, most intuitive foundation\n"
            "  • Progress gradually to advanced understanding\n"
            "  • Never make sudden complexity jumps\n"
            "  • Cover: foundations → concepts → applications → mastery\n\n"
            "Return JSON:\n"
            "{\n"
            '  "title": "Complete Guide to [Topic]",\n'
            '  "overview": "2-3 sentence overview of what the learner will master",\n'
            '  "prerequisites": ["item1", "item2"],\n'
            '  "learning_outcomes": ["outcome1", "outcome2", "outcome3"],\n'
            '  "chapters": [\n'
            '    {\n'
            '      "chapter_title": "...",\n'
            '      "sections": ["Section 1 title", "Section 2 title"]\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "Output ONLY the JSON."
        )
        data = self._client.generate_json(prompt, system_instruction=self._SYSTEM_IDENTITY,
                                           temperature=0.4)
        return data if isinstance(data, dict) else {}

    # ── Step 2: Generate a full layered section ────────────────────────────

    def generate_section(self, topic: str, chapter_title: str,
                          section_title: str, is_first_section: bool = False) -> LayeredSection:
        """
        Generate a complete layered section with all three teaching layers.
        """
        context = (
            f"Topic: {topic}\n"
            f"Chapter: {chapter_title}\n"
            f"Section: {section_title}\n"
            f"{'This is the FIRST section — be extra gentle and jargon-free in Layer 1.' if is_first_section else ''}\n\n"
        )

        prompt = (
            context +
            "Generate a complete layered educational section as JSON:\n"
            "{\n"
            '  "section_title": "' + section_title + '",\n'
            '  "layer_1_simple": "2-4 sentences. NO jargon. Explain like you would to a 16-year-old. '
            'Use an everyday analogy. Make it instantly clear.",\n'
            '  "layer_2_deep": "4-7 sentences. Explain WHY this works. Use first-principles thinking. '
            'Build conceptual understanding. No handwaving — every claim must have a reason.",\n'
            '  "layer_3_application": "4-6 sentences. Real engineering or scientific use case. '
            'Show how this concept solves an actual problem. Think IIT exam problem style.",\n'
            '  "key_points": ["3-5 bullet points — precise, memorable, scannable"],\n'
            '  "formula": "mathematical formula if applicable, else empty string",\n'
            '  "formula_explanation": "explain each variable in plain English. What does the formula mean intuitively?",\n'
            '  "example": "a fully worked example — show the thinking process step by step",\n'
            '  "advanced_insight": "one deep insight that separates average learners from experts. '
            'A non-obvious connection or edge case.",\n'
            '  "common_mistakes": ["2-3 mistakes learners commonly make here"],\n'
            '  "practice": {\n'
            '    "basic": "A simple question to confirm Layer 1 understanding",\n'
            '    "intermediate": "A question requiring Layer 2 conceptual thinking",\n'
            '    "advanced": "A challenging problem requiring Layer 3 application"\n'
            "  },\n"
            '  "diagram": {\n'
            '    "type": "concept | flow | graph",\n'
            '    "description": "brief description of what the diagram shows",\n'
            '    "elements": ["element1 → element2", "element2 → element3"]\n'
            "  }\n"
            "}\n"
            "MANDATORY RULES:\n"
            "• Layer 1 must be readable in under 20 seconds\n"
            "• Layer 2 must answer 'but WHY?' for a curious student\n"
            "• Layer 3 must feel like an IIT/MIT problem set question\n"
            "• All text must be 100% original — no textbook copying\n"
            "• formula field: empty string if not applicable\n"
            "Output ONLY the JSON."
        )
        data = self._client.generate_json(prompt, system_instruction=self._SYSTEM_IDENTITY,
                                           temperature=0.65)
        if not isinstance(data, dict):
            data = {}

        practice_data = data.get("practice", {})
        if not isinstance(practice_data, dict):
            practice_data = {}

        diagram_data = data.get("diagram", {})
        if not isinstance(diagram_data, dict):
            diagram_data = {}

        return LayeredSection(
            section_title=data.get("section_title", section_title),
            layer_1_simple=data.get("layer_1_simple", ""),
            layer_2_deep=data.get("layer_2_deep", ""),
            layer_3_application=data.get("layer_3_application", ""),
            key_points=data.get("key_points", []) if isinstance(data.get("key_points"), list) else [],
            formula=data.get("formula", ""),
            formula_explanation=data.get("formula_explanation", ""),
            example=data.get("example", ""),
            advanced_insight=data.get("advanced_insight", ""),
            common_mistakes=data.get("common_mistakes", []) if isinstance(data.get("common_mistakes"), list) else [],
            practice=PracticeSet(
                basic=practice_data.get("basic", ""),
                intermediate=practice_data.get("intermediate", ""),
                advanced=practice_data.get("advanced", ""),
            ),
            diagram=diagram_data,
        )

    # ── Step 3: Generate full document ────────────────────────────────────

    def generate_document(self, topic: str, num_chapters: int = 4,
                           progress_cb=None) -> LayeredDocument:
        """
        Full pipeline: outline → chapter-by-chapter → section-by-section.
        progress_cb(pct: float, msg: str) called throughout.
        """
        def _progress(pct, msg):
            if progress_cb:
                progress_cb(pct, msg)

        _progress(0.03, "Planning learning journey…")
        outline = self.generate_outline(topic, num_chapters)

        title    = outline.get("title", f"Complete Guide to {topic}")
        overview = outline.get("overview", "")
        prereqs  = outline.get("prerequisites", [])
        outcomes = outline.get("learning_outcomes", [])
        chapters_plan = outline.get("chapters", [])

        if not chapters_plan:
            # Fallback outline
            chapters_plan = [
                {"chapter_title": f"Foundations of {topic}", "sections": ["Introduction", "Core Concepts", "Basic Principles"]},
                {"chapter_title": f"Understanding {topic} Deeply", "sections": ["How It Works", "Mathematical Framework", "Key Relationships"]},
                {"chapter_title": f"Applying {topic}", "sections": ["Real-World Applications", "Problem-Solving Techniques", "Case Studies"]},
                {"chapter_title": f"Mastery in {topic}", "sections": ["Advanced Concepts", "Common Pitfalls", "Expert Insights"]},
            ]
            chapters_plan = chapters_plan[:num_chapters]

        doc = LayeredDocument(
            title=title,
            topic=topic,
            overview=overview,
            prerequisites=prereqs if isinstance(prereqs, list) else [],
            learning_outcomes=outcomes if isinstance(outcomes, list) else [],
        )

        total_sections = sum(len(ch.get("sections", [])) for ch in chapters_plan)
        section_idx = 0

        for ch_idx, ch_plan in enumerate(chapters_plan):
            ch_title  = ch_plan.get("chapter_title", f"Chapter {ch_idx + 1}")
            sec_titles = ch_plan.get("sections", [])
            chapter = LayeredChapter(chapter_title=ch_title)

            _progress(
                0.10 + (section_idx / max(total_sections, 1)) * 0.85,
                f"Chapter {ch_idx+1}: {ch_title[:40]}…"
            )

            for sec_idx, sec_title in enumerate(sec_titles):
                is_first = (ch_idx == 0 and sec_idx == 0)
                _progress(
                    0.10 + (section_idx / max(total_sections, 1)) * 0.85,
                    f"  Generating: {sec_title[:50]}…"
                )
                section = self.generate_section(topic, ch_title, sec_title, is_first)
                chapter.sections.append(section)
                section_idx += 1

            doc.chapters.append(chapter)

        _progress(0.97, "Finalising document…")
        return doc

    # ── Quality check ──────────────────────────────────────────────────────

    def score_section(self, section: LayeredSection) -> float:
        """Quick heuristic quality score for a section (0–10)."""
        score = 0.0
        if len(section.layer_1_simple) >= 80:    score += 2.0
        if len(section.layer_2_deep) >= 200:     score += 2.5
        if len(section.layer_3_application) >= 150: score += 2.0
        if section.key_points:                   score += 1.0
        if section.example:                      score += 1.0
        if section.practice.advanced:            score += 0.5
        if section.common_mistakes:              score += 1.0
        return round(min(score, 10.0), 1)
