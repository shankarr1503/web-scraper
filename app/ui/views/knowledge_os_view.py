"""
Knowledge OS View — Three-panel interface for the AI Knowledge Superintelligence Platform.

Left panel:   Topic input + pipeline controls
Centre panel: Live generation output / master book preview
Right panel:  Quality report + atom/edge stats
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.event_bus import (
    bus, ACTOR_STARTED, ACTOR_PROGRESS, ACTOR_COMPLETED, ACTOR_FAILED,
    ATOMS_UPDATED, GRAPH_UPDATED, BOOK_READY, QUALITY_CHECKED,
)


class KnowledgeOSView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate       = navigate_fn
        self._running_id: str | None = None
        self._book_id: int | None = None
        self._build()
        self._subscribe()

    # ── Build ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=280)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0, minsize=240)
        self.grid_rowconfigure(0, weight=1)

        # Left panel — controls
        left = ctk.CTkScrollableFrame(self, width=280, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        self._build_left(left)

        # Centre panel — output
        centre = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        centre.grid(row=0, column=1, sticky="nsew")
        centre.grid_rowconfigure(1, weight=1)
        centre.grid_columnconfigure(0, weight=1)
        self._build_centre(centre)

        # Right panel — stats/quality
        right = ctk.CTkScrollableFrame(self, width=240, corner_radius=0)
        right.grid(row=0, column=2, sticky="nsew")
        self._build_right(right)

    def _build_left(self, parent) -> None:
        ctk.CTkLabel(parent, text="🧠  Knowledge OS", font=FONTS["heading_lg"]).pack(
            anchor="w", padx=16, pady=(20, 4)
        )
        ctk.CTkLabel(
            parent,
            text="Extract, graph, and synthesise any topic\ninto research-grade textbook content.",
            font=FONTS["body_sm"], text_color="gray60", justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 16))

        # Topic input
        ctk.CTkLabel(parent, text="Topic", font=FONTS["body_sm"]).pack(anchor="w", padx=16)
        self._topic_var = ctk.StringVar()
        ctk.CTkEntry(
            parent, textvariable=self._topic_var,
            placeholder_text="e.g. Quantum Entanglement",
            height=36,
        ).pack(fill="x", padx=16, pady=(0, 10))

        # Optional seed text
        ctk.CTkLabel(parent, text="Seed Text (optional)", font=FONTS["body_sm"]).pack(
            anchor="w", padx=16
        )
        self._seed_text = ctk.CTkTextbox(parent, height=100)
        self._seed_text.pack(fill="x", padx=16, pady=(0, 10))

        # Chapters
        ctk.CTkLabel(parent, text="Chapters to generate", font=FONTS["body_sm"]).pack(
            anchor="w", padx=16
        )
        self._chapters_var = ctk.StringVar(value="3")
        ctk.CTkComboBox(
            parent, variable=self._chapters_var,
            values=["1", "2", "3", "4", "5"],
        ).pack(fill="x", padx=16, pady=(0, 16))

        # Run button
        self._run_btn = ctk.CTkButton(
            parent, text="🚀 Run Full Pipeline", height=40,
            fg_color="#1D4ED8", command=self._run_pipeline,
        )
        self._run_btn.pack(fill="x", padx=16, pady=(0, 8))

        # Cancel button
        self._cancel_btn = ctk.CTkButton(
            parent, text="⛔ Cancel", height=32,
            fg_color="#DC2626", state="disabled",
            command=self._cancel,
        )
        self._cancel_btn.pack(fill="x", padx=16, pady=(0, 16))

        # Progress
        ctk.CTkLabel(parent, text="Pipeline Progress", font=FONTS["body_sm"]).pack(
            anchor="w", padx=16
        )
        self._progress_bar = ctk.CTkProgressBar(parent)
        self._progress_bar.set(0)
        self._progress_bar.pack(fill="x", padx=16, pady=(0, 4))
        self._progress_lbl = ctk.CTkLabel(parent, text="Idle", font=FONTS["body_sm"],
                                           text_color="gray60")
        self._progress_lbl.pack(anchor="w", padx=16, pady=(0, 16))

        # Separator + saved books
        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=16, pady=(0, 8))
        ctk.CTkLabel(parent, text="Saved Knowledge Books", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=16, pady=(0, 6)
        )
        self._books_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._books_frame.pack(fill="x", padx=16)
        self._load_books_list()

        ctk.CTkButton(
            parent, text="🕸️ Open Graph Explorer", height=30,
            fg_color="transparent", border_width=1,
            command=lambda: self._navigate("graph_explorer") if self._navigate else None,
        ).pack(fill="x", padx=16, pady=(12, 4))

    def _build_centre(self, parent) -> None:
        ctk.CTkLabel(parent, text="Knowledge Output", font=FONTS["heading_md"]).grid(
            row=0, column=0, sticky="w", padx=20, pady=(16, 4)
        )
        self._output = ctk.CTkTextbox(parent, wrap="word", state="disabled")
        self._output.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 16))

    def _build_right(self, parent) -> None:
        ctk.CTkLabel(parent, text="Quality Report", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(16, 8)
        )
        self._stats: dict[str, ctk.CTkLabel] = {}
        for metric in ["Overall", "Accuracy", "Depth", "Clarity", "Originality"]:
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            ctk.CTkLabel(row, text=metric, font=FONTS["body_sm"], width=80, anchor="w").pack(side="left")
            lbl = ctk.CTkLabel(row, text="—", font=FONTS["body_sm"], text_color="gray60")
            lbl.pack(side="right")
            self._stats[metric.lower()] = lbl

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkLabel(parent, text="Pipeline Stats", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(0, 6)
        )
        self._atom_lbl  = ctk.CTkLabel(parent, text="Atoms: —", font=FONTS["body_sm"])
        self._atom_lbl.pack(anchor="w", padx=12)
        self._edge_lbl  = ctk.CTkLabel(parent, text="Edges: —", font=FONTS["body_sm"])
        self._edge_lbl.pack(anchor="w", padx=12)
        self._book_lbl  = ctk.CTkLabel(parent, text="Book: —", font=FONTS["body_sm"])
        self._book_lbl.pack(anchor="w", padx=12, pady=(0, 8))

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=12, pady=(0, 8))
        self._export_btn = ctk.CTkButton(
            parent, text="📄 Export Book (.docx)", height=34,
            state="disabled", command=self._export_book,
        )
        self._export_btn.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(parent, text="Issues / Suggestions", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(8, 4)
        )
        self._issues_box = ctk.CTkTextbox(parent, height=160, state="disabled")
        self._issues_box.pack(fill="x", padx=12, pady=(0, 12))

    # ── Event subscriptions ────────────────────────────────────────────────

    def _subscribe(self) -> None:
        bus.subscribe(ACTOR_PROGRESS,   self._on_progress)
        bus.subscribe(ACTOR_COMPLETED,  self._on_completed)
        bus.subscribe(ACTOR_FAILED,     self._on_failed)
        bus.subscribe(ATOMS_UPDATED,    self._on_atoms_updated)
        bus.subscribe(GRAPH_UPDATED,    self._on_graph_updated)
        bus.subscribe(BOOK_READY,       self._on_book_ready)
        bus.subscribe(QUALITY_CHECKED,  self._on_quality_checked)

    def destroy(self) -> None:
        bus.unsubscribe(ACTOR_PROGRESS,  self._on_progress)
        bus.unsubscribe(ACTOR_COMPLETED, self._on_completed)
        bus.unsubscribe(ACTOR_FAILED,    self._on_failed)
        bus.unsubscribe(ATOMS_UPDATED,   self._on_atoms_updated)
        bus.unsubscribe(GRAPH_UPDATED,   self._on_graph_updated)
        bus.unsubscribe(BOOK_READY,      self._on_book_ready)
        bus.unsubscribe(QUALITY_CHECKED, self._on_quality_checked)
        super().destroy()

    # ── Actions ───────────────────────────────────────────────────────────

    def _run_pipeline(self) -> None:
        topic = self._topic_var.get().strip()
        if not topic:
            self._append_output("⚠️  Please enter a topic first.\n")
            return

        seed = self._seed_text.get("1.0", "end").strip()
        try:
            num_chapters = int(self._chapters_var.get())
        except ValueError:
            num_chapters = 3

        from app.actors.knowledge_os_actor import KnowledgeOSActor
        from app.actors.actor_registry import registry

        actor = KnowledgeOSActor(
            topic=topic,
            source_text=seed,
            num_chapters=num_chapters,
        )
        self._running_id = actor.actor_id
        registry.submit(actor)

        self._run_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._progress_bar.set(0)
        self._set_output(f"🚀 Starting Knowledge OS pipeline for: {topic}\n")

    def _cancel(self) -> None:
        if self._running_id:
            from app.actors.actor_registry import registry
            registry.cancel(self._running_id)
            self._running_id = None
        self._run_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._progress_lbl.configure(text="Cancelled", text_color="#EF4444")

    def _export_book(self) -> None:
        if not self._book_id:
            return
        from tkinter import filedialog
        from app.storage.knowledge_store import KnowledgeStore
        book = KnowledgeStore().get_master_book(self._book_id)
        if not book:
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
            self._append_output(f"\n✅ Exported to: {path}\n")
        except Exception as exc:
            self._append_output(f"\n❌ Export failed: {exc}\n")

    # ── Event handlers (always dispatch back to main thread) ──────────────

    def _on_progress(self, data: dict) -> None:
        if data.get("actor_id") != self._running_id:
            return
        pct = data.get("progress", 0)
        msg = data.get("message", "")
        self.after(0, self._apply_progress, pct, msg)

    def _on_completed(self, data: dict) -> None:
        if data.get("actor_id") != self._running_id:
            return
        self._running_id = None
        result = data.get("result")
        self.after(0, self._apply_completed, result)

    def _on_failed(self, data: dict) -> None:
        if data.get("actor_id") != self._running_id:
            return
        self._running_id = None
        error = data.get("error", "Unknown error")
        self.after(0, self._apply_failed, error)

    def _on_atoms_updated(self, data: dict) -> None:
        count = data.get("count", 0)
        self.after(0, lambda c=count: self._atom_lbl.configure(text=f"Atoms: {c}"))

    def _on_graph_updated(self, data: dict) -> None:
        edges = data.get("edges", 0)
        self.after(0, lambda e=edges: self._edge_lbl.configure(text=f"Edges: {e}"))

    def _on_book_ready(self, data: dict) -> None:
        book_id = data.get("book_id")
        self._book_id = book_id
        self.after(0, self._apply_book_ready, data)

    def _on_quality_checked(self, data: dict) -> None:
        score = data.get("score", 0.0)
        color = "#22C55E" if score >= 7 else "#F59E0B"
        self.after(0, lambda s=score, c=color: self._stats["overall"].configure(
            text=f"{s:.1f}/10", text_color=c))

    # ── UI updates (main thread) ───────────────────────────────────────────

    def _apply_progress(self, pct: float, msg: str) -> None:
        self._progress_bar.set(pct)
        self._progress_lbl.configure(text=msg, text_color="gray60")
        self._append_output(f"  {int(pct*100)}%  {msg}\n")

    def _apply_completed(self, result) -> None:
        self._run_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._progress_bar.set(1.0)
        self._progress_lbl.configure(text="✓ Complete", text_color="#22C55E")
        self._append_output("\n✅ Pipeline complete!\n")
        self._load_books_list()

        if isinstance(result, dict):
            atoms   = result.get("atoms", 0)
            edges   = result.get("edges", 0)
            book_id = result.get("book_id")
            self._atom_lbl.configure(text=f"Atoms: {atoms}")
            self._edge_lbl.configure(text=f"Edges: {edges}")
            if book_id:
                self._book_id = book_id
                self._book_lbl.configure(text=f"Book: #{book_id}")
                self._export_btn.configure(state="normal")
                self._load_book_preview(book_id)

    def _apply_failed(self, error: str) -> None:
        self._run_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._progress_lbl.configure(text="Failed", text_color="#EF4444")
        self._append_output(f"\n❌ Pipeline failed: {error}\n")

    def _apply_book_ready(self, data: dict) -> None:
        book_id = data.get("book_id")
        title   = data.get("title", "")
        self._book_lbl.configure(text=f"Book: #{book_id}")
        self._export_btn.configure(state="normal")
        self._append_output(f"\n📖 Master book ready: {title}\n")
        if book_id:
            self._load_book_preview(book_id)
        self._load_books_list()

    def _load_book_preview(self, book_id: int) -> None:
        try:
            from app.storage.knowledge_store import KnowledgeStore
            book = KnowledgeStore().get_master_book(book_id)
            if not book:
                return
            content = book.get("content", {})
            qr = content.get("quality_report", {})

            # Update quality stats
            for key in ["accuracy", "depth", "clarity", "originality"]:
                val = qr.get(key, 0.0)
                lbl = self._stats.get(key)
                if lbl:
                    lbl.configure(text=f"{val:.1f}/10")

            # Update issues box
            issues      = qr.get("issues", [])
            suggestions = qr.get("suggestions", [])
            self._issues_box.configure(state="normal")
            self._issues_box.delete("1.0", "end")
            if issues:
                self._issues_box.insert("end", "Issues:\n")
                for iss in issues:
                    self._issues_box.insert("end", f"• {iss}\n")
            if suggestions:
                self._issues_box.insert("end", "\nSuggestions:\n")
                for s in suggestions:
                    self._issues_box.insert("end", f"→ {s}\n")
            self._issues_box.configure(state="disabled")

            # Show chapter titles in output
            chapters = content.get("chapters", [])
            self._append_output(f"\n📚 {len(chapters)} chapters generated:\n")
            for i, ch in enumerate(chapters, 1):
                self._append_output(f"  {i}. {ch.get('title', '(untitled)')}\n")

        except Exception as exc:
            self._append_output(f"[Preview error: {exc}]\n")

    def _load_books_list(self) -> None:
        for w in self._books_frame.winfo_children():
            w.destroy()
        try:
            from app.storage.knowledge_store import KnowledgeStore
            books = KnowledgeStore().list_master_books()
        except Exception:
            books = []
        if not books:
            ctk.CTkLabel(self._books_frame, text="No books yet",
                         font=FONTS["body_sm"], text_color="gray50").pack()
            return
        for book in books[:8]:
            score  = book.get("quality_score", 0)
            status = book.get("status", "")
            color  = "#22C55E" if status == "ready" else "gray60"
            row = ctk.CTkFrame(self._books_frame, corner_radius=6, cursor="hand2")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"📖 {book['title'][:28]}",
                         font=FONTS["body_sm"], anchor="w").pack(
                side="left", padx=8, pady=4)
            ctk.CTkLabel(row, text=f"{score:.1f}★",
                         font=FONTS["body_sm"], text_color=color).pack(side="right", padx=8)
            book_id = book["id"]
            for w in (row,) + tuple(row.winfo_children()):
                w.bind("<Button-1>", lambda _e, bid=book_id: self._open_book(bid))

    def _open_book(self, book_id: int) -> None:
        self._book_id = book_id
        self._export_btn.configure(state="normal")
        self._load_book_preview(book_id)

    # ── Output helpers ────────────────────────────────────────────────────

    def _set_output(self, text: str) -> None:
        self._output.configure(state="normal")
        self._output.delete("1.0", "end")
        self._output.insert("end", text)
        self._output.configure(state="disabled")

    def _append_output(self, text: str) -> None:
        self._output.configure(state="normal")
        self._output.insert("end", text)
        self._output.see("end")
        self._output.configure(state="disabled")
