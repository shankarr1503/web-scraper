"""
Book Writer Actor — generates a complete book outline + chapter content.
"""
from __future__ import annotations

import json

from app.ai.book_ai import BookAI
from app.domains import get_domain
from app.storage.project_store import ProjectStore
from app.core.settings import settings
from .base_actor import BaseActor


class BookWriterActor(BaseActor):
    """
    result: int — project_id of the newly created BookProject
    """

    def __init__(
        self,
        title:            str,
        domain:           str,
        target_reader:    str,
        num_chapters:     int,
        author:           str = "",
        research_context: str = "",
        description:      str = "",
    ) -> None:
        super().__init__(name=f"Write Book: {title[:30]}")
        self.title            = title
        self.domain           = domain
        self.target_reader    = target_reader
        self.num_chapters     = num_chapters
        self.author           = author
        self.research_context = research_context
        self.description      = description

    def run(self) -> None:
        self._report_progress(0.02, "Initialising AI…")

        domain_obj = get_domain(self.domain)
        ai         = BookAI(domain_obj.config)
        store      = ProjectStore()

        # Step 1: Generate book outline
        self._report_progress(0.05, "Generating book outline…")
        outline = ai.generate_book_outline(
            title=self.title,
            target_reader=self.target_reader,
            num_chapters=self.num_chapters,
            research_context=self.research_context,
        )

        if self.is_cancelled:
            return

        # Step 2: Create project record
        project_id = store.create_project(
            title=outline.title,
            domain=self.domain,
            ptype="book",
            description=outline.description or self.description,
        )
        # Persist book meta so get_book_project returns real author/edition info
        meta = {
            "author":       self.author,
            "publisher":    "",
            "edition":      "1st",
            "target_reader": self.target_reader,
            "subtitle":     outline.subtitle,
        }
        settings.set(f"project_{project_id}_meta", json.dumps(meta))

        # Step 3: Generate each chapter's full content
        total = len(outline.chapters)
        all_key_terms: list = []

        for i, chapter_outline in enumerate(outline.chapters):
            if self.is_cancelled:
                return

            self._report_progress(
                0.1 + 0.80 * i / total,
                f"Writing chapter {i+1}/{total}: {chapter_outline.title}",
            )

            chapter_content = ai.generate_chapter_content(
                outline=chapter_outline,
                book_title=outline.title,
                research_context=self.research_context,
            )
            all_key_terms.extend(chapter_content.key_terms)

            content_dict = {
                "introduction":   chapter_content.introduction,
                "sections":       [{"title": s.title, "content": s.content,
                                    "figures": s.figures, "tables": s.tables}
                                   for s in chapter_content.sections],
                "key_terms":      chapter_content.key_terms,
                "summary":        chapter_content.summary,
                "review_questions": chapter_content.review_questions,
                "references":     chapter_content.references,
            }

            store.save_chapter(
                project_id=project_id,
                order_index=i,
                title=chapter_content.title,
                content=content_dict,
            )

        if self.is_cancelled:
            return

        # Step 4: Generate glossary
        self._report_progress(0.93, "Generating glossary…")
        glossary = ai.generate_glossary(all_key_terms)
        glossary_dict = {
            "preface":  outline.preface,
            "glossary": [{"term": g.term, "definition": g.definition} for g in glossary],
            "author":   self.author,
        }
        store.save_chapter(
            project_id=project_id,
            order_index=total,
            title="__meta__",
            content=glossary_dict,
        )

        self.result = project_id
        self._report_progress(1.0, f"Book '{outline.title}' created successfully.")
