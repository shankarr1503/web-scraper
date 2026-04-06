"""
Professor Actor — generates mastery-level course content section by section.

KEY DESIGN: Fully resumable.
  • Curriculum map saved first — browsable immediately
  • Each section saved to DB as soon as it's generated
  • Can be stopped mid-way and resumed (already-done sections are skipped)
  • Works within free-tier API quota (20 req/day)
"""
from __future__ import annotations

from .base_actor import BaseActor
from app.core.event_bus import bus

PROFESSOR_SECTION_READY = "professor.section_ready"
PROFESSOR_COURSE_READY  = "professor.course_ready"


class ProfessorActor(BaseActor):
    """
    result: int — professor_course id
    """

    def __init__(self, topic: str, resume_course_id: int | None = None) -> None:
        super().__init__(name=f"Professor: {topic[:40]}")
        self.topic            = topic
        self.resume_course_id = resume_course_id

    def run(self) -> None:
        from app.ai.professor_ai import ProfessorAI
        from app.storage.professor_store import ProfessorStore

        ai    = ProfessorAI()
        store = ProfessorStore()

        # ── Resume or create new ──────────────────────────────────────────
        if self.resume_course_id:
            course = store.get_course(self.resume_course_id)
            if not course:
                self.resume_course_id = None

        if not self.resume_course_id:
            self._report_progress(0.02, "Mapping complete curriculum…")
            try:
                curriculum = ai.map_curriculum(self.topic)
            except RuntimeError as exc:
                raise RuntimeError(str(exc)) from exc
            if not curriculum:
                raise RuntimeError(
                    "Curriculum mapping returned empty data.\n"
                    "This usually means the API key is invalid or the model returned "
                    "a non-JSON response.\n"
                    "Try: Settings → switch Model to 'gemini-1.5-flash' → Test Connection."
                )

            title      = curriculum.get("title", f"Complete Mastery: {self.topic}")
            course_id  = store.create_course(self.topic, title, curriculum)
            subject_type = curriculum.get("subject_type", "general")
        else:
            course    = store.get_course(self.resume_course_id)
            course_id = course["id"]
            curriculum = course["curriculum"]
            subject_type = curriculum.get("subject_type", "general")
            self._report_progress(0.05, f"Resuming: {course.get('title', self.topic)}")

        if self.is_cancelled:
            return

        bus.publish(PROFESSOR_COURSE_READY, {
            "course_id": course_id,
            "topic":     self.topic,
            "status":    "curriculum_ready",
        })

        # ── Generate sections one by one ──────────────────────────────────
        chapters = curriculum.get("chapters", [])
        flat_sections = []
        for ci, ch in enumerate(chapters):
            for si, sec_title in enumerate(ch.get("sections", [])):
                flat_sections.append((ci, si, ch.get("title", ""), sec_title))

        total = len(flat_sections)
        if total == 0:
            return

        # Count how many are already done
        already_done = store.count_generated(course_id)
        remaining    = total - already_done

        self._report_progress(
            0.05 + (already_done / total) * 0.90,
            f"Resuming from section {already_done + 1}/{total} ({remaining} remaining)…"
        )

        prev_section_title = ""
        generated = already_done
        is_first  = (already_done == 0)

        for flat_idx, (ci, si, ch_title, sec_title) in enumerate(flat_sections):
            if self.is_cancelled:
                store.update_course_progress(course_id, generated, "paused")
                return

            # Skip already-generated sections
            if store.is_section_done(course_id, ci, si):
                prev_section_title = sec_title
                continue

            section_num = f"{ci+1}.{si+1}"
            pct = 0.05 + (flat_idx / total) * 0.92
            self._report_progress(
                pct,
                f"[{section_num}] Generating: {sec_title[:50]}…"
            )

            section = ai.generate_section(
                topic=self.topic,
                subject_type=subject_type,
                chapter_title=ch_title,
                section_title=sec_title,
                section_number=section_num,
                prev_section=prev_section_title,
                is_first=is_first,
            )
            is_first = False

            # Save immediately — readable right away
            store.save_section(course_id, ci, si, section)
            generated += 1
            store.update_course_progress(course_id, generated,
                                          "ready" if generated == total else "generating")

            bus.publish(PROFESSOR_SECTION_READY, {
                "course_id":     course_id,
                "chapter_idx":   ci,
                "section_idx":   si,
                "section_title": sec_title,
                "chapter_title": ch_title,
                "generated":     generated,
                "total":         total,
                "section_number": section_num,
            })

            prev_section_title = sec_title

        if not self.is_cancelled:
            store.update_course_progress(course_id, generated, "ready")
            self.result = course_id
            self._report_progress(1.0,
                f"✓ Complete! {generated} sections · Professor-level mastery content ready")
            bus.publish(PROFESSOR_COURSE_READY, {
                "course_id": course_id,
                "topic":     self.topic,
                "status":    "complete",
                "total":     generated,
            })
