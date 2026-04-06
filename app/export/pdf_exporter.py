"""
PDF exporter using reportlab.
Generates bookmarked, styled PDFs with running headers and page numbers.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List

from .styles import (
    PRIMARY, ACCENT, TEXT, LIGHT_BG, FONT_HEADING, FONT_BODY, FONT_MONO,
    FONT_SIZES, hex_to_rgb,
)


def _color(hex_str: str):
    from reportlab.lib.colors import HexColor
    return HexColor(hex_str)


class PdfExporter:
    """Export a CourseProject or BookProject to PDF."""

    def __init__(self, project: Any, output_path: str) -> None:
        self.project     = project
        self.output_path = output_path

    def export(self) -> str:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles    import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units     import inch, cm
        from reportlab.lib           import colors
        from reportlab.platypus      import (
            SimpleDocTemplate, Paragraph, Spacer, PageBreak,
            Table, TableStyle, ListFlowable, ListItem,
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        Path(self.output_path).parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=A4,
            rightMargin=1.25 * inch,
            leftMargin=1.25 * inch,
            topMargin=1.0  * inch,
            bottomMargin=1.0 * inch,
            title=self.project.title,
            author=getattr(self.project, "author", ""),
        )

        styles = self._build_styles()
        story  = self._build_story(styles)

        doc.build(story, onFirstPage=self._add_header_footer,
                  onLaterPages=self._add_header_footer)
        return self.output_path

    # ── Story builders ────────────────────────────────────────────────────

    def _build_story(self, styles) -> List:
        from reportlab.platypus import Paragraph, Spacer, PageBreak
        story = []

        # Cover
        story.append(Spacer(1, 72))
        story.append(Paragraph(self.project.title, styles["CoverTitle"]))
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            self.project.domain.replace("_", " ").title(), styles["CoverSubtitle"]
        ))
        if self.project.description:
            story.append(Spacer(1, 12))
            story.append(Paragraph(self.project.description, styles["Body"]))
        story.append(PageBreak())

        if self.project.type == "course":
            self._add_course_content(story, styles)
        else:
            self._add_book_content(story, styles)

        return story

    def _add_course_content(self, story: List, styles) -> None:
        from reportlab.platypus import Paragraph, Spacer, PageBreak
        for module in self.project.modules:
            c = module.content
            story.append(Paragraph(
                f"Module {module.order_index + 1}: {module.title}", styles["H1"]
            ))
            story.append(Spacer(1, 6))

            if c.get("introduction"):
                story.append(Paragraph(c["introduction"], styles["Body"]))
                story.append(Spacer(1, 6))

            for section in c.get("sections", []):
                if section.get("title"):
                    story.append(Paragraph(section["title"], styles["H2"]))
                if section.get("content"):
                    for block in section["content"].split("\n\n"):
                        story.append(Paragraph(self._clean(block), styles["Body"]))
                        story.append(Spacer(1, 3))

            if c.get("summary"):
                story.append(Paragraph("Summary", styles["H2"]))
                story.append(Paragraph(c["summary"], styles["Body"]))

            story.append(PageBreak())

    def _add_book_content(self, story: List, styles) -> None:
        from reportlab.platypus import Paragraph, Spacer, PageBreak
        for chapter in self.project.chapters:
            if chapter.title == "__meta__":
                self._add_glossary(story, styles, chapter.content)
                continue
            c = chapter.content
            story.append(Paragraph(
                f"Chapter {chapter.order_index + 1}: {chapter.title}", styles["H1"]
            ))

            if c.get("introduction"):
                story.append(Paragraph(c["introduction"], styles["Body"]))
                story.append(Spacer(1, 6))

            for section in c.get("sections", []):
                if section.get("title"):
                    story.append(Paragraph(section["title"], styles["H2"]))
                if section.get("content"):
                    for block in section["content"].split("\n\n"):
                        story.append(Paragraph(self._clean(block), styles["Body"]))
                        story.append(Spacer(1, 3))

            if c.get("summary"):
                story.append(Paragraph("Chapter Summary", styles["H2"]))
                story.append(Paragraph(c["summary"], styles["Body"]))

            if c.get("review_questions"):
                story.append(Paragraph("Review Questions", styles["H2"]))
                for j, q in enumerate(c["review_questions"], 1):
                    story.append(Paragraph(f"{j}. {q}", styles["Body"]))

            story.append(PageBreak())

    def _add_glossary(self, story: List, styles, meta: dict) -> None:
        from reportlab.platypus import Paragraph, Spacer
        if meta.get("preface"):
            story.append(Paragraph("Preface", styles["H1"]))
            story.append(Paragraph(meta["preface"], styles["Body"]))
            story.append(Spacer(1, 12))
        if meta.get("glossary"):
            story.append(Paragraph("Glossary", styles["H1"]))
            for entry in sorted(meta["glossary"], key=lambda e: e.get("term", "")):
                story.append(Paragraph(
                    f"<b>{entry.get('term','')}</b>: {entry.get('definition','')}",
                    styles["Body"],
                ))
                story.append(Spacer(1, 3))

    # ── Styles ────────────────────────────────────────────────────────────

    def _build_styles(self) -> dict:
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums  import TA_CENTER, TA_LEFT
        from reportlab.lib.units  import pt

        primary_c = _color(PRIMARY)
        accent_c  = _color(ACCENT)
        text_c    = _color(TEXT)

        return {
            "CoverTitle": ParagraphStyle(
                "CoverTitle", fontName="Helvetica-Bold",
                fontSize=28, leading=34, textColor=primary_c, alignment=TA_CENTER,
            ),
            "CoverSubtitle": ParagraphStyle(
                "CoverSubtitle", fontName="Helvetica",
                fontSize=16, leading=20, textColor=accent_c, alignment=TA_CENTER,
            ),
            "H1": ParagraphStyle(
                "H1", fontName="Helvetica-Bold",
                fontSize=FONT_SIZES["h1"], leading=28, textColor=primary_c,
                spaceAfter=6, spaceBefore=12,
            ),
            "H2": ParagraphStyle(
                "H2", fontName="Helvetica-Bold",
                fontSize=FONT_SIZES["h2"], leading=22, textColor=accent_c,
                spaceAfter=4, spaceBefore=8,
            ),
            "H3": ParagraphStyle(
                "H3", fontName="Helvetica-Bold",
                fontSize=FONT_SIZES["h3"], leading=18, textColor=text_c,
                spaceAfter=4, spaceBefore=6,
            ),
            "Body": ParagraphStyle(
                "Body", fontName="Helvetica",
                fontSize=FONT_SIZES["body"], leading=15, textColor=text_c,
            ),
            "Code": ParagraphStyle(
                "Code", fontName="Courier",
                fontSize=FONT_SIZES["code"], leading=12, textColor=text_c,
                backColor=_color(LIGHT_BG), leftIndent=12,
            ),
        }

    # ── Page template ─────────────────────────────────────────────────────

    def _add_header_footer(self, canvas, doc) -> None:
        from reportlab.lib.units import inch
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(_color(TEXT))
        # Header
        canvas.drawString(inch, doc.pagesize[1] - 0.6 * inch, self.project.title)
        canvas.drawRightString(
            doc.pagesize[0] - inch, doc.pagesize[1] - 0.6 * inch,
            self.project.domain.replace("_", " ").title(),
        )
        # Footer
        canvas.drawCentredString(doc.pagesize[0] / 2, 0.5 * inch, str(doc.page))
        canvas.restoreState()

    # ── Utilities ─────────────────────────────────────────────────────────

    @staticmethod
    def _clean(text: str) -> str:
        """Convert markdown to reportlab XML-safe markup."""
        # 1. Strip heading markers
        text = re.sub(r'#+\s*', '', text)
        # 2. Escape XML special chars BEFORE injecting tags
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        # 3. Convert **bold** and `code` to reportlab inline markup
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        text = re.sub(r'`(.+?)`', r'<font name="Courier">\1</font>', text)
        return text
