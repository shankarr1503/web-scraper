"""
Knowledge OS Actor — Full pipeline coordinator.
Runs: Extract atoms → Build graph → Generate master book.
Each stage is run inline (same thread) so we can chain results.
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus, BOOK_READY


class KnowledgeOSActor(BaseActor):
    """
    result: dict with keys: atoms (int), edges (int), book_id (int)
    """

    def __init__(self, topic: str, source_text: str = "", source_url: str = "",
                 book_title: str = "", num_chapters: int = 3) -> None:
        super().__init__(name=f"Knowledge OS: {topic[:35]}")
        self.topic        = topic
        self.source_text  = source_text
        self.source_url   = source_url
        self.book_title   = book_title or f"Master Knowledge: {topic}"
        self.num_chapters = num_chapters

    def run(self) -> None:
        from app.ai.knowledge_ai import KnowledgeAI, KnowledgeAtom
        from app.storage.knowledge_store import KnowledgeStore

        ai    = KnowledgeAI()
        store = KnowledgeStore()

        # ── Stage 1: Extract atoms ─────────────────────────────────────────
        self._report_progress(0.02, "Stage 1/3: Extracting knowledge atoms…")

        if self.source_text:
            knowledge_text = ai.extract_knowledge(self.source_text, self.topic)
        else:
            knowledge_text = ai.extract_knowledge(
                f"Provide comprehensive knowledge about: {self.topic}", self.topic
            )

        if self.is_cancelled:
            return

        self._report_progress(0.15, "Atomizing knowledge…")
        raw_atoms = ai.atomize_knowledge(knowledge_text, self.topic)

        saved_ids = []
        for atom in raw_atoms:
            atom.source_url = self.source_url
            atom_id = store.save_atom(self.topic, atom)
            saved_ids.append(atom_id)

        atom_count = len(saved_ids)
        self._report_progress(0.30, f"Stage 1 done: {atom_count} atoms saved")

        if self.is_cancelled:
            return

        # ── Stage 2: Build graph ───────────────────────────────────────────
        self._report_progress(0.32, "Stage 2/3: Building knowledge graph…")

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
        concept_to_id = {d["concept"]: d["id"] for d in atom_dicts}

        edge_count = 0
        if len(atoms) >= 2:
            edges = ai.build_graph_edges(atoms)
            for edge in edges:
                src_id = concept_to_id.get(edge.source_concept)
                tgt_id = concept_to_id.get(edge.target_concept)
                if src_id and tgt_id and src_id != tgt_id:
                    store.save_edge(src_id, tgt_id, edge.relation, edge.weight)
                    edge_count += 1

        self._report_progress(0.48, f"Stage 2 done: {edge_count} graph edges")

        if self.is_cancelled:
            return

        # ── Stage 3: Generate master book ─────────────────────────────────
        book_id = store.create_master_book(self.topic, self.book_title)

        if atoms:
            chunk = max(1, len(atoms) // self.num_chapters)
            atoms_per_chapter = [atoms[i:i+chunk] for i in range(0, len(atoms), chunk)]
            atoms_per_chapter = atoms_per_chapter[:self.num_chapters]
        else:
            atoms_per_chapter = []

        while len(atoms_per_chapter) < self.num_chapters:
            atoms_per_chapter.append(atoms[:10] if atoms else [])

        chapters_data = []
        step_size = 0.35 / self.num_chapters

        for i, chapter_atoms in enumerate(atoms_per_chapter):
            if self.is_cancelled:
                return
            pct = 0.50 + i * step_size
            self._report_progress(pct, f"Stage 3/3: Chapter {i+1}/{self.num_chapters}…")
            chapter = ai.generate_chapter(self.topic, chapter_atoms, chapter_num=i+1)
            chapter.formulae = ai.extract_formulae(chapter_atoms)
            if chapter.introduction:
                chapter.introduction = ai.ensure_originality(chapter.introduction)
            chapters_data.append(chapter.to_dict())

        if self.is_cancelled:
            return

        self._report_progress(0.88, "Generating diagram & exercises…")
        diagram  = ai.generate_diagram(self.topic, atoms[:12] if atoms else [])
        problems = ai.generate_problems(self.topic, atoms[:15] if atoms else [])

        self._report_progress(0.93, "Quality evaluation…")
        sample = "\n".join(
            ch.get("introduction", "")[:300] for ch in chapters_data[:2]
        )
        report = ai.evaluate_quality(sample or self.topic, self.topic)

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
            atom_count=atom_count,
            status="ready",
        )

        self.result = {"atoms": atom_count, "edges": edge_count, "book_id": book_id}
        self._report_progress(1.0, f"Done! {atom_count} atoms, {edge_count} edges, book #{book_id}")
        bus.publish(BOOK_READY, {"book_id": book_id, "topic": self.topic,
                                 "title": self.book_title})
