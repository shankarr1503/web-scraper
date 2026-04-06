"""
Master Book Actor — Systems 4–11.
Full synthesis pipeline: narrative → chapters → formulae →
exercises → originality → quality evaluation → persist.
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus, BOOK_READY, QUALITY_CHECKED


class MasterBookActor(BaseActor):
    """
    result: int — master_book row id
    """

    def __init__(self, topic: str, book_title: str = "", num_chapters: int = 3) -> None:
        super().__init__(name=f"Book: {topic[:40]}")
        self.topic        = topic
        self.book_title   = book_title or f"Master Knowledge: {topic}"
        self.num_chapters = num_chapters

    def run(self) -> None:
        from app.ai.knowledge_ai import KnowledgeAI, KnowledgeAtom
        from app.storage.knowledge_store import KnowledgeStore

        ai    = KnowledgeAI()
        store = KnowledgeStore()

        book_id = store.create_master_book(self.topic, self.book_title)

        self._report_progress(0.05, "Loading knowledge atoms…")
        atom_dicts = store.get_atoms(self.topic)
        atoms = [
            KnowledgeAtom(
                concept=d["concept"],
                definition=d["definition"],
                formula=d.get("formula", ""),
                latex=d.get("latex", ""),
                dependencies=d.get("dependencies", []),
                applications=d.get("applications", []),
            )
            for d in atom_dicts
        ]

        # Distribute atoms across chapters
        if atoms:
            chunk = max(1, len(atoms) // self.num_chapters)
            atoms_per_chapter = [atoms[i:i+chunk] for i in range(0, len(atoms), chunk)]
            atoms_per_chapter = atoms_per_chapter[:self.num_chapters]
        else:
            atoms_per_chapter = []

        while len(atoms_per_chapter) < self.num_chapters:
            atoms_per_chapter.append(atoms[:10] if atoms else [])

        chapters_data = []
        step_size = 0.60 / self.num_chapters

        for i, chapter_atoms in enumerate(atoms_per_chapter):
            if self.is_cancelled:
                return
            pct = 0.10 + i * step_size
            self._report_progress(pct, f"Generating chapter {i+1}/{self.num_chapters}…")

            chapter = ai.generate_chapter(self.topic, chapter_atoms, chapter_num=i+1)
            chapter.formulae = ai.extract_formulae(chapter_atoms)
            if chapter.introduction:
                chapter.introduction = ai.ensure_originality(chapter.introduction)
            chapters_data.append(chapter.to_dict())

        if self.is_cancelled:
            return

        self._report_progress(0.80, "Generating diagram…")
        diagram = ai.generate_diagram(self.topic, atoms[:12] if atoms else [])

        self._report_progress(0.86, "Generating practice problems…")
        problems = ai.generate_problems(self.topic, atoms[:15] if atoms else [])

        self._report_progress(0.92, "Evaluating quality…")
        sample = "\n".join(
            ch.get("introduction", "")[:300] for ch in chapters_data[:2]
        )
        report = ai.evaluate_quality(sample or self.topic, self.topic)

        bus.publish(QUALITY_CHECKED, {
            "topic": self.topic,
            "score": report.overall_score,
            "approved": report.approved,
        })

        self._report_progress(0.97, "Saving master book…")
        content = {
            "title": self.book_title,
            "topic": self.topic,
            "chapters": chapters_data,
            "diagram": diagram,
            "exercises": problems,
            "quality_report": {
                "overall": report.overall_score,
                "accuracy": report.accuracy,
                "depth": report.depth,
                "clarity": report.clarity,
                "originality": report.originality,
                "issues": report.issues,
                "suggestions": report.suggestions,
                "approved": report.approved,
            },
        }
        store.update_master_book(
            book_id, content,
            quality_score=report.overall_score,
            atom_count=len(atom_dicts),
            status="ready",
        )

        self.result = book_id
        self._report_progress(1.0, f"Master book ready (score {report.overall_score:.1f}/10)")
        bus.publish(BOOK_READY, {"book_id": book_id, "topic": self.topic,
                                 "title": self.book_title})
