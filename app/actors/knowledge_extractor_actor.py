"""
Knowledge Extractor Actor — Systems 1 & 2.
Takes a topic + optional seed text, extracts knowledge, atomizes it,
and saves atoms to the knowledge store.
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus, ATOMS_UPDATED


class KnowledgeExtractorActor(BaseActor):
    """
    result: list[int] — saved atom row ids
    """

    def __init__(self, topic: str, source_text: str = "", source_url: str = "") -> None:
        super().__init__(name=f"Extract: {topic[:40]}")
        self.topic       = topic
        self.source_text = source_text
        self.source_url  = source_url

    def run(self) -> None:
        from app.ai.knowledge_ai import KnowledgeAI
        from app.storage.knowledge_store import KnowledgeStore

        ai    = KnowledgeAI()
        store = KnowledgeStore()

        self._report_progress(0.10, "Extracting knowledge from source…")

        if self.source_text:
            knowledge_text = ai.extract_knowledge(self.source_text, self.topic)
        else:
            knowledge_text = ai.extract_knowledge(
                f"Provide comprehensive knowledge about: {self.topic}", self.topic
            )

        if self.is_cancelled:
            return

        self._report_progress(0.40, "Atomizing knowledge…")
        atoms = ai.atomize_knowledge(knowledge_text, self.topic)

        if self.is_cancelled:
            return

        self._report_progress(0.70, f"Saving {len(atoms)} atoms…")
        saved_ids = []
        for atom in atoms:
            atom.source_url = self.source_url
            atom_id = store.save_atom(self.topic, atom)
            saved_ids.append(atom_id)

        self.result = saved_ids
        self._report_progress(1.0, f"Extracted {len(saved_ids)} knowledge atoms")
        bus.publish(ATOMS_UPDATED, {"topic": self.topic, "count": len(saved_ids)})
