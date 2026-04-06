"""
Layered Knowledge View — MIT · IIT · W3Schools reader.

Layout:
  Left (260px)  — topic input, document library, settings
  Centre (flex) — tabbed reader: Simple | Deep | Application | Full
  Right (220px) — section navigator, progress, practice panel
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.event_bus import bus, ACTOR_PROGRESS, ACTOR_COMPLETED, ACTOR_FAILED
from app.actors.layered_knowledge_actor import LAYERED_DOC_READY

# Layer colours
_C_SIMPLE = "#16A34A"       # green
_C_DEEP   = "#2563EB"       # blue
_C_APP    = "#D97706"       # amber
_C_FG     = ("gray10", "gray90")


class LayeredKnowledgeView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate    = navigate_fn
        self._running_id: str | None = None
        self._doc_id: int | None = None
        self._current_doc: dict = {}
        self._chapter_idx: int = 0
        self._section_idx: int = 0
        self._active_tab: str = "simple"   # simple | deep | app | full
        self._build()
        self._subscribe()
        self.after(200, self._load_library)

    # ══════════════════════════════════════════════════════════════════════
    # BUILD
    # ══════════════════════════════════════════════════════════════════════

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=260)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0, minsize=220)
        self.grid_rowconfigure(0, weight=1)

        left   = ctk.CTkScrollableFrame(self, width=260, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        self._build_left(left)

        centre = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        centre.grid(row=0, column=1, sticky="nsew")
        self._build_centre(centre)

        right = ctk.CTkScrollableFrame(self, width=220, corner_radius=0)
        right.grid(row=0, column=2, sticky="nsew")
        self._build_right(right)

    # ── Left panel ─────────────────────────────────────────────────────────

    def _build_left(self, parent) -> None:
        ctk.CTkLabel(parent, text="🎓  Learn", font=FONTS["heading_lg"]).pack(
            anchor="w", padx=14, pady=(18, 2)
        )
        ctk.CTkLabel(
            parent,
            text="MIT depth · IIT rigor · W3Schools clarity.\nEnter any topic to begin.",
            font=FONTS["body_sm"], text_color="gray60", justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 14))

        # ── Topic input
        ctk.CTkLabel(parent, text="Topic", font=FONTS["body_sm"]).pack(anchor="w", padx=14)
        self._topic_var = ctk.StringVar()
        ctk.CTkEntry(
            parent, textvariable=self._topic_var,
            placeholder_text="e.g. Thermodynamics, Calculus…",
            height=36,
        ).pack(fill="x", padx=14, pady=(0, 8))

        # ── Chapters
        ctk.CTkLabel(parent, text="Chapters", font=FONTS["body_sm"]).pack(anchor="w", padx=14)
        self._chapters_var = ctk.StringVar(value="4")
        ctk.CTkComboBox(
            parent, variable=self._chapters_var,
            values=["2", "3", "4", "5", "6"],
        ).pack(fill="x", padx=14, pady=(0, 12))

        # ── Generate button
        self._gen_btn = ctk.CTkButton(
            parent, text="🚀 Generate Document", height=40,
            fg_color="#1D4ED8", command=self._generate,
        )
        self._gen_btn.pack(fill="x", padx=14, pady=(0, 6))

        self._cancel_btn = ctk.CTkButton(
            parent, text="⛔ Cancel", height=32,
            fg_color="#DC2626", state="disabled",
            command=self._cancel,
        )
        self._cancel_btn.pack(fill="x", padx=14, pady=(0, 4))

        # ── Progress
        self._prog_bar = ctk.CTkProgressBar(parent)
        self._prog_bar.set(0)
        self._prog_bar.pack(fill="x", padx=14, pady=(6, 2))
        self._prog_lbl = ctk.CTkLabel(parent, text="Idle", font=FONTS["body_sm"],
                                       text_color="gray60")
        self._prog_lbl.pack(anchor="w", padx=14, pady=(0, 12))

        # ── Library
        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=14, pady=(0, 8))
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=14)
        ctk.CTkLabel(hdr, text="Saved Documents", font=FONTS["heading_sm"]).pack(side="left")
        ctk.CTkButton(hdr, text="↺", width=28, height=22,
                      fg_color="transparent", border_width=1,
                      command=self._load_library).pack(side="right")

        self._library_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._library_frame.pack(fill="x", padx=14, pady=(6, 0))

    # ── Centre panel ───────────────────────────────────────────────────────

    def _build_centre(self, parent) -> None:
        parent.grid_rowconfigure(2, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # Title bar
        self._doc_title_lbl = ctk.CTkLabel(
            parent, text="No document loaded",
            font=FONTS["heading_lg"], anchor="w",
        )
        self._doc_title_lbl.grid(row=0, column=0, sticky="w", padx=24, pady=(18, 4))

        self._doc_overview_lbl = ctk.CTkLabel(
            parent, text="", font=FONTS["body_sm"],
            text_color="gray60", anchor="w", wraplength=680, justify="left",
        )
        self._doc_overview_lbl.grid(row=1, column=0, sticky="w", padx=24, pady=(0, 6))

        # Layer tab bar
        tab_bar = ctk.CTkFrame(parent, fg_color="transparent")
        tab_bar.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 6))
        self._tab_btns: dict[str, ctk.CTkButton] = {}
        tabs = [
            ("simple", "🟢 Simple",      _C_SIMPLE),
            ("deep",   "🔵 Deep",         _C_DEEP),
            ("app",    "🟠 Application",  _C_APP),
            ("full",   "📄 Full View",    "#6366F1"),
        ]
        for key, label, color in tabs:
            btn = ctk.CTkButton(
                tab_bar, text=label, height=30, width=120,
                fg_color=color if key == "simple" else "transparent",
                border_width=1, border_color=color,
                text_color="white" if key == "simple" else _C_FG,
                hover_color=color,
                command=lambda k=key, c=color: self._switch_tab(k, c),
            )
            btn.pack(side="left", padx=(0, 6))
            self._tab_btns[key] = btn

        # Navigation bar (prev/next section)
        nav_bar = ctk.CTkFrame(parent, fg_color="transparent")
        nav_bar.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 4))
        self._prev_btn = ctk.CTkButton(nav_bar, text="◀ Prev", width=80, height=28,
                                        fg_color="transparent", border_width=1,
                                        command=self._prev_section)
        self._prev_btn.pack(side="left")
        self._section_pos_lbl = ctk.CTkLabel(nav_bar, text="—",
                                              font=FONTS["body_sm"], text_color="gray60")
        self._section_pos_lbl.pack(side="left", padx=12)
        self._next_btn = ctk.CTkButton(nav_bar, text="Next ▶", width=80, height=28,
                                        fg_color="transparent", border_width=1,
                                        command=self._next_section)
        self._next_btn.pack(side="left")

        # Main content area
        self._content_box = ctk.CTkTextbox(parent, wrap="word", state="disabled",
                                            font=("Segoe UI", 13))
        self._content_box.grid(row=4, column=0, sticky="nsew", padx=20, pady=(0, 16))
        parent.grid_rowconfigure(4, weight=1)

    # ── Right panel ────────────────────────────────────────────────────────

    def _build_right(self, parent) -> None:
        ctk.CTkLabel(parent, text="Sections", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(16, 6)
        )
        self._toc_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._toc_frame.pack(fill="x", padx=12)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=12, pady=(10, 8))
        ctk.CTkLabel(parent, text="Practice", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(0, 4)
        )

        self._practice_tabs = ctk.CTkSegmentedButton(
            parent, values=["Basic", "Mid", "Advanced"],
            command=self._show_practice,
        )
        self._practice_tabs.pack(fill="x", padx=12, pady=(0, 6))
        self._practice_tabs.set("Basic")

        self._practice_box = ctk.CTkTextbox(parent, height=160, state="disabled",
                                             wrap="word", font=("Segoe UI", 12))
        self._practice_box.pack(fill="x", padx=12, pady=(0, 10))

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(parent, text="Key Points", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12, pady=(0, 4)
        )
        self._keypoints_box = ctk.CTkTextbox(parent, height=180, state="disabled",
                                              wrap="word", font=("Segoe UI", 12))
        self._keypoints_box.pack(fill="x", padx=12, pady=(0, 10))

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(parent, text="Quality", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12
        )
        self._quality_lbl = ctk.CTkLabel(parent, text="—", font=FONTS["body_sm"],
                                          text_color="gray60")
        self._quality_lbl.pack(anchor="w", padx=12, pady=(2, 4))

        ctk.CTkButton(
            parent, text="📄 Export .docx", height=32,
            command=self._export,
        ).pack(fill="x", padx=12, pady=(6, 4))

    # ══════════════════════════════════════════════════════════════════════
    # ACTIONS
    # ══════════════════════════════════════════════════════════════════════

    def _generate(self) -> None:
        topic = self._topic_var.get().strip()
        if not topic:
            self._prog_lbl.configure(text="⚠ Enter a topic first", text_color="#F59E0B")
            return
        try:
            num_chapters = int(self._chapters_var.get())
        except ValueError:
            num_chapters = 4

        from app.actors.layered_knowledge_actor import LayeredKnowledgeActor
        from app.actors.actor_registry import registry

        actor = LayeredKnowledgeActor(topic=topic, num_chapters=num_chapters)
        self._running_id = actor.actor_id
        registry.submit(actor)

        self._gen_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._prog_bar.set(0)
        self._prog_lbl.configure(text="Starting…", text_color="gray60")
        self._doc_title_lbl.configure(text=f"Generating: {topic}…")
        self._doc_overview_lbl.configure(text="")
        self._set_content("")

    def _cancel(self) -> None:
        if self._running_id:
            from app.actors.actor_registry import registry
            registry.cancel(self._running_id)
            self._running_id = None
        self._gen_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._prog_lbl.configure(text="Cancelled", text_color="#EF4444")

    def _export(self) -> None:
        if not self._doc_id:
            return
        from tkinter import filedialog
        from app.storage.layered_store import LayeredStore
        doc = LayeredStore().get(self._doc_id)
        if not doc:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
            initialfile=f"{doc['title']}.docx",
        )
        if not path:
            return
        try:
            from app.export.word_exporter import export_layered_document
            export_layered_document(doc, path)
            self._prog_lbl.configure(text=f"✓ Exported", text_color="#22C55E")
        except Exception as exc:
            self._prog_lbl.configure(text=f"✗ {exc}", text_color="#EF4444")

    # ══════════════════════════════════════════════════════════════════════
    # NAVIGATION
    # ══════════════════════════════════════════════════════════════════════

    def _switch_tab(self, key: str, color: str) -> None:
        self._active_tab = key
        for k, btn in self._tab_btns.items():
            btn.configure(fg_color="transparent", text_color=_C_FG)
        self._tab_btns[key].configure(fg_color=color, text_color="white")
        self._render_current_section()

    def _prev_section(self) -> None:
        sections = self._all_sections()
        idx = self._flat_idx()
        if idx > 0:
            self._set_flat_idx(idx - 1)
            self._render_current_section()

    def _next_section(self) -> None:
        sections = self._all_sections()
        idx = self._flat_idx()
        if idx < len(sections) - 1:
            self._set_flat_idx(idx + 1)
            self._render_current_section()

    def _all_sections(self) -> list[tuple[int, int, dict]]:
        """Returns list of (ch_idx, sec_idx, section_dict)."""
        result = []
        for ci, ch in enumerate(self._current_doc.get("chapters", [])):
            for si, sec in enumerate(ch.get("sections", [])):
                result.append((ci, si, sec))
        return result

    def _flat_idx(self) -> int:
        sections = self._all_sections()
        for i, (ci, si, _) in enumerate(sections):
            if ci == self._chapter_idx and si == self._section_idx:
                return i
        return 0

    def _set_flat_idx(self, idx: int) -> None:
        sections = self._all_sections()
        if 0 <= idx < len(sections):
            self._chapter_idx, self._section_idx, _ = sections[idx]

    def _jump_to_section(self, ch_idx: int, sec_idx: int) -> None:
        self._chapter_idx = ch_idx
        self._section_idx = sec_idx
        self._render_current_section()
        self._update_toc()

    # ══════════════════════════════════════════════════════════════════════
    # RENDER
    # ══════════════════════════════════════════════════════════════════════

    def _load_document(self, doc_id: int) -> None:
        from app.storage.layered_store import LayeredStore
        doc = LayeredStore().get(doc_id)
        if not doc:
            return
        self._doc_id = doc_id
        self._current_doc = doc.get("content", {})
        self._chapter_idx = 0
        self._section_idx = 0

        title    = self._current_doc.get("title", "")
        overview = self._current_doc.get("overview", "")
        score    = doc.get("quality_score", 0.0)
        sections = doc.get("section_count", 0)

        self._doc_title_lbl.configure(text=title)
        self._doc_overview_lbl.configure(text=overview)
        self._quality_lbl.configure(
            text=f"Score: {score:.1f}/10  ·  {sections} sections",
            text_color="#22C55E" if score >= 7 else "#F59E0B",
        )

        self._update_toc()
        self._render_current_section()

    def _render_current_section(self) -> None:
        chapters = self._current_doc.get("chapters", [])
        if not chapters:
            self._set_content("No document loaded. Enter a topic and click Generate.")
            return

        ch_idx  = min(self._chapter_idx, len(chapters) - 1)
        chapter = chapters[ch_idx]
        sections = chapter.get("sections", [])
        if not sections:
            return
        sec_idx = min(self._section_idx, len(sections) - 1)
        section = sections[sec_idx]

        all_secs = self._all_sections()
        flat_idx = self._flat_idx()
        total    = len(all_secs)
        self._section_pos_lbl.configure(
            text=f"Ch {ch_idx+1} · Sec {sec_idx+1} of {len(sections)}  ({flat_idx+1}/{total})"
        )

        tab = self._active_tab
        if tab == "simple":
            self._render_simple(chapter, section)
        elif tab == "deep":
            self._render_deep(chapter, section)
        elif tab == "app":
            self._render_application(chapter, section)
        else:
            self._render_full(chapter, section)

        self._render_right_panel(section)

    def _render_simple(self, chapter: dict, section: dict) -> None:
        lines = []
        lines.append(f"Chapter: {chapter.get('chapter_title','')}\n")
        lines.append(f"{'─'*60}\n")
        lines.append(f"  {section.get('section_title','')}\n")
        lines.append(f"{'─'*60}\n\n")

        lines.append("🟢  LAYER 1 — Simple Explanation\n\n")
        lines.append(f"  {section.get('layer_1_simple','')}\n\n")

        if section.get("formula"):
            lines.append("📐  Formula\n\n")
            lines.append(f"    {section['formula']}\n\n")
            if section.get("formula_explanation"):
                lines.append(f"  {section['formula_explanation']}\n\n")

        if section.get("example"):
            lines.append("💡  Quick Example\n\n")
            lines.append(f"  {section['example']}\n\n")

        self._set_content("".join(lines))

    def _render_deep(self, chapter: dict, section: dict) -> None:
        lines = []
        lines.append(f"Chapter: {chapter.get('chapter_title','')}\n")
        lines.append(f"{'─'*60}\n")
        lines.append(f"  {section.get('section_title','')}\n")
        lines.append(f"{'─'*60}\n\n")

        lines.append("🔵  LAYER 2 — Deep Understanding (MIT Style)\n\n")
        lines.append(f"  {section.get('layer_2_deep','')}\n\n")

        if section.get("formula"):
            lines.append("📐  Mathematical Framework\n\n")
            lines.append(f"    {section['formula']}\n\n")
            if section.get("formula_explanation"):
                lines.append(f"  {section['formula_explanation']}\n\n")

        if section.get("advanced_insight"):
            lines.append("🔬  Advanced Insight\n\n")
            lines.append(f"  {section['advanced_insight']}\n\n")

        if section.get("common_mistakes"):
            lines.append("⚠️  Common Mistakes\n\n")
            for mistake in section["common_mistakes"]:
                lines.append(f"  ✗  {mistake}\n")
            lines.append("\n")

        if section.get("diagram", {}).get("elements"):
            d = section["diagram"]
            lines.append(f"📊  Diagram ({d.get('type','concept').title()})\n\n")
            lines.append(f"  {d.get('description','')}\n\n")
            for elem in d.get("elements", []):
                lines.append(f"  {elem}\n")
            lines.append("\n")

        self._set_content("".join(lines))

    def _render_application(self, chapter: dict, section: dict) -> None:
        lines = []
        lines.append(f"Chapter: {chapter.get('chapter_title','')}\n")
        lines.append(f"{'─'*60}\n")
        lines.append(f"  {section.get('section_title','')}\n")
        lines.append(f"{'─'*60}\n\n")

        lines.append("🟠  LAYER 3 — Application & Problem-Solving (IIT Style)\n\n")
        lines.append(f"  {section.get('layer_3_application','')}\n\n")

        if section.get("example"):
            lines.append("🔢  Worked Example\n\n")
            lines.append(f"  {section['example']}\n\n")

        practice = section.get("practice", {})
        if any([practice.get("basic"), practice.get("intermediate"), practice.get("advanced")]):
            lines.append("🏋️  Practice Problems\n\n")
            if practice.get("basic"):
                lines.append(f"  [Basic]  {practice['basic']}\n\n")
            if practice.get("intermediate"):
                lines.append(f"  [Intermediate]  {practice['intermediate']}\n\n")
            if practice.get("advanced"):
                lines.append(f"  [Advanced]  {practice['advanced']}\n\n")

        self._set_content("".join(lines))

    def _render_full(self, chapter: dict, section: dict) -> None:
        """Show all three layers in one scrollable view."""
        lines = []

        ch_title  = chapter.get("chapter_title", "")
        sec_title = section.get("section_title", "")

        lines.append(f"Chapter: {ch_title}\n")
        lines.append(f"{'═'*60}\n")
        lines.append(f"  {sec_title}\n")
        lines.append(f"{'═'*60}\n\n")

        # Layer 1
        lines.append("━━━  🟢 LAYER 1: Simple  ━━━\n\n")
        lines.append(f"  {section.get('layer_1_simple','')}\n\n")

        # Formula
        if section.get("formula"):
            lines.append("  Formula:  ")
            lines.append(f"{section['formula']}\n")
            if section.get("formula_explanation"):
                lines.append(f"  {section['formula_explanation']}\n")
            lines.append("\n")

        # Layer 2
        lines.append("━━━  🔵 LAYER 2: Deep Understanding  ━━━\n\n")
        lines.append(f"  {section.get('layer_2_deep','')}\n\n")

        if section.get("advanced_insight"):
            lines.append("  🔬 Advanced Insight:\n")
            lines.append(f"  {section['advanced_insight']}\n\n")

        # Diagram
        d = section.get("diagram", {})
        if d.get("elements"):
            lines.append(f"  📊 {d.get('description','Diagram')}:\n")
            for elem in d.get("elements", []):
                lines.append(f"     {elem}\n")
            lines.append("\n")

        # Layer 3
        lines.append("━━━  🟠 LAYER 3: Application  ━━━\n\n")
        lines.append(f"  {section.get('layer_3_application','')}\n\n")

        # Example
        if section.get("example"):
            lines.append("  💡 Example:\n")
            lines.append(f"  {section['example']}\n\n")

        # Common mistakes
        if section.get("common_mistakes"):
            lines.append("  ⚠️ Common Mistakes:\n")
            for m in section["common_mistakes"]:
                lines.append(f"     ✗ {m}\n")
            lines.append("\n")

        # Practice
        practice = section.get("practice", {})
        if any(practice.get(k) for k in ["basic", "intermediate", "advanced"]):
            lines.append("  🏋️ Practice:\n")
            for level in ["basic", "intermediate", "advanced"]:
                if practice.get(level):
                    lines.append(f"     [{level.title()}]  {practice[level]}\n")
            lines.append("\n")

        self._set_content("".join(lines))

    def _render_right_panel(self, section: dict) -> None:
        # Key points
        kp = section.get("key_points", [])
        self._keypoints_box.configure(state="normal")
        self._keypoints_box.delete("1.0", "end")
        if kp:
            for point in kp:
                self._keypoints_box.insert("end", f"▶  {point}\n\n")
        else:
            self._keypoints_box.insert("end", "—")
        self._keypoints_box.configure(state="disabled")

        # Practice — default to Basic
        self._show_practice("Basic")

    def _show_practice(self, level: str) -> None:
        if not self._current_doc:
            return
        chapters = self._current_doc.get("chapters", [])
        if not chapters:
            return
        ch_idx = min(self._chapter_idx, len(chapters)-1)
        sections = chapters[ch_idx].get("sections", [])
        if not sections:
            return
        sec_idx = min(self._section_idx, len(sections)-1)
        section  = sections[sec_idx]
        practice = section.get("practice", {})

        key_map = {"Basic": "basic", "Mid": "intermediate", "Advanced": "advanced"}
        text = practice.get(key_map.get(level, "basic"), "No question available.")

        self._practice_box.configure(state="normal")
        self._practice_box.delete("1.0", "end")
        self._practice_box.insert("end", text or "—")
        self._practice_box.configure(state="disabled")

    def _update_toc(self) -> None:
        for w in self._toc_frame.winfo_children():
            w.destroy()

        chapters = self._current_doc.get("chapters", [])
        for ci, ch in enumerate(chapters):
            ch_lbl = ctk.CTkLabel(
                self._toc_frame,
                text=f"  Ch {ci+1}: {ch.get('chapter_title','')[:22]}",
                font=FONTS["body_sm"], text_color="gray70", anchor="w",
            )
            ch_lbl.pack(fill="x", pady=(4, 0))

            for si, sec in enumerate(ch.get("sections", [])):
                is_active = (ci == self._chapter_idx and si == self._section_idx)
                btn = ctk.CTkButton(
                    self._toc_frame,
                    text=f"    › {sec.get('section_title','')[:24]}",
                    anchor="w", height=24, corner_radius=4,
                    font=FONTS["body_sm"],
                    fg_color=("gray80","gray30") if is_active else "transparent",
                    hover_color=("gray75","gray25"),
                    command=lambda c=ci, s=si: self._jump_to_section(c, s),
                )
                btn.pack(fill="x", pady=1)

    # ══════════════════════════════════════════════════════════════════════
    # LIBRARY
    # ══════════════════════════════════════════════════════════════════════

    def _load_library(self) -> None:
        for w in self._library_frame.winfo_children():
            w.destroy()
        try:
            from app.storage.layered_store import LayeredStore
            docs = LayeredStore().list()
        except Exception:
            docs = []
        if not docs:
            ctk.CTkLabel(self._library_frame, text="No documents yet.",
                         font=FONTS["body_sm"], text_color="gray50").pack(pady=4)
            return
        for doc in docs[:10]:
            score  = doc.get("quality_score", 0.0)
            status = doc.get("status", "")
            color  = "#22C55E" if status == "ready" else "#F59E0B"
            row = ctk.CTkFrame(self._library_frame, corner_radius=6, cursor="hand2")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"🎓 {doc['title'][:26]}",
                         font=FONTS["body_sm"], anchor="w").pack(
                side="left", padx=8, pady=4)
            ctk.CTkLabel(row, text=f"{score:.1f}★",
                         font=FONTS["body_sm"], text_color=color).pack(side="right", padx=8)
            doc_id = doc["id"]
            for w in (row,) + tuple(row.winfo_children()):
                w.bind("<Button-1>", lambda _e, d=doc_id: self._load_document(d))

    # ══════════════════════════════════════════════════════════════════════
    # EVENT BUS
    # ══════════════════════════════════════════════════════════════════════

    def _subscribe(self) -> None:
        bus.subscribe(ACTOR_PROGRESS,   self._on_progress)
        bus.subscribe(ACTOR_COMPLETED,  self._on_completed)
        bus.subscribe(ACTOR_FAILED,     self._on_failed)
        bus.subscribe(LAYERED_DOC_READY, self._on_doc_ready)

    def destroy(self) -> None:
        bus.unsubscribe(ACTOR_PROGRESS,   self._on_progress)
        bus.unsubscribe(ACTOR_COMPLETED,  self._on_completed)
        bus.unsubscribe(ACTOR_FAILED,     self._on_failed)
        bus.unsubscribe(LAYERED_DOC_READY, self._on_doc_ready)
        super().destroy()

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
        doc_id = data.get("result")
        self.after(0, self._apply_completed, doc_id)

    def _on_failed(self, data: dict) -> None:
        if data.get("actor_id") != self._running_id:
            return
        self._running_id = None
        error = data.get("error", "Unknown error")
        self.after(0, self._apply_failed, error)

    def _on_doc_ready(self, data: dict) -> None:
        doc_id = data.get("doc_id")
        if doc_id:
            self.after(0, self._load_document, doc_id)
            self.after(0, self._load_library)

    def _apply_progress(self, pct: float, msg: str) -> None:
        self._prog_bar.set(pct)
        self._prog_lbl.configure(text=msg, text_color="gray60")

    def _apply_completed(self, doc_id) -> None:
        self._gen_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._prog_bar.set(1.0)
        self._prog_lbl.configure(text="✓ Complete", text_color="#22C55E")
        self._load_library()
        if doc_id:
            self._load_document(doc_id)

    def _apply_failed(self, error: str) -> None:
        self._gen_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._prog_lbl.configure(text=f"✗ {error[:50]}", text_color="#EF4444")
        self._doc_title_lbl.configure(text="Generation failed")

    # ── Helpers ───────────────────────────────────────────────────────────

    def _set_content(self, text: str) -> None:
        self._content_box.configure(state="normal")
        self._content_box.delete("1.0", "end")
        if text:
            self._content_box.insert("end", text)
        self._content_box.configure(state="disabled")
