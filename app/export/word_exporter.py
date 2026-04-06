"""
Word (.docx) exporter using python-docx.
Generates professionally styled documents for both courses and books.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .styles import (
    PRIMARY, ACCENT, TEXT, LIGHT_BG, FONT_HEADING, FONT_BODY, FONT_MONO,
    FONT_SIZES, MARGIN_TOP, MARGIN_BOTTOM, MARGIN_LEFT, MARGIN_RIGHT,
    hex_to_rgb,
)


def _rgb(hex_color: str):
    from docx.shared import RGBColor
    r, g, b = hex_to_rgb(hex_color)
    return RGBColor(r, g, b)


class WordExporter:
    """Export a CourseProject or BookProject to .docx."""

    def __init__(self, project: Any, output_path: str) -> None:
        self.project     = project
        self.output_path = output_path

    def export(self) -> str:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()
        self._set_margins(doc)
        self._set_default_style(doc)

        if self.project.type == "course":
            self._build_course(doc)
        else:
            self._build_book(doc)

        Path(self.output_path).parent.mkdir(parents=True, exist_ok=True)
        doc.save(self.output_path)
        return self.output_path

    # ── Course layout ─────────────────────────────────────────────────────

    def _build_course(self, doc) -> None:
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(self.project.title)
        run.font.size = Pt(FONT_SIZES["h1"])
        run.font.bold = True
        run.font.color.rgb = _rgb(PRIMARY)

        doc.add_paragraph(f"Domain: {self.project.domain.replace('_', ' ').title()}")
        doc.add_paragraph(f"Level: {getattr(self.project, 'target_level', '')}")
        doc.add_paragraph(self.project.description)
        doc.add_page_break()

        for module in self.project.modules:
            self._add_heading(doc, f"Module {module.order_index + 1}: {module.title}", level=1)
            c = module.content

            if c.get("introduction"):
                doc.add_paragraph(c["introduction"])

            for section in c.get("sections", []):
                if section.get("title"):
                    self._add_heading(doc, section["title"], level=2)
                if section.get("content"):
                    self._add_markdown_text(doc, section["content"])

            if c.get("summary"):
                self._add_heading(doc, "Module Summary", level=2)
                doc.add_paragraph(c["summary"])

            if c.get("exercises"):
                self._add_heading(doc, "Exercises", level=2)
                for j, ex in enumerate(c["exercises"], 1):
                    doc.add_paragraph(f"{j}. {ex['title']} ({ex['difficulty']})", style="List Number")
                    doc.add_paragraph(ex["description"])

            if c.get("quiz_questions"):
                self._add_heading(doc, "Quiz", level=2)
                for j, q in enumerate(c["quiz_questions"], 1):
                    doc.add_paragraph(f"Q{j}: {q['question']}")
                    for k, opt in enumerate(q.get("options", [])):
                        prefix = "✓" if k == q.get("correct_index", 0) else "  "
                        doc.add_paragraph(f"  {prefix} {chr(65+k)}) {opt}", style="List Bullet")

            doc.add_page_break()

    # ── Book layout ───────────────────────────────────────────────────────

    def _build_book(self, doc) -> None:
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        # Title page
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(self.project.title)
        run.font.size = Pt(FONT_SIZES["h1"])
        run.font.bold = True
        run.font.color.rgb = _rgb(PRIMARY)

        if self.project.description:
            doc.add_paragraph(self.project.description)
        if self.project.author:
            doc.add_paragraph(f"By {self.project.author}")
        doc.add_page_break()

        for chapter in self.project.chapters:
            if chapter.title == "__meta__":
                self._write_glossary(doc, chapter.content)
                continue
            self._add_heading(doc, f"Chapter {chapter.order_index + 1}: {chapter.title}", level=1)
            c = chapter.content

            if c.get("introduction"):
                doc.add_paragraph(c["introduction"])

            for section in c.get("sections", []):
                if section.get("title"):
                    self._add_heading(doc, section["title"], level=2)
                if section.get("content"):
                    self._add_markdown_text(doc, section["content"])

            if c.get("key_terms"):
                self._add_heading(doc, "Key Terms", level=2)
                for term in c["key_terms"]:
                    doc.add_paragraph(f"• {term}", style="List Bullet")

            if c.get("summary"):
                self._add_heading(doc, "Chapter Summary", level=2)
                doc.add_paragraph(c["summary"])

            if c.get("review_questions"):
                self._add_heading(doc, "Review Questions", level=2)
                for j, q in enumerate(c["review_questions"], 1):
                    doc.add_paragraph(f"{j}. {q}", style="List Number")

            if c.get("references"):
                self._add_heading(doc, "References", level=2)
                for ref in c["references"]:
                    doc.add_paragraph(f"• {ref}", style="List Bullet")

            doc.add_page_break()

    def _write_glossary(self, doc, meta: dict) -> None:
        if meta.get("preface"):
            self._add_heading(doc, "Preface", level=1)
            doc.add_paragraph(meta["preface"])
            doc.add_page_break()

        glossary = meta.get("glossary", [])
        if glossary:
            self._add_heading(doc, "Glossary", level=1)
            for entry in sorted(glossary, key=lambda e: e.get("term", "")):
                p = doc.add_paragraph()
                run = p.add_run(entry.get("term", "") + ": ")
                run.bold = True
                p.add_run(entry.get("definition", ""))

    # ── Helpers ───────────────────────────────────────────────────────────

    def _add_heading(self, doc, text: str, level: int = 1) -> None:
        from docx.shared import Pt
        h = doc.add_heading(text, level=level)
        run = h.runs[0] if h.runs else h.add_run(text)
        run.font.color.rgb = _rgb(PRIMARY if level == 1 else ACCENT)

    def _add_markdown_text(self, doc, text: str) -> None:
        """Naive markdown → docx: handles **bold**, `code`, and line breaks."""
        for para_text in text.split("\n\n"):
            if para_text.startswith("```"):
                code = re.sub(r"```\w*", "", para_text).strip()
                p = doc.add_paragraph(code, style="No Spacing")
                if p.runs:
                    p.runs[0].font.name = FONT_MONO
            else:
                p = doc.add_paragraph()
                # handle bold spans
                parts = re.split(r'(\*\*[^*]+\*\*)', para_text)
                for part in parts:
                    if part.startswith("**") and part.endswith("**"):
                        run = p.add_run(part[2:-2])
                        run.bold = True
                    else:
                        p.add_run(part)

    def _set_margins(self, doc) -> None:
        from docx.shared import Inches
        for section in doc.sections:
            section.top_margin    = Inches(MARGIN_TOP)
            section.bottom_margin = Inches(MARGIN_BOTTOM)
            section.left_margin   = Inches(MARGIN_LEFT)
            section.right_margin  = Inches(MARGIN_RIGHT)

    def _set_default_style(self, doc) -> None:
        from docx.shared import Pt
        style = doc.styles["Normal"]
        style.font.name = FONT_BODY
        style.font.size = Pt(FONT_SIZES["body"])


# ── Standalone master book export ──────────────────────────────────────────

def export_master_book(book: dict, output_path: str) -> str:
    """Export a master_book dict (from KnowledgeStore.get_master_book) to .docx."""
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    content = book.get("content", {})
    title   = content.get("title") or book.get("title", "Master Knowledge Book")
    topic   = content.get("topic") or book.get("topic", "")

    doc = Document()

    # Apply margins/styles via a throwaway WordExporter
    class _Stub:
        type = "book"
    stub_exporter = WordExporter.__new__(WordExporter)
    stub_exporter.project = _Stub()
    stub_exporter.output_path = output_path
    stub_exporter._set_margins(doc)
    stub_exporter._set_default_style(doc)

    # Title page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.font.size = Pt(FONT_SIZES["h1"])
    run.font.bold = True
    run.font.color.rgb = _rgb(PRIMARY)
    if topic:
        doc.add_paragraph(f"Topic: {topic}")
    doc.add_page_break()

    # Chapters
    chapters = content.get("chapters", [])
    for i, ch in enumerate(chapters, 1):
        ch_title = ch.get("title", f"Chapter {i}")
        stub_exporter._add_heading(doc, f"Chapter {i}: {ch_title}", level=1)

        if ch.get("introduction"):
            doc.add_paragraph(ch["introduction"])

        for section in ch.get("sections", []):
            if section.get("title"):
                stub_exporter._add_heading(doc, section["title"], level=2)
            if section.get("content"):
                stub_exporter._add_markdown_text(doc, section["content"])

        # Formulae
        formulae = ch.get("formulae", [])
        if formulae:
            stub_exporter._add_heading(doc, "Formulae", level=2)
            for fm in formulae:
                p2 = doc.add_paragraph()
                p2.add_run(fm.get("concept", "") + ": ").bold = True
                p2.add_run(fm.get("formula", ""))

        if ch.get("summary"):
            stub_exporter._add_heading(doc, "Summary", level=2)
            doc.add_paragraph(ch["summary"])

        if ch.get("key_terms"):
            stub_exporter._add_heading(doc, "Key Terms", level=2)
            for term in ch["key_terms"]:
                doc.add_paragraph(f"• {term}", style="List Bullet")

        if ch.get("review_questions"):
            stub_exporter._add_heading(doc, "Review Questions", level=2)
            for j, q in enumerate(ch["review_questions"], 1):
                doc.add_paragraph(f"{j}. {q}", style="List Number")

        doc.add_page_break()

    # Exercises
    exercises = content.get("exercises", [])
    if exercises:
        stub_exporter._add_heading(doc, "Practice Problems", level=1)
        for j, ex in enumerate(exercises, 1):
            stub_exporter._add_heading(doc, f"{j}. {ex.get('title','')}", level=2)
            doc.add_paragraph(ex.get("description", ""))
            if ex.get("solution"):
                p3 = doc.add_paragraph()
                p3.add_run("Solution: ").bold = True
                p3.add_run(ex["solution"])
        doc.add_page_break()

    # Quality report
    qr = content.get("quality_report", {})
    if qr:
        stub_exporter._add_heading(doc, "Quality Report", level=1)
        for key in ["overall", "accuracy", "depth", "clarity", "originality"]:
            val = qr.get(key, 0.0)
            doc.add_paragraph(f"{key.title()}: {val:.1f}/10")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    return output_path


# ── Professor course export ────────────────────────────────────────────────

def export_professor_course(course: dict, sections: list, output_path: str) -> str:
    """Export a professor_course + all its sections to a .docx mastery book."""
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    title   = course.get("title", "Mastery Course")
    tagline = course.get("tagline", "")
    overview = course.get("overview", "")

    doc = Document()
    stub = WordExporter.__new__(WordExporter)
    stub.project     = type("P", (), {"type": "book"})()
    stub.output_path = output_path
    stub._set_margins(doc)
    stub._set_default_style(doc)

    # Title page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.font.size = Pt(FONT_SIZES["h1"])
    run.font.bold = True
    run.font.color.rgb = _rgb(PRIMARY)
    if tagline:
        p2 = doc.add_paragraph(tagline)
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if overview:
        doc.add_paragraph(overview)
    doc.add_page_break()

    # Group sections by chapter
    from collections import defaultdict
    by_chapter: dict = defaultdict(list)
    for sec in sections:
        ci = sec.get("_chapter_idx", 0)
        by_chapter[ci].append(sec)

    for ci in sorted(by_chapter.keys()):
        secs = by_chapter[ci]
        if secs:
            ch_title = secs[0].get("chapter_title", f"Chapter {ci+1}")
            stub._add_heading(doc, f"Chapter {ci+1}: {ch_title}", level=1)

        for sec in secs:
            sec_num   = sec.get("section_number", "")
            sec_title = sec.get("section_title", "")
            stub._add_heading(doc, f"{sec_num}  {sec_title}", level=2)

            ordered = [
                ("History & Origin",        "historical_context"),
                ("Simple Understanding",    "concept_simple"),
                ("Deep Understanding",      "concept_deep"),
                ("Expert Layer",            "concept_expert"),
                ("Theory",                  "theory"),
                ("Syntax / Formula",        "syntax_or_formula"),
                ("Math Derivation",         "mathematical_derivation"),
                ("Real-World Application",  "real_world_application"),
                ("Case Study",              "case_study"),
            ]
            for label, key in ordered:
                val = sec.get(key, "")
                if val:
                    p3 = doc.add_paragraph()
                    p3.add_run(f"{label}:  ").bold = True
                    p3.add_run(val)

            # Code examples
            for ex in sec.get("code_examples", []):
                stub._add_heading(doc, f"Example: {ex.get('title','')}", level=3)
                if ex.get("code"):
                    p4 = doc.add_paragraph(ex["code"], style="No Spacing")
                    if p4.runs:
                        p4.runs[0].font.name = FONT_MONO
                if ex.get("output"):
                    doc.add_paragraph(f"Output: {ex['output']}")
                if ex.get("explanation"):
                    doc.add_paragraph(ex["explanation"])

            # Key points
            kp = sec.get("key_points", [])
            if kp:
                stub._add_heading(doc, "Key Points", level=3)
                for point in kp:
                    doc.add_paragraph(f"• {point}", style="List Bullet")

            # Common pitfalls
            cp = sec.get("common_pitfalls", [])
            if cp:
                stub._add_heading(doc, "Common Pitfalls", level=3)
                for pit in cp:
                    doc.add_paragraph(f"✗  {pit}", style="List Bullet")

            # Expert tips
            et = sec.get("expert_tips", [])
            if et:
                stub._add_heading(doc, "Expert Tips", level=3)
                for tip in et:
                    doc.add_paragraph(f"✦  {tip}", style="List Bullet")

            # Practice
            practice_levels = [
                ("Beginner",      "practice_beginner"),
                ("Intermediate",  "practice_intermediate"),
                ("Advanced",      "practice_advanced"),
                ("Expert",        "practice_expert"),
            ]
            if any(sec.get(k) for _, k in practice_levels):
                stub._add_heading(doc, "Practice Problems", level=3)
                for lbl, key in practice_levels:
                    if sec.get(key):
                        p5 = doc.add_paragraph(style="List Number")
                        p5.add_run(f"[{lbl}]  ").bold = True
                        p5.add_run(sec[key])

        doc.add_page_break()

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    return output_path


# ── Layered document export ────────────────────────────────────────────────

def export_layered_document(layered_doc: dict, output_path: str) -> str:
    """Export a layered_document dict (from LayeredStore.get) to .docx."""
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    content = layered_doc.get("content", {})
    title   = content.get("title") or layered_doc.get("title", "Layered Knowledge Document")

    doc = Document()
    stub = WordExporter.__new__(WordExporter)
    stub.project     = type("P", (), {"type": "book"})()
    stub.output_path = output_path
    stub._set_margins(doc)
    stub._set_default_style(doc)

    # ── Title page ────────────────────────────────────────────────────────
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.font.size = Pt(FONT_SIZES["h1"])
    run.font.bold = True
    run.font.color.rgb = _rgb(PRIMARY)

    overview = content.get("overview", "")
    if overview:
        doc.add_paragraph(overview)

    prereqs = content.get("prerequisites", [])
    if prereqs:
        p2 = doc.add_paragraph()
        p2.add_run("Prerequisites: ").bold = True
        p2.add_run(", ".join(prereqs))

    outcomes = content.get("learning_outcomes", [])
    if outcomes:
        stub._add_heading(doc, "Learning Outcomes", level=2)
        for o in outcomes:
            doc.add_paragraph(f"• {o}", style="List Bullet")

    doc.add_page_break()

    # ── Chapters & sections ───────────────────────────────────────────────
    for ci, ch in enumerate(content.get("chapters", []), 1):
        ch_title = ch.get("chapter_title", f"Chapter {ci}")
        stub._add_heading(doc, f"Chapter {ci}: {ch_title}", level=1)

        for si, sec in enumerate(ch.get("sections", []), 1):
            sec_title = sec.get("section_title", f"Section {si}")
            stub._add_heading(doc, f"{ci}.{si}  {sec_title}", level=2)

            # Layer 1 — Simple
            if sec.get("layer_1_simple"):
                p3 = doc.add_paragraph()
                p3.add_run("Layer 1 — Simple: ").bold = True
                p3.add_run(sec["layer_1_simple"])

            # Formula
            if sec.get("formula"):
                p4 = doc.add_paragraph()
                p4.add_run("Formula: ").bold = True
                run_f = p4.add_run(sec["formula"])
                run_f.font.name = FONT_MONO
                if sec.get("formula_explanation"):
                    doc.add_paragraph(sec["formula_explanation"])

            # Layer 2 — Deep
            if sec.get("layer_2_deep"):
                p5 = doc.add_paragraph()
                p5.add_run("Layer 2 — Deep Understanding: ").bold = True
                p5.add_run(sec["layer_2_deep"])

            # Advanced insight
            if sec.get("advanced_insight"):
                p6 = doc.add_paragraph()
                p6.add_run("Advanced Insight: ").bold = True
                p6.add_run(sec["advanced_insight"])

            # Layer 3 — Application
            if sec.get("layer_3_application"):
                p7 = doc.add_paragraph()
                p7.add_run("Layer 3 — Application: ").bold = True
                p7.add_run(sec["layer_3_application"])

            # Example
            if sec.get("example"):
                stub._add_heading(doc, "Example", level=3)
                stub._add_markdown_text(doc, sec["example"])

            # Key points
            kp = sec.get("key_points", [])
            if kp:
                stub._add_heading(doc, "Key Points", level=3)
                for point in kp:
                    doc.add_paragraph(f"• {point}", style="List Bullet")

            # Common mistakes
            cm = sec.get("common_mistakes", [])
            if cm:
                stub._add_heading(doc, "Common Mistakes", level=3)
                for mistake in cm:
                    doc.add_paragraph(f"✗  {mistake}", style="List Bullet")

            # Practice
            practice = sec.get("practice", {})
            if any(practice.get(k) for k in ["basic", "intermediate", "advanced"]):
                stub._add_heading(doc, "Practice Problems", level=3)
                for level_key, level_label in [("basic","Basic"),("intermediate","Intermediate"),("advanced","Advanced")]:
                    if practice.get(level_key):
                        p8 = doc.add_paragraph(style="List Number")
                        p8.add_run(f"[{level_label}]  ").bold = True
                        p8.add_run(practice[level_key])

        doc.add_page_break()

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    return output_path
