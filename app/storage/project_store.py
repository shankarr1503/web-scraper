"""
CRUD layer for Course and Book projects stored in projects.db.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, List, Optional

from app.core.database import get_projects_conn


# ── Data models ────────────────────────────────────────────────────────────

@dataclass
class ProjectSummary:
    id:         int
    title:      str
    domain:     str
    type:       str   # 'course' | 'book'
    status:     str
    updated_at: str


@dataclass
class ModuleRecord:
    id:          int
    project_id:  int
    order_index: int
    title:       str
    content:     dict = field(default_factory=dict)   # parsed from content_json


@dataclass
class ChapterRecord:
    id:          int
    project_id:  int
    order_index: int
    title:       str
    content:     dict = field(default_factory=dict)


@dataclass
class CourseProject:
    id:                  int
    title:               str
    domain:              str
    description:         str
    target_level:        str
    learning_objectives: List[str]
    modules:             List[ModuleRecord]
    type:                str = "course"
    status:              str = "draft"


@dataclass
class BookProject:
    id:          int
    title:       str
    domain:      str
    description: str
    author:      str
    publisher:   str
    edition:     str
    chapters:    List[ChapterRecord]
    type:        str = "book"
    status:      str = "draft"


# ── Store ─────────────────────────────────────────────────────────────────

class ProjectStore:
    """Singleton — call ProjectStore() to get the shared instance."""

    _instance: "ProjectStore | None" = None

    def __new__(cls) -> "ProjectStore":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # ── Projects ──────────────────────────────────────────────────────────

    def create_project(
        self,
        title:       str,
        domain:      str,
        ptype:       str,
        description: str = "",
    ) -> int:
        conn = get_projects_conn()
        cur  = conn.execute(
            "INSERT INTO projects (title, domain, type, description) VALUES (?,?,?,?)",
            (title, domain, ptype, description),
        )
        conn.commit()
        return cur.lastrowid

    def list_projects(self, limit: int = 50) -> List[ProjectSummary]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id, title, domain, type, status, updated_at "
            "FROM projects ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [ProjectSummary(*r) for r in rows]

    def get_course_project(self, project_id: int) -> Optional[CourseProject]:
        conn = get_projects_conn()
        row  = conn.execute(
            "SELECT id, title, domain, description, status FROM projects WHERE id=? AND type='course'",
            (project_id,),
        ).fetchone()
        if not row:
            return None
        modules  = self._load_modules(project_id)
        meta_row = conn.execute(
            "SELECT value FROM settings WHERE key=?",
            (f"project_{project_id}_meta",),
        ).fetchone()
        meta = json.loads(meta_row[0]) if meta_row else {}
        return CourseProject(
            id=row[0], title=row[1], domain=row[2], description=row[3],
            target_level=meta.get("target_level", "Intermediate"),
            learning_objectives=meta.get("learning_objectives", []),
            modules=modules, status=row[4],
        )

    def get_book_project(self, project_id: int) -> Optional[BookProject]:
        conn = get_projects_conn()
        row  = conn.execute(
            "SELECT id, title, domain, description, status FROM projects WHERE id=? AND type='book'",
            (project_id,),
        ).fetchone()
        if not row:
            return None
        chapters = self._load_chapters(project_id)
        meta_row = conn.execute(
            "SELECT value FROM settings WHERE key=?",
            (f"project_{project_id}_meta",),
        ).fetchone()
        meta = json.loads(meta_row[0]) if meta_row else {}
        return BookProject(
            id=row[0], title=row[1], domain=row[2], description=row[3],
            author=meta.get("author", ""), publisher=meta.get("publisher", ""),
            edition=meta.get("edition", "1st"), chapters=chapters, status=row[4],
        )

    def delete_project(self, project_id: int) -> None:
        conn = get_projects_conn()
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
        conn.commit()

    def touch_project(self, project_id: int) -> None:
        conn = get_projects_conn()
        conn.execute(
            "UPDATE projects SET updated_at=datetime('now') WHERE id=?", (project_id,)
        )
        conn.commit()

    # ── Modules ───────────────────────────────────────────────────────────

    def save_module(
        self,
        project_id:  int,
        order_index: int,
        title:       str,
        content:     dict,
        module_id:   Optional[int] = None,
    ) -> int:
        conn = get_projects_conn()
        data = json.dumps(content)
        if module_id:
            conn.execute(
                "UPDATE modules SET order_index=?, title=?, content_json=?, updated_at=datetime('now') WHERE id=?",
                (order_index, title, data, module_id),
            )
            conn.commit()
            self.touch_project(project_id)
            return module_id
        cur = conn.execute(
            "INSERT INTO modules (project_id, order_index, title, content_json) VALUES (?,?,?,?)",
            (project_id, order_index, title, data),
        )
        conn.commit()
        self.touch_project(project_id)
        return cur.lastrowid

    def _load_modules(self, project_id: int) -> List[ModuleRecord]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id, project_id, order_index, title, content_json "
            "FROM modules WHERE project_id=? ORDER BY order_index",
            (project_id,),
        ).fetchall()
        return [
            ModuleRecord(
                id=r[0], project_id=r[1], order_index=r[2],
                title=r[3], content=json.loads(r[4] or "{}"),
            )
            for r in rows
        ]

    # ── Chapters ──────────────────────────────────────────────────────────

    def save_chapter(
        self,
        project_id:  int,
        order_index: int,
        title:       str,
        content:     dict,
        chapter_id:  Optional[int] = None,
    ) -> int:
        conn = get_projects_conn()
        data = json.dumps(content)
        if chapter_id:
            conn.execute(
                "UPDATE chapters SET order_index=?, title=?, content_json=?, updated_at=datetime('now') WHERE id=?",
                (order_index, title, data, chapter_id),
            )
            conn.commit()
            self.touch_project(project_id)
            return chapter_id
        cur = conn.execute(
            "INSERT INTO chapters (project_id, order_index, title, content_json) VALUES (?,?,?,?)",
            (project_id, order_index, title, data),
        )
        conn.commit()
        self.touch_project(project_id)
        return cur.lastrowid

    def _load_chapters(self, project_id: int) -> List[ChapterRecord]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id, project_id, order_index, title, content_json "
            "FROM chapters WHERE project_id=? ORDER BY order_index",
            (project_id,),
        ).fetchall()
        return [
            ChapterRecord(
                id=r[0], project_id=r[1], order_index=r[2],
                title=r[3], content=json.loads(r[4] or "{}"),
            )
            for r in rows
        ]

    # ── Citations ─────────────────────────────────────────────────────────

    def save_citation(self, project_id: int, citation: dict) -> int:
        conn = get_projects_conn()
        cur  = conn.execute(
            """INSERT INTO citations
               (project_id, source_url, title, authors, year, formatted_apa, formatted_ieee, formatted_mla)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                project_id,
                citation.get("url", ""),
                citation.get("title", ""),
                citation.get("authors", ""),
                citation.get("year", ""),
                citation.get("apa", ""),
                citation.get("ieee", ""),
                citation.get("mla", ""),
            ),
        )
        conn.commit()
        return cur.lastrowid

    def get_citations(self, project_id: int) -> List[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id, source_url, title, authors, year, formatted_apa, formatted_ieee, formatted_mla "
            "FROM citations WHERE project_id=?",
            (project_id,),
        ).fetchall()
        keys = ("id", "url", "title", "authors", "year", "apa", "ieee", "mla")
        return [dict(zip(keys, r)) for r in rows]

    # ── Export history ────────────────────────────────────────────────────

    def record_export(self, project_id: int, fmt: str, path: str) -> None:
        conn = get_projects_conn()
        conn.execute(
            "INSERT INTO export_history (project_id, format, path) VALUES (?,?,?)",
            (project_id, fmt, path),
        )
        conn.commit()
