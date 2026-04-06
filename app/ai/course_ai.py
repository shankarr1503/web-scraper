"""
All Gemini calls specific to course construction.
Returns typed dataclasses consumed by CourseBuilderActor.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from .gemini_client import GeminiClient, get_client
from app.domains.base_domain import DomainConfig


# ── Data models ────────────────────────────────────────────────────────────

@dataclass
class QuizQuestion:
    question:       str
    options:        List[str]
    correct_index:  int
    explanation:    str


@dataclass
class Exercise:
    title:       str
    description: str
    difficulty:  str   # Easy / Medium / Hard
    solution:    str   = ""


@dataclass
class Section:
    title:   str
    content: str


@dataclass
class ModuleContent:
    title:          str
    introduction:   str
    sections:       List[Section]
    exercises:      List[Exercise]
    summary:        str
    quiz_questions: List[QuizQuestion]
    learning_outcomes: List[str]


@dataclass
class ModuleOutline:
    title:              str
    description:        str
    learning_objectives: List[str]
    key_topics:         List[str]
    duration_hours:     float = 2.0


@dataclass
class CourseOutline:
    title:               str
    description:         str
    target_level:        str
    prerequisites:       List[str]
    learning_objectives: List[str]
    modules:             List[ModuleOutline]
    duration_weeks:      int = 12


# ── CourseAI ───────────────────────────────────────────────────────────────

class CourseAI:
    """Generates course structures using Gemini."""

    def __init__(
        self,
        domain_config: DomainConfig,
        client: Optional[GeminiClient] = None,
    ) -> None:
        self._domain = domain_config
        self._client = client or get_client()

    # ── Outline ───────────────────────────────────────────────────────────

    def generate_outline(
        self,
        title:            str,
        level:            str,
        num_modules:      int,
        research_context: str = "",
    ) -> CourseOutline:
        system = self._domain.ai_system_prompt
        research_block = ("Research context:\n" + research_context[:1500] + "\n\n") if research_context else ""
        prompt = (
            f"Create a comprehensive course outline for:\n"
            f"  Title: {title}\n"
            f"  Domain: {self._domain.display_name}\n"
            f"  Level: {level}\n"
            f"  Number of modules: {num_modules}\n\n"
            f"{research_block}"
            f"Return a JSON object with this exact schema:\n"
            f"{{\n"
            f'  "title": "string",\n'
            f'  "description": "2-3 sentence overview",\n'
            f'  "prerequisites": ["string"],\n'
            f'  "learning_objectives": ["string (Bloom\'s taxonomy verb + outcome)"],\n'
            f'  "duration_weeks": integer,\n'
            f'  "modules": [\n'
            f"    {{\n"
            f'      "title": "Module N: Title",\n'
            f'      "description": "string",\n'
            f'      "learning_objectives": ["string"],\n'
            f'      "key_topics": ["string"],\n'
            f'      "duration_hours": number\n'
            f"    }}\n"
            f"  ]\n"
            f"}}"
        )
        raw = self._client.generate_json(prompt, system)
        return self._parse_outline(raw, title, level, num_modules)

    def _parse_outline(self, raw: dict, title: str, level: str, num_modules: int) -> CourseOutline:
        if not isinstance(raw, dict):
            raw = {}
        modules = []
        for m in raw.get("modules", []):
            modules.append(ModuleOutline(
                title=m.get("title", "Module"),
                description=m.get("description", ""),
                learning_objectives=m.get("learning_objectives", []),
                key_topics=m.get("key_topics", []),
                duration_hours=float(m.get("duration_hours", 2)),
            ))
        # fallback if AI didn't generate enough modules
        while len(modules) < num_modules:
            i = len(modules) + 1
            modules.append(ModuleOutline(
                title=f"Module {i}",
                description="",
                learning_objectives=[],
                key_topics=[],
            ))
        return CourseOutline(
            title=raw.get("title", title),
            description=raw.get("description", ""),
            target_level=level,
            prerequisites=raw.get("prerequisites", []),
            learning_objectives=raw.get("learning_objectives", []),
            modules=modules[:num_modules],
            duration_weeks=int(raw.get("duration_weeks", 12)),
        )

    # ── Module content ────────────────────────────────────────────────────

    def generate_module_content(
        self,
        outline:          ModuleOutline,
        course_title:     str,
        research_context: str = "",
    ) -> ModuleContent:
        system = self._domain.ai_system_prompt
        research_block = ("Research context:\n" + research_context[:1000] + "\n\n") if research_context else ""
        prompt = (
            f"Generate full content for this course module:\n"
            f"  Course: {course_title}\n"
            f"  Module: {outline.title}\n"
            f"  Domain: {self._domain.display_name}\n"
            f"  Key topics: {', '.join(outline.key_topics)}\n"
            f"  Learning objectives: {'; '.join(outline.learning_objectives)}\n\n"
            f"{research_block}"
            f"Return JSON:\n"
            f"{{\n"
            f'  "title": "string",\n'
            f'  "introduction": "2-3 paragraph intro",\n'
            f'  "sections": [{{"title": "str", "content": "full section text (markdown)"}}],\n'
            f'  "summary": "key points paragraph",\n'
            f'  "learning_outcomes": ["string"],\n'
            f'  "exercises": [{{"title":"str","description":"str","difficulty":"Easy|Medium|Hard","solution":"str"}}],\n'
            f'  "quiz_questions": [{{"question":"str","options":["A","B","C","D"],"correct_index":0,"explanation":"str"}}]\n'
            f"}}"
        )
        raw = self._client.generate_json(prompt, system)
        return self._parse_module(raw, outline)

    def _parse_module(self, raw: dict, outline: ModuleOutline) -> ModuleContent:
        if not isinstance(raw, dict):
            raw = {}
        sections = [
            Section(title=s.get("title", ""), content=s.get("content", ""))
            for s in raw.get("sections", [])
        ]
        exercises = [
            Exercise(
                title=e.get("title", ""),
                description=e.get("description", ""),
                difficulty=e.get("difficulty", "Medium"),
                solution=e.get("solution", ""),
            )
            for e in raw.get("exercises", [])
        ]
        quiz = [
            QuizQuestion(
                question=q.get("question", ""),
                options=q.get("options", ["A", "B", "C", "D"]),
                correct_index=int(q.get("correct_index", 0)),
                explanation=q.get("explanation", ""),
            )
            for q in raw.get("quiz_questions", [])
        ]
        return ModuleContent(
            title=raw.get("title", outline.title),
            introduction=raw.get("introduction", ""),
            sections=sections,
            summary=raw.get("summary", ""),
            learning_outcomes=raw.get("learning_outcomes", outline.learning_objectives),
            exercises=exercises,
            quiz_questions=quiz,
        )

    # ── Learning objectives ───────────────────────────────────────────────

    def generate_learning_objectives(self, topic: str, level: str) -> List[str]:
        prompt = (
            f"Write 6 Bloom's taxonomy learning objectives for '{topic}' at {level} level. "
            f"Return a JSON array of strings. Each objective must start with a measurable verb."
        )
        raw = self._client.generate_json(prompt, self._domain.ai_system_prompt)
        if isinstance(raw, list):
            return raw[:6]
        return [f"Understand key concepts in {topic}"]
