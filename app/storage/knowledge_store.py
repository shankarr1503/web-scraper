"""
Knowledge store — CRUD for knowledge_atoms, graph_edges, master_books.
"""
from __future__ import annotations

import json
from typing import Any

from app.core.database import get_projects_conn


class KnowledgeStore:
    """Thread-safe storage for the Knowledge OS."""

    # ── Atoms ─────────────────────────────────────────────────────────────

    def save_atom(self, topic: str, atom) -> int:
        """Insert or skip duplicate atom (by embedding_hash). Returns row id."""
        conn = get_projects_conn()
        deps = json.dumps(atom.dependencies)
        apps = json.dumps(atom.applications)
        # skip exact duplicates
        existing = conn.execute(
            "SELECT id FROM knowledge_atoms WHERE embedding_hash=?",
            (atom.embedding_hash,)
        ).fetchone()
        if existing:
            return existing[0]
        cur = conn.execute(
            """
            INSERT INTO knowledge_atoms
                (topic, concept, definition, formula, latex,
                 dependencies, applications, source_url, quality_score, embedding_hash)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (topic, atom.concept, atom.definition, atom.formula, atom.latex,
             deps, apps, atom.source_url, atom.quality_score, atom.embedding_hash)
        )
        conn.commit()
        return cur.lastrowid

    def get_atoms(self, topic: str) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT * FROM knowledge_atoms WHERE topic=? ORDER BY id",
            (topic,)
        ).fetchall()
        return [self._row_to_atom_dict(r) for r in rows]

    def get_all_topics(self) -> list[str]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT DISTINCT topic FROM knowledge_atoms ORDER BY topic"
        ).fetchall()
        return [r[0] for r in rows]

    def delete_atoms_for_topic(self, topic: str) -> None:
        conn = get_projects_conn()
        conn.execute("DELETE FROM knowledge_atoms WHERE topic=?", (topic,))
        conn.commit()

    def _row_to_atom_dict(self, row) -> dict:
        keys = ["id","topic","concept","definition","formula","latex",
                "dependencies","applications","source_url","quality_score",
                "embedding_hash","created_at"]
        d = dict(zip(keys, row))
        d["dependencies"] = json.loads(d.get("dependencies") or "[]")
        d["applications"] = json.loads(d.get("applications") or "[]")
        return d

    # ── Graph edges ───────────────────────────────────────────────────────

    def save_edge(self, source_id: int, target_id: int,
                  relation: str, weight: float = 1.0) -> None:
        conn = get_projects_conn()
        conn.execute(
            """
            INSERT OR IGNORE INTO graph_edges (source_id, target_id, relation, weight)
            VALUES (?,?,?,?)
            """,
            (source_id, target_id, relation, weight)
        )
        conn.commit()

    def get_edges_for_topic(self, topic: str) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            """
            SELECT e.source_id, e.target_id, e.relation, e.weight,
                   s.concept AS source_concept, t.concept AS target_concept
            FROM graph_edges e
            JOIN knowledge_atoms s ON s.id = e.source_id
            JOIN knowledge_atoms t ON t.id = e.target_id
            WHERE s.topic = ?
            """,
            (topic,)
        ).fetchall()
        keys = ["source_id","target_id","relation","weight",
                "source_concept","target_concept"]
        return [dict(zip(keys, r)) for r in rows]

    def get_all_edges(self) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            """
            SELECT e.source_id, e.target_id, e.relation, e.weight,
                   s.concept AS source_concept, t.concept AS target_concept
            FROM graph_edges e
            JOIN knowledge_atoms s ON s.id = e.source_id
            JOIN knowledge_atoms t ON t.id = e.target_id
            """
        ).fetchall()
        keys = ["source_id","target_id","relation","weight",
                "source_concept","target_concept"]
        return [dict(zip(keys, r)) for r in rows]

    # ── Master books ──────────────────────────────────────────────────────

    def create_master_book(self, topic: str, title: str) -> int:
        conn = get_projects_conn()
        cur = conn.execute(
            "INSERT INTO master_books (topic, title, content_json, status) VALUES (?,?,?,?)",
            (topic, title, "{}", "generating")
        )
        conn.commit()
        return cur.lastrowid

    def update_master_book(self, book_id: int, content: dict,
                           quality_score: float, atom_count: int,
                           status: str = "ready") -> None:
        conn = get_projects_conn()
        conn.execute(
            """
            UPDATE master_books
            SET content_json=?, quality_score=?, atom_count=?,
                status=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (json.dumps(content), quality_score, atom_count, status, book_id)
        )
        conn.commit()

    def list_master_books(self) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id,topic,title,quality_score,atom_count,status,created_at,updated_at "
            "FROM master_books ORDER BY updated_at DESC"
        ).fetchall()
        keys = ["id","topic","title","quality_score","atom_count",
                "status","created_at","updated_at"]
        return [dict(zip(keys, r)) for r in rows]

    def get_master_book(self, book_id: int) -> dict | None:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT * FROM master_books WHERE id=?", (book_id,)
        ).fetchone()
        if not row:
            return None
        keys = ["id","topic","title","content_json","quality_score",
                "atom_count","status","created_at","updated_at"]
        d = dict(zip(keys, row))
        d["content"] = json.loads(d.pop("content_json") or "{}")
        return d
