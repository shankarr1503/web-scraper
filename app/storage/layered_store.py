"""
Layered Knowledge Store — CRUD for layered_documents table.
"""
from __future__ import annotations

import json
from app.core.database import get_projects_conn


class LayeredStore:
    """Persistence for Layered Knowledge Engine documents."""

    def create(self, topic: str, title: str) -> int:
        """Create a placeholder document record. Returns id."""
        conn = get_projects_conn()
        cur = conn.execute(
            "INSERT INTO layered_documents (topic, title, content_json, status) VALUES (?,?,?,?)",
            (topic, title, "{}", "generating"),
        )
        conn.commit()
        return cur.lastrowid

    def save(self, doc_id: int, content: dict, quality_score: float,
             section_count: int, status: str = "ready") -> None:
        conn = get_projects_conn()
        conn.execute(
            """
            UPDATE layered_documents
            SET content_json=?, quality_score=?, section_count=?,
                status=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (json.dumps(content), quality_score, section_count, status, doc_id),
        )
        conn.commit()

    def list(self) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id,topic,title,quality_score,section_count,status,created_at,updated_at "
            "FROM layered_documents ORDER BY updated_at DESC"
        ).fetchall()
        keys = ["id","topic","title","quality_score","section_count",
                "status","created_at","updated_at"]
        return [dict(zip(keys, r)) for r in rows]

    def get(self, doc_id: int) -> dict | None:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT * FROM layered_documents WHERE id=?", (doc_id,)
        ).fetchone()
        if not row:
            return None
        keys = ["id","topic","title","content_json","quality_score",
                "section_count","status","created_at","updated_at"]
        d = dict(zip(keys, row))
        d["content"] = json.loads(d.pop("content_json") or "{}")
        return d

    def delete(self, doc_id: int) -> None:
        conn = get_projects_conn()
        conn.execute("DELETE FROM layered_documents WHERE id=?", (doc_id,))
        conn.commit()
