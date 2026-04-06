"""
Professor Store — section-by-section storage for Professor AI courses.
Supports resumable generation: each section saved immediately after generation.
"""
from __future__ import annotations

import json
from app.core.database import get_projects_conn


class ProfessorStore:

    # ── Courses ───────────────────────────────────────────────────────────

    def create_course(self, topic: str, title: str, curriculum: dict) -> int:
        conn = get_projects_conn()
        subject_type  = curriculum.get("subject_type", "general")
        total_sections = sum(
            len(ch.get("sections", []))
            for ch in curriculum.get("chapters", [])
        )
        cur = conn.execute(
            """
            INSERT INTO professor_courses
                (topic, title, tagline, overview, subject_type,
                 curriculum_json, total_sections, generated_sections, status)
            VALUES (?,?,?,?,?,?,?,0,'generating')
            """,
            (
                topic,
                title,
                curriculum.get("tagline", ""),
                curriculum.get("overview", ""),
                subject_type,
                json.dumps(curriculum),
                total_sections,
            ),
        )
        conn.commit()
        return cur.lastrowid

    def update_course_progress(self, course_id: int,
                               generated: int, status: str = "generating") -> None:
        conn = get_projects_conn()
        conn.execute(
            "UPDATE professor_courses SET generated_sections=?, status=?, "
            "updated_at=datetime('now') WHERE id=?",
            (generated, status, course_id),
        )
        conn.commit()

    def list_courses(self) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT id,topic,title,tagline,subject_type,total_sections,"
            "generated_sections,status,created_at,updated_at "
            "FROM professor_courses ORDER BY updated_at DESC"
        ).fetchall()
        keys = ["id","topic","title","tagline","subject_type","total_sections",
                "generated_sections","status","created_at","updated_at"]
        return [dict(zip(keys, r)) for r in rows]

    def get_course(self, course_id: int) -> dict | None:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT * FROM professor_courses WHERE id=?", (course_id,)
        ).fetchone()
        if not row:
            return None
        keys = ["id","topic","title","tagline","overview","subject_type",
                "curriculum_json","total_sections","generated_sections",
                "status","created_at","updated_at"]
        d = dict(zip(keys, row))
        d["curriculum"] = json.loads(d.pop("curriculum_json") or "{}")
        return d

    def get_incomplete_course(self, topic: str) -> dict | None:
        """Find an unfinished course for the same topic (for resuming)."""
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT id FROM professor_courses WHERE topic=? AND status='generating' "
            "ORDER BY updated_at DESC LIMIT 1",
            (topic,)
        ).fetchone()
        if row:
            return self.get_course(row[0])
        return None

    # ── Sections ──────────────────────────────────────────────────────────

    def save_section(self, course_id: int, chapter_idx: int, section_idx: int,
                     section) -> int:
        """Save one generated section. Returns row id."""
        conn = get_projects_conn()
        d = section.to_dict() if hasattr(section, "to_dict") else section
        cur = conn.execute(
            """
            INSERT OR REPLACE INTO professor_sections
                (course_id, chapter_idx, section_idx, chapter_title,
                 section_title, section_number, content_json)
            VALUES (?,?,?,?,?,?,?)
            """,
            (
                course_id, chapter_idx, section_idx,
                d.get("chapter_title", ""),
                d.get("section_title", ""),
                d.get("section_number", ""),
                json.dumps(d),
            ),
        )
        conn.commit()
        return cur.lastrowid

    def get_section(self, course_id: int,
                    chapter_idx: int, section_idx: int) -> dict | None:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT content_json FROM professor_sections "
            "WHERE course_id=? AND chapter_idx=? AND section_idx=?",
            (course_id, chapter_idx, section_idx),
        ).fetchone()
        if not row:
            return None
        return json.loads(row[0] or "{}")

    def get_all_sections(self, course_id: int) -> list[dict]:
        conn = get_projects_conn()
        rows = conn.execute(
            "SELECT chapter_idx, section_idx, chapter_title, section_title, content_json "
            "FROM professor_sections WHERE course_id=? "
            "ORDER BY chapter_idx, section_idx",
            (course_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = json.loads(r[4] or "{}")
            d["_chapter_idx"] = r[0]
            d["_section_idx"] = r[1]
            result.append(d)
        return result

    def count_generated(self, course_id: int) -> int:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT COUNT(*) FROM professor_sections WHERE course_id=?",
            (course_id,)
        ).fetchone()
        return row[0] if row else 0

    def is_section_done(self, course_id: int,
                        chapter_idx: int, section_idx: int) -> bool:
        conn = get_projects_conn()
        row = conn.execute(
            "SELECT id FROM professor_sections "
            "WHERE course_id=? AND chapter_idx=? AND section_idx=?",
            (course_id, chapter_idx, section_idx),
        ).fetchone()
        return row is not None
