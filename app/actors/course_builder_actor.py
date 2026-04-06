"""
Course Builder Actor — generates a complete course outline + module content
using the CourseAI layer, then persists it to the ProjectStore.
"""
from __future__ import annotations

from typing import Optional

import json

from .base_actor import BaseActor
from app.ai.course_ai import CourseAI
from app.domains import get_domain
from app.storage.project_store import ProjectStore
from app.core.settings import settings


class CourseBuilderActor(BaseActor):
    """
    result: int — project_id of the newly created CourseProject
    """

    def __init__(
        self,
        title:            str,
        domain:           str,
        level:            str,
        num_modules:      int,
        research_context: str = "",
        description:      str = "",
    ) -> None:
        super().__init__(name=f"Build Course: {title[:30]}")
        self.title            = title
        self.domain           = domain
        self.level            = level
        self.num_modules      = num_modules
        self.research_context = research_context
        self.description      = description

    def run(self) -> None:
        self._report_progress(0.02, "Initialising AI…")

        domain_obj = get_domain(self.domain)
        ai         = CourseAI(domain_obj.config)
        store      = ProjectStore()

        # Step 1: Generate outline
        self._report_progress(0.05, "Generating course outline…")
        outline = ai.generate_outline(
            title=self.title,
            level=self.level,
            num_modules=self.num_modules,
            research_context=self.research_context,
        )

        if self.is_cancelled:
            return

        # Step 2: Create project record
        project_id = store.create_project(
            title=outline.title,
            domain=self.domain,
            ptype="course",
            description=outline.description or self.description,
        )
        # Persist outline meta so get_course_project can read target_level, etc.
        meta = {
            "target_level":        outline.target_level,
            "learning_objectives": outline.learning_objectives,
            "prerequisites":       outline.prerequisites,
            "duration_weeks":      outline.duration_weeks,
        }
        settings.set(f"project_{project_id}_meta", json.dumps(meta))

        # Step 3: Generate each module's full content
        total = len(outline.modules)
        for i, module_outline in enumerate(outline.modules):
            if self.is_cancelled:
                return

            self._report_progress(
                0.1 + 0.85 * i / total,
                f"Generating module {i+1}/{total}: {module_outline.title}",
            )

            module_content = ai.generate_module_content(
                outline=module_outline,
                course_title=outline.title,
                research_context=self.research_context,
            )

            # Serialize to dict for storage
            content_dict = {
                "introduction":    module_content.introduction,
                "sections":        [{"title": s.title, "content": s.content}
                                    for s in module_content.sections],
                "summary":         module_content.summary,
                "learning_outcomes": module_content.learning_outcomes,
                "exercises":       [{"title": e.title, "description": e.description,
                                     "difficulty": e.difficulty, "solution": e.solution}
                                    for e in module_content.exercises],
                "quiz_questions":  [{"question": q.question, "options": q.options,
                                     "correct_index": q.correct_index,
                                     "explanation": q.explanation}
                                    for q in module_content.quiz_questions],
                "key_topics":      module_outline.key_topics,
                "duration_hours":  module_outline.duration_hours,
            }

            store.save_module(
                project_id=project_id,
                order_index=i,
                title=module_content.title,
                content=content_dict,
            )

        self.result = project_id
        self._report_progress(1.0, f"Course '{outline.title}' created successfully.")
