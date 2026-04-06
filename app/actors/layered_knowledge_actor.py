"""
Layered Knowledge Actor — generates a full MIT+IIT+W3Schools layered document.
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus


LAYERED_DOC_READY = "layered.doc_ready"


class LayeredKnowledgeActor(BaseActor):
    """
    result: int — layered_document row id
    """

    def __init__(self, topic: str, num_chapters: int = 4) -> None:
        super().__init__(name=f"Learn: {topic[:40]}")
        self.topic        = topic
        self.num_chapters = num_chapters

    def run(self) -> None:
        from app.ai.layered_knowledge_ai import LayeredKnowledgeAI
        from app.storage.layered_store import LayeredStore

        ai    = LayeredKnowledgeAI()
        store = LayeredStore()

        # Create placeholder record
        doc_id = store.create(self.topic, f"Complete Guide to {self.topic}")

        def _progress(pct: float, msg: str) -> None:
            if self.is_cancelled:
                return
            self._report_progress(pct, msg)

        # Generate the full document
        doc = ai.generate_document(
            topic=self.topic,
            num_chapters=self.num_chapters,
            progress_cb=_progress,
        )

        if self.is_cancelled:
            return

        # Compute quality score (average over all sections)
        all_sections = [s for ch in doc.chapters for s in ch.sections]
        scores = [ai.score_section(s) for s in all_sections]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

        self._report_progress(0.98, "Saving layered document…")
        content = doc.to_dict()

        # Update title from AI-generated one
        store.save(
            doc_id=doc_id,
            content=content,
            quality_score=avg_score,
            section_count=len(all_sections),
            status="ready",
        )

        # Also update the title in the record
        from app.core.database import get_projects_conn
        conn = get_projects_conn()
        conn.execute(
            "UPDATE layered_documents SET title=? WHERE id=?",
            (content.get("title", f"Complete Guide to {self.topic}"), doc_id),
        )
        conn.commit()

        self.result = doc_id
        self._report_progress(1.0, f"✓ Document ready — {len(all_sections)} sections · score {avg_score}/10")
        bus.publish(LAYERED_DOC_READY, {"doc_id": doc_id, "topic": self.topic,
                                         "score": avg_score})
