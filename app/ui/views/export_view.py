"""
Export View — select project and export to Word or PDF.
"""
from __future__ import annotations

import os
from pathlib import Path
import customtkinter as ctk

from app.ui.theme import FONTS
from app.core.event_bus import bus, ACTOR_COMPLETED, ACTOR_FAILED
from app.core.settings import settings
from app.storage.project_store import ProjectStore
from app.actors.actor_registry import registry
from app.actors.export_actor import ExportActor


class ExportView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate  = navigate_fn
        self._actor_id  = ""
        self._build()
        bus.subscribe(ACTOR_COMPLETED, self._on_completed)
        bus.subscribe(ACTOR_FAILED,    self._on_failed)

    def _build(self) -> None:
        ctk.CTkLabel(self, text="📤  Export Project", font=FONTS["heading_xl"]).pack(
            anchor="w", padx=20, pady=(20,4)
        )
        ctk.CTkLabel(
            self,
            text="Export your course or book to a professionally styled Word document or PDF.",
            font=FONTS["body"], text_color="gray60",
        ).pack(anchor="w", padx=20, pady=(0,16))

        # ── Project selector ──────────────────────────────────────────────
        sel_frame = ctk.CTkFrame(self, corner_radius=10)
        sel_frame.pack(fill="x", padx=20, pady=(0,12))

        ctk.CTkLabel(sel_frame, text="Select Project", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(12,4)
        )
        self._project_list = ctk.CTkScrollableFrame(sel_frame, height=200)
        self._project_list.pack(fill="x", padx=8, pady=(0,8))
        self._selected_id: int = -1
        self._load_projects()

        ctk.CTkButton(sel_frame, text="↻ Refresh", height=28, width=90,
                      command=self._load_projects).pack(anchor="e", padx=12, pady=(0,12))

        # ── Export options ────────────────────────────────────────────────
        opts_frame = ctk.CTkFrame(self, corner_radius=10)
        opts_frame.pack(fill="x", padx=20, pady=(0,12))

        ctk.CTkLabel(opts_frame, text="Export Options", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(12,4)
        )
        row = ctk.CTkFrame(opts_frame, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0,8))

        ctk.CTkLabel(row, text="Format:", font=FONTS["body_sm"]).pack(side="left")
        self._fmt_var = ctk.StringVar(value="docx")
        ctk.CTkRadioButton(row, text="Word (.docx)", variable=self._fmt_var, value="docx").pack(side="left", padx=12)
        ctk.CTkRadioButton(row, text="PDF (.pdf)",   variable=self._fmt_var, value="pdf").pack(side="left", padx=4)

        ctk.CTkLabel(opts_frame, text="Output Directory:", font=FONTS["body_sm"]).pack(
            anchor="w", padx=12
        )
        dir_row = ctk.CTkFrame(opts_frame, fg_color="transparent")
        dir_row.pack(fill="x", padx=12, pady=(0,12))

        default_dir = settings.get("export_path") or str(Path.home() / "Desktop")
        self._output_dir_var = ctk.StringVar(value=default_dir)
        ctk.CTkEntry(dir_row, textvariable=self._output_dir_var, width=360).pack(side="left")
        ctk.CTkButton(dir_row, text="Browse…", width=80, height=28,
                      command=self._browse_dir).pack(side="left", padx=8)

        # ── Master book export ────────────────────────────────────────────
        mb_frame = ctk.CTkFrame(self, corner_radius=10)
        mb_frame.pack(fill="x", padx=20, pady=(0,12))
        ctk.CTkLabel(mb_frame, text="Knowledge OS — Master Books",
                     font=FONTS["heading_sm"]).pack(anchor="w", padx=12, pady=(12,4))
        self._mb_list_frame = ctk.CTkScrollableFrame(mb_frame, height=110)
        self._mb_list_frame.pack(fill="x", padx=8, pady=(0,4))
        self._selected_book_id: int = -1
        self._load_master_books()
        ctk.CTkButton(
            mb_frame, text="📄 Export Master Book (.docx)", height=34,
            command=self._export_master_book,
        ).pack(anchor="w", padx=12, pady=(0,12))

        # ── Export button ─────────────────────────────────────────────────
        ctk.CTkButton(
            self, text="📤 Export Project Now", height=42, fg_color="#1D4ED8",
            font=FONTS["heading_sm"], command=self._export,
        ).pack(padx=20, pady=(0,8), fill="x")

        self._status_lbl = ctk.CTkLabel(self, text="", font=FONTS["body"], text_color="gray60")
        self._status_lbl.pack(pady=(0,12))

    # ── Project list ──────────────────────────────────────────────────────

    def _load_projects(self) -> None:
        for w in self._project_list.winfo_children():
            w.destroy()
        self._selected_id = -1
        try:
            projects = ProjectStore().list_projects(limit=30)
        except Exception:
            projects = []
        if not projects:
            ctk.CTkLabel(self._project_list, text="No projects found.",
                         font=FONTS["body_sm"], text_color="gray50").pack(pady=8)
            return
        for proj in projects:
            icon  = "📚" if proj.type == "course" else "📖"
            is_sel = proj.id == self._selected_id
            btn = ctk.CTkButton(
                self._project_list,
                text=f"  {icon} {proj.title}  [{proj.domain.replace('_',' ')}]",
                anchor="w", height=32, corner_radius=6, font=FONTS["body_sm"],
                fg_color=("gray80","gray25") if is_sel else "transparent",
                hover_color=("gray75","gray30"),
                command=lambda pid=proj.id: self._select_project(pid),
            )
            btn.pack(fill="x", padx=4, pady=2)

    def _select_project(self, project_id: int) -> None:
        self._selected_id = project_id
        self._load_projects()   # re-render to show selection
        self._status_lbl.configure(text=f"Project #{project_id} selected.", text_color="gray60")

    # ── Browse ────────────────────────────────────────────────────────────

    def _browse_dir(self) -> None:
        import tkinter.filedialog as fd
        chosen = fd.askdirectory(initialdir=self._output_dir_var.get())
        if chosen:
            self._output_dir_var.set(chosen)

    # ── Export ────────────────────────────────────────────────────────────

    def _export(self) -> None:
        if self._selected_id < 0:
            self._status_lbl.configure(text="⚠ Please select a project.", text_color="#F59E0B")
            return
        output_dir = self._output_dir_var.get().strip()
        if not output_dir:
            output_dir = str(Path.home() / "Desktop")

        actor = ExportActor(
            project_id=self._selected_id,
            fmt=self._fmt_var.get(),
            output_dir=output_dir,
        )
        self._actor_id = actor.actor_id
        registry.submit(actor)
        self._status_lbl.configure(text="⏳ Exporting…", text_color="#3B82F6")

    # ── Callbacks ─────────────────────────────────────────────────────────

    def _on_completed(self, data: dict) -> None:
        if data.get("actor_id") != self._actor_id:
            return
        path = data.get("result","")
        self.after(0, self._status_lbl.configure, {
            "text":       f"✓ Exported to: {path}",
            "text_color": "#22C55E",
        })
        # Offer to open file
        if path:
            self.after(0, self._offer_open, path)

    def _on_failed(self, data: dict) -> None:
        if data.get("actor_id") == self._actor_id:
            self.after(0, self._status_lbl.configure, {
                "text":       f"✗ Export failed: {data.get('error','')}",
                "text_color": "#EF4444",
            })

    def _load_master_books(self) -> None:
        for w in self._mb_list_frame.winfo_children():
            w.destroy()
        try:
            from app.storage.knowledge_store import KnowledgeStore
            books = KnowledgeStore().list_master_books()
        except Exception:
            books = []
        if not books:
            ctk.CTkLabel(self._mb_list_frame, text="No master books yet. Run Knowledge OS first.",
                         font=FONTS["body_sm"], text_color="gray50").pack(pady=4)
            return
        for book in books[:10]:
            is_sel = book["id"] == self._selected_book_id
            btn = ctk.CTkButton(
                self._mb_list_frame,
                text=f"  🧠 {book['title'][:36]}  [score {book.get('quality_score',0):.1f}]",
                anchor="w", height=30, corner_radius=6, font=FONTS["body_sm"],
                fg_color=("gray80","gray25") if is_sel else "transparent",
                hover_color=("gray75","gray30"),
                command=lambda bid=book["id"]: self._select_book(bid),
            )
            btn.pack(fill="x", padx=4, pady=1)

    def _select_book(self, book_id: int) -> None:
        self._selected_book_id = book_id
        self._load_master_books()
        self._status_lbl.configure(text=f"Master book #{book_id} selected.", text_color="gray60")

    def _export_master_book(self) -> None:
        if self._selected_book_id < 0:
            self._status_lbl.configure(text="⚠ Select a master book first.", text_color="#F59E0B")
            return
        from tkinter import filedialog
        from app.storage.knowledge_store import KnowledgeStore
        book = KnowledgeStore().get_master_book(self._selected_book_id)
        if not book:
            self._status_lbl.configure(text="⚠ Book not found.", text_color="#EF4444")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
            initialfile=f"{book['title']}.docx",
        )
        if not path:
            return
        try:
            from app.export.word_exporter import export_master_book
            export_master_book(book, path)
            self._status_lbl.configure(text=f"✓ Exported: {path}", text_color="#22C55E")
            self._offer_open(path)
        except Exception as exc:
            self._status_lbl.configure(text=f"✗ Export failed: {exc}", text_color="#EF4444")

    def _offer_open(self, path: str) -> None:
        if ctk.CTkMessagebox:
            pass  # not available in all versions
        try:
            os.startfile(path)   # Windows: open in default app
        except Exception:
            pass
