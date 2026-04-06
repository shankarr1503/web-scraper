"""
Graph Builder Actor — System 3.
Loads atoms for a topic and builds knowledge graph edges.
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus, GRAPH_UPDATED


class GraphBuilderActor(BaseActor):
    """
    result: int — number of edges created
    """

    def __init__(self, topic: str) -> None:
        super().__init__(name=f"Graph: {topic[:40]}")
        self.topic = topic

    def run(self) -> None:
        from app.ai.knowledge_ai import KnowledgeAI, KnowledgeAtom
        from app.storage.knowledge_store import KnowledgeStore

        ai    = KnowledgeAI()
        store = KnowledgeStore()

        self._report_progress(0.10, "Loading atoms…")
        atom_dicts = store.get_atoms(self.topic)
        if len(atom_dicts) < 2:
            self.result = 0
            return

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

        self._report_progress(0.40, "Building graph edges…")
        if self.is_cancelled:
            return

        edges = ai.build_graph_edges(atoms)

        self._report_progress(0.75, f"Saving {len(edges)} edges…")
        saved = 0
        for edge in edges:
            src_id = concept_to_id.get(edge.source_concept)
            tgt_id = concept_to_id.get(edge.target_concept)
            if src_id and tgt_id and src_id != tgt_id:
                store.save_edge(src_id, tgt_id, edge.relation, edge.weight)
                saved += 1

        self.result = saved
        self._report_progress(1.0, f"Graph built: {saved} edges")
        bus.publish(GRAPH_UPDATED, {"topic": self.topic, "edges": saved})
