"""
Export Actor — converts a project to Word (.docx) or PDF in a background thread.
"""
from __future__ import annotations

from pathlib import Path

from app.storage.project_store import ProjectStore
from .base_actor import BaseActor


class ExportActor(BaseActor):
    """
    result: str — path to the exported file
    """

    def __init__(
        self,
        project_id: int,
        fmt:        str,   # "docx" | "pdf"
        output_dir: str,
    ) -> None:
        super().__init__(name=f"Export {fmt.upper()}")
        self.project_id = project_id
        self.fmt        = fmt.lower()
        self.output_dir = output_dir

    def run(self) -> None:
        self._report_progress(0.05, "Loading project…")
        store = ProjectStore()

        # Try course first, then book
        project = store.get_course_project(self.project_id)
        ptype   = "course"
        if project is None:
            project = store.get_book_project(self.project_id)
            ptype   = "book"
        if project is None:
            raise ValueError(f"Project {self.project_id} not found.")

        self._report_progress(0.15, f"Exporting {ptype} as {self.fmt.upper()}…")

        from app.export.word_exporter import WordExporter
        from app.export.pdf_exporter  import PdfExporter

        safe_title = "".join(c for c in project.title if c.isalnum() or c in " _-")[:50]
        filename   = f"{safe_title}.{self.fmt}"
        output_path = str(Path(self.output_dir) / filename)

        if self.fmt == "docx":
            exporter = WordExporter(project, output_path)
        else:
            exporter = PdfExporter(project, output_path)

        self._report_progress(0.30, "Building document…")
        output_path = exporter.export()

        self._report_progress(0.95, "Recording export history…")
        store.record_export(self.project_id, self.fmt, output_path)

        self.result = output_path
