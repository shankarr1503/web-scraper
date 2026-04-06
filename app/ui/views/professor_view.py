"""
Professor View — W3Schools-style mastery reader.

Layout:
  Left (280px)  — Topic input · Course library · Full chapter/section tree
  Centre (flex) — Content reader (multi-tab: Read | Code | Practice | All)
  Right (220px) — Key points · Common pitfalls · Expert tips · Navigation
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.event_bus import bus, ACTOR_PROGRESS, ACTOR_COMPLETED, ACTOR_FAILED
from app.actors.professor_actor import PROFESSOR_SECTION_READY, PROFESSOR_COURSE_READY

# Colour palette
_GREEN  = "#16A34A"
_BLUE   = "#2563EB"
_AMBER  = "#D97706"
_RED    = "#DC2626"
_PURPLE = "#7C3AED"
_MONO   = ("Consolas", 11)
_BODY   = ("Segoe UI", 13)
_FG     = ("gray10", "gray90")


class ProfessorView(ctk.CTkFrame):

    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate    = navigate_fn
        self._running_id: str | None = None
        self._course_id:  int | None = None
        self._course:     dict       = {}
        self._chapter_idx: int       = 0
        self._section_idx: int       = 0
        self._active_tab:  str       = "read"
        self._section_data: dict     = {}
        self._build()
        self._subscribe()
        self.after(200, self._load_library)
        self.after(300, self._bind_keys)

    # ══════════════════════════════════════════════════════════════════════
    # BUILD
    # ══════════════════════════════════════════════════════════════════════

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=280)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0, minsize=220)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(self, width=280, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        self._build_left(left)

        centre = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        centre.grid(row=0, column=1, sticky="nsew")
        self._build_centre(centre)

        right = ctk.CTkScrollableFrame(self, width=220, corner_radius=0)
        right.grid(row=0, column=2, sticky="nsew")
        self._build_right(right)

    # ── Left ───────────────────────────────────────────────────────────────

    def _build_left(self, parent) -> None:
        # Header
        ctk.CTkLabel(parent, text="📚  Content Studio",
                     font=FONTS["heading_lg"]).pack(anchor="w", padx=14, pady=(18, 2))
        ctk.CTkLabel(
            parent,
            text="W3Schools structure · IIT & MIT depth.\nEvery topic, every subtopic, nothing skipped.",
            font=FONTS["body_sm"], text_color="gray60", justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 14))

        # Topic entry
        ctk.CTkLabel(parent, text="Enter Topic", font=FONTS["body_sm"]).pack(anchor="w", padx=14)
        self._topic_var = ctk.StringVar()
        ctk.CTkEntry(
            parent, textvariable=self._topic_var,
            placeholder_text="Python · Java · Data Structures…",
            height=36,
        ).pack(fill="x", padx=14, pady=(0, 8))

        # Buttons
        self._gen_btn = ctk.CTkButton(
            parent, text="🚀 Generate Full Course", height=40,
            fg_color=_BLUE, command=self._generate,
        )
        self._gen_btn.pack(fill="x", padx=14, pady=(0, 4))

        self._resume_btn = ctk.CTkButton(
            parent, text="▶ Resume Last Course", height=32,
            fg_color="transparent", border_width=1,
            command=self._resume,
        )
        self._resume_btn.pack(fill="x", padx=14, pady=(0, 4))

        self._stop_btn = ctk.CTkButton(
            parent, text="⏹ Stop", height=30,
            fg_color=_RED, state="disabled",
            command=self._stop,
        )
        self._stop_btn.pack(fill="x", padx=14, pady=(0, 10))

        # Progress
        self._prog_bar = ctk.CTkProgressBar(parent)
        self._prog_bar.set(0)
        self._prog_bar.pack(fill="x", padx=14, pady=(0, 2))
        self._prog_lbl = ctk.CTkLabel(parent, text="Idle",
                                       font=FONTS["body_sm"], text_color="gray60")
        self._prog_lbl.pack(anchor="w", padx=14, pady=(0, 10))

        # API note
        ctk.CTkLabel(
            parent,
            text="ℹ Free tier: 20 API calls/day.\nGeneration auto-pauses & resumes.\nPython → ~80 sections.",
            font=FONTS["body_sm"], text_color="gray50", justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 10))

        # Library
        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=14, pady=(0, 8))
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(0, 4))
        ctk.CTkLabel(hdr, text="Courses", font=FONTS["heading_sm"]).pack(side="left")
        ctk.CTkButton(hdr, text="↺", width=26, height=20, fg_color="transparent",
                      border_width=1, command=self._load_library).pack(side="right")
        self._library_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._library_frame.pack(fill="x", padx=14, pady=(0, 8))

        # TOC tree
        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=14, pady=(0, 8))
        ctk.CTkLabel(parent, text="Contents", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=14, pady=(0, 4)
        )
        self._toc_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._toc_frame.pack(fill="x", padx=14)

    # ── Centre ─────────────────────────────────────────────────────────────

    def _build_centre(self, parent) -> None:
        parent.grid_rowconfigure(4, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # Course title + tagline
        self._course_title_lbl = ctk.CTkLabel(
            parent, text="No course loaded",
            font=FONTS["heading_xl"], anchor="w",
        )
        self._course_title_lbl.grid(row=0, column=0, sticky="w", padx=24, pady=(18, 2))

        self._tagline_lbl = ctk.CTkLabel(
            parent, text="", font=("Segoe UI", 12, "italic"),
            text_color=_BLUE, anchor="w",
        )
        self._tagline_lbl.grid(row=1, column=0, sticky="w", padx=24, pady=(0, 4))

        # Section breadcrumb
        self._breadcrumb_lbl = ctk.CTkLabel(
            parent, text="", font=FONTS["body_sm"],
            text_color="gray60", anchor="w",
        )
        self._breadcrumb_lbl.grid(row=2, column=0, sticky="w", padx=24, pady=(0, 4))

        # Toolbar row — tabs on the left, nav on the right (single row=3)
        toolbar = ctk.CTkFrame(parent, fg_color="transparent")
        toolbar.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 4))

        # Tab buttons (left side)
        tabs_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        tabs_frame.pack(side="left")

        self._tab_btns: dict[str, ctk.CTkButton] = {}
        tab_defs = [
            ("read",     "📖 Read",        _BLUE),
            ("code",     "💻 Code",        _GREEN),
            ("practice", "🏋️ Practice",   _AMBER),
            ("expert",   "🔬 Expert",      _PURPLE),
            ("all",      "📄 Full View",   "#374151"),
        ]
        for key, label, color in tab_defs:
            btn = ctk.CTkButton(
                tabs_frame, text=label, height=30, width=105,
                fg_color=color if key == "read" else "transparent",
                border_width=1, border_color=color,
                text_color="white" if key == "read" else _FG,
                hover_color=color,
                command=lambda k=key, c=color: self._switch_tab(k, c),
            )
            btn.pack(side="left", padx=(0, 4))
            self._tab_btns[key] = btn

        # Nav buttons (right side)
        nav = ctk.CTkFrame(toolbar, fg_color="transparent")
        nav.pack(side="right")
        self._prev_btn = ctk.CTkButton(nav, text="◀ Prev", width=72, height=28,
                                        fg_color="transparent", border_width=1,
                                        command=self._prev_section)
        self._prev_btn.pack(side="left")
        self._pos_lbl = ctk.CTkLabel(nav, text="", font=FONTS["body_sm"],
                                      text_color="gray60")
        self._pos_lbl.pack(side="left", padx=8)
        self._next_btn = ctk.CTkButton(nav, text="Next ▶", width=72, height=28,
                                        fg_color="transparent", border_width=1,
                                        command=self._next_section)
        self._next_btn.pack(side="left")

        # Content textbox
        self._content = ctk.CTkTextbox(parent, wrap="word", state="disabled",
                                        font=_BODY)
        self._content.grid(row=4, column=0, sticky="nsew", padx=20, pady=(0, 14))

    # ── Right ──────────────────────────────────────────────────────────────

    def _build_right(self, parent) -> None:
        def _section_box(title, height):
            ctk.CTkLabel(parent, text=title, font=FONTS["heading_sm"]).pack(
                anchor="w", padx=12, pady=(14, 4)
            )
            box = ctk.CTkTextbox(parent, height=height, state="disabled",
                                  wrap="word", font=("Segoe UI", 11))
            box.pack(fill="x", padx=12, pady=(0, 4))
            return box

        self._keypoints_box  = _section_box("▶  Key Points",      160)
        self._pitfalls_box   = _section_box("⚠️  Common Pitfalls", 130)
        self._tips_box       = _section_box("💡  Expert Tips",     120)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(
            fill="x", padx=12, pady=(10, 8)
        )

        # Progress card
        ctk.CTkLabel(parent, text="Progress", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=12
        )
        self._progress_lbl = ctk.CTkLabel(parent, text="—",
                                           font=FONTS["body_sm"], text_color="gray60")
        self._progress_lbl.pack(anchor="w", padx=12, pady=(2, 8))

        # Export
        ctk.CTkButton(parent, text="📄 Export .docx", height=32,
                      command=self._export).pack(fill="x", padx=12, pady=(0, 4))
        ctk.CTkButton(parent, text="📋 Copy Section", height=30,
                      fg_color="transparent", border_width=1,
                      command=self._copy_section).pack(fill="x", padx=12, pady=(0, 4))

    # ══════════════════════════════════════════════════════════════════════
    # ACTIONS
    # ══════════════════════════════════════════════════════════════════════

    def _generate(self) -> None:
        topic = self._topic_var.get().strip()
        if not topic:
            self._prog_lbl.configure(text="⚠ Enter a topic", text_color=_AMBER)
            return
        self._start_actor(topic, resume_id=None)

    def _resume(self) -> None:
        topic = self._topic_var.get().strip()
        if not topic and not self._course_id:
            self._prog_lbl.configure(text="⚠ Enter a topic to resume", text_color=_AMBER)
            return

        # Find incomplete course
        from app.storage.professor_store import ProfessorStore
        store = ProfessorStore()

        if self._course_id:
            course = store.get_course(self._course_id)
            if course and course.get("status") in ("generating", "paused"):
                self._start_actor(course["topic"], resume_id=self._course_id)
                return

        if topic:
            incomplete = store.get_incomplete_course(topic)
            if incomplete:
                self._start_actor(topic, resume_id=incomplete["id"])
                return

        self._prog_lbl.configure(text="No incomplete course to resume", text_color="gray60")

    def _start_actor(self, topic: str, resume_id=None) -> None:
        from app.actors.professor_actor import ProfessorActor
        from app.actors.actor_registry import registry

        actor = ProfessorActor(topic=topic, resume_course_id=resume_id)
        self._running_id = actor.actor_id
        registry.submit(actor)

        self._gen_btn.configure(state="disabled")
        self._resume_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")
        self._prog_bar.set(0)
        self._prog_lbl.configure(text="Mapping curriculum…", text_color="gray60")
        self._course_title_lbl.configure(text=f"Generating: {topic}…")

    def _stop(self) -> None:
        if self._running_id:
            from app.actors.actor_registry import registry
            registry.cancel(self._running_id)
            self._running_id = None
        self._gen_btn.configure(state="normal")
        self._resume_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._prog_lbl.configure(text="Stopped (progress saved)", text_color=_AMBER)

    def _export(self) -> None:
        if not self._course_id:
            return
        from tkinter import filedialog
        from app.storage.professor_store import ProfessorStore
        course = ProfessorStore().get_course(self._course_id)
        if not course:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
            initialfile=f"{course['title']}.docx",
        )
        if not path:
            return
        try:
            from app.export.word_exporter import export_professor_course
            export_professor_course(course, ProfessorStore().get_all_sections(self._course_id), path)
            self._prog_lbl.configure(text="✓ Exported", text_color=_GREEN)
        except Exception as exc:
            self._prog_lbl.configure(text=f"✗ {exc}", text_color=_RED)

    def _copy_section(self) -> None:
        text = self._get_content_text()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self._prog_lbl.configure(text="✓ Copied to clipboard", text_color=_GREEN)

    # ══════════════════════════════════════════════════════════════════════
    # NAVIGATION
    # ══════════════════════════════════════════════════════════════════════

    def _switch_tab(self, key: str, color: str) -> None:
        self._active_tab = key
        for k, btn in self._tab_btns.items():
            btn.configure(fg_color="transparent", text_color=_FG)
        self._tab_btns[key].configure(fg_color=color, text_color="white")
        self._render_section()

    def _prev_section(self) -> None:
        idx = self._flat_idx()
        if idx > 0:
            self._set_flat_idx(idx - 1)
            self._load_and_render()

    def _next_section(self) -> None:
        total = len(self._flat_sections())
        idx   = self._flat_idx()
        if idx < total - 1:
            self._set_flat_idx(idx + 1)
            self._load_and_render()

    def _flat_sections(self) -> list:
        chapters = self._course.get("curriculum", {}).get("chapters", [])
        result = []
        for ci, ch in enumerate(chapters):
            for si, sec in enumerate(ch.get("sections", [])):
                result.append((ci, si, ch.get("title", ""), sec))
        return result

    def _flat_idx(self) -> int:
        for i, (ci, si, _, __) in enumerate(self._flat_sections()):
            if ci == self._chapter_idx and si == self._section_idx:
                return i
        return 0

    def _set_flat_idx(self, idx: int) -> None:
        secs = self._flat_sections()
        if 0 <= idx < len(secs):
            self._chapter_idx, self._section_idx = secs[idx][0], secs[idx][1]

    def _jump_to(self, ci: int, si: int) -> None:
        self._chapter_idx = ci
        self._section_idx = si
        self._load_and_render()
        self._update_toc()

    def _load_and_render(self) -> None:
        if not self._course_id:
            return
        from app.storage.professor_store import ProfessorStore
        sec = ProfessorStore().get_section(
            self._course_id, self._chapter_idx, self._section_idx
        )
        self._section_data = sec or {}
        self._render_section()
        self._render_right_panel()

    # ══════════════════════════════════════════════════════════════════════
    # RENDER
    # ══════════════════════════════════════════════════════════════════════

    def _render_section(self) -> None:
        if not self._course:
            self._set_content(
                "  Welcome to Professor Mode\n"
                "═" * 70 + "\n\n"
                "  Your AI professor with 10 doctorates and 40 years of teaching\n"
                "  at MIT, IIT, and Oxford is ready to teach you anything.\n\n"
                "  HOW TO GET STARTED\n"
                "─" * 50 + "\n\n"
                "  1. Type any topic in the Topic box on the left\n"
                "     (e.g. 'Python', 'Quantum Mechanics', 'Rocket Engineering')\n\n"
                "  2. Click  ▶ Generate Course\n"
                "     The professor will map a full curriculum — all chapters,\n"
                "     sections, history, theory, code, math, and practice problems.\n\n"
                "  3. Generation runs section-by-section.\n"
                "     You can read completed sections immediately — no need to wait.\n"
                "     If you run out of API quota, just stop and resume tomorrow.\n\n"
                "  KEYBOARD SHORTCUTS\n"
                "─" * 50 + "\n\n"
                "  ◀  Left Arrow   — Previous section\n"
                "  ▶  Right Arrow  — Next section\n\n"
                "  WHAT YOU GET PER SECTION\n"
                "─" * 50 + "\n\n"
                "  📜  History & origin of the concept\n"
                "  🟢  Simple explanation (W3Schools level)\n"
                "  🔵  Deep understanding (MIT level)\n"
                "  🔬  Expert layer (PhD / research level)\n"
                "  📐  Syntax, formulas, and derivations\n"
                "  💻  Worked code examples with output\n"
                "  🏋️  Practice problems at 4 difficulty levels\n"
                "  💡  Expert tips and common pitfalls\n\n"
            )
            return

        sec = self._section_data
        if not sec:
            self._set_content(
                "⏳ This section is not generated yet.\n\n"
                "Generation is in progress — it saves each section as it's completed.\n"
                "Use ◀ Prev to read already-generated sections, or wait for this one."
            )
            return

        # Breadcrumb with reading time estimate
        num = sec.get("section_number", "")
        # Estimate reading time: ~200 words/min, count words in all text fields
        word_count = sum(
            len(str(sec.get(f, "")).split())
            for f in ("historical_context", "concept_simple", "concept_deep",
                      "concept_expert", "theory", "real_world_application", "case_study")
        )
        read_min = max(1, round(word_count / 200))
        self._breadcrumb_lbl.configure(
            text=f"{sec.get('chapter_title','')}  ›  {sec.get('section_title','')}"
                 + (f"  [{num}]" if num else "")
                 + f"    ·  {read_min} min read"
        )

        # Position indicator
        secs  = self._flat_sections()
        total = len(secs)
        flat  = self._flat_idx()
        self._pos_lbl.configure(text=f"{flat+1} / {total}")

        tab = self._active_tab
        if tab == "read":
            self._render_read(sec)
        elif tab == "code":
            self._render_code(sec)
        elif tab == "practice":
            self._render_practice(sec)
        elif tab == "expert":
            self._render_expert(sec)
        else:
            self._render_all(sec)

    # ── Tab: Read ──────────────────────────────────────────────────────────

    def _render_read(self, sec: dict) -> None:
        lines = []

        sec_title = sec.get("section_title", "")
        lines.append(f"  {sec_title}\n")
        lines.append("═" * 70 + "\n\n")

        # Historical context
        if sec.get("historical_context"):
            lines.append("📜  HISTORY & ORIGIN\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['historical_context']}\n\n")

        # Layer 1 — Simple
        if sec.get("concept_simple"):
            lines.append("🟢  SIMPLE UNDERSTANDING\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['concept_simple']}\n\n")

        # Layer 2 — Deep
        if sec.get("concept_deep"):
            lines.append("🔵  DEEP UNDERSTANDING  (MIT Level)\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['concept_deep']}\n\n")

        # Theory
        if sec.get("theory"):
            lines.append("📖  FULL THEORY\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['theory']}\n\n")

        # Syntax / Formula
        if sec.get("syntax_or_formula"):
            lines.append("📐  SYNTAX / FORMULA\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['syntax_or_formula']}\n\n")
            if sec.get("syntax_explanation"):
                lines.append(f"  {sec['syntax_explanation']}\n\n")

        # Math derivation
        if sec.get("mathematical_derivation"):
            lines.append("∑  MATHEMATICAL DERIVATION\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['mathematical_derivation']}\n\n")

        # Real world
        if sec.get("real_world_application"):
            lines.append("🌍  REAL-WORLD APPLICATION\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['real_world_application']}\n\n")

        self._set_content("".join(lines))

    # ── Tab: Code ──────────────────────────────────────────────────────────

    def _render_code(self, sec: dict) -> None:
        lines = []
        sec_title = sec.get("section_title", "")
        lines.append(f"  {sec_title}  —  Code Examples\n")
        lines.append("═" * 70 + "\n\n")

        examples = sec.get("code_examples", [])
        if examples:
            for i, ex in enumerate(examples, 1):
                title = ex.get("title", f"Example {i}")
                code  = ex.get("code", "")
                out   = ex.get("output", "")
                expl  = ex.get("explanation", "")

                lines.append(f"  Example {i}: {title}\n")
                lines.append("─" * 50 + "\n\n")
                if code:
                    lines.append(f"{code}\n\n")
                if out:
                    lines.append(f"  Output:\n  {out}\n\n")
                if expl:
                    lines.append(f"  Explanation:\n  {expl}\n\n")
                lines.append("\n")
        elif sec.get("syntax_or_formula"):
            lines.append(f"  {sec['syntax_or_formula']}\n\n")
            if sec.get("syntax_explanation"):
                lines.append(f"  {sec['syntax_explanation']}\n\n")
            if sec.get("mathematical_derivation"):
                lines.append(f"  Derivation:\n  {sec['mathematical_derivation']}\n\n")
        else:
            lines.append("  No code examples for this section.\n")
            if sec.get("mathematical_derivation"):
                lines.append(f"\n  Mathematical Content:\n\n  {sec['mathematical_derivation']}\n")

        # Case study
        if sec.get("case_study"):
            lines.append("  📊  CASE STUDY\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['case_study']}\n\n")

        self._set_content("".join(lines))

    # ── Tab: Practice ──────────────────────────────────────────────────────

    def _render_practice(self, sec: dict) -> None:
        lines = []
        sec_title = sec.get("section_title", "")
        lines.append(f"  {sec_title}  —  Practice Problems\n")
        lines.append("═" * 70 + "\n\n")

        levels = [
            ("🟢 BEGINNER",      "practice_beginner",     "Confirm basic understanding"),
            ("🔵 INTERMEDIATE",   "practice_intermediate", "Require genuine understanding"),
            ("🟠 ADVANCED",       "practice_advanced",     "IIT / MIT exam level"),
            ("🔴 EXPERT",         "practice_expert",       "Open-ended design challenge"),
        ]
        for label, key, note in levels:
            text = sec.get(key, "")
            if text:
                lines.append(f"  {label}\n")
                lines.append(f"  ({note})\n")
                lines.append("─" * 50 + "\n\n")
                lines.append(f"  {text}\n\n\n")

        self._set_content("".join(lines))

    # ── Tab: Expert ────────────────────────────────────────────────────────

    def _render_expert(self, sec: dict) -> None:
        lines = []
        sec_title = sec.get("section_title", "")
        lines.append(f"  {sec_title}  —  Expert Layer\n")
        lines.append("═" * 70 + "\n\n")

        if sec.get("concept_expert"):
            lines.append("🔬  EXPERT INSIGHT  (PhD Level)\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['concept_expert']}\n\n")

        if sec.get("case_study"):
            lines.append("📊  CASE STUDY\n")
            lines.append("─" * 50 + "\n")
            lines.append(f"  {sec['case_study']}\n\n")

        if sec.get("expert_tips"):
            lines.append("💡  EXPERT TIPS\n")
            lines.append("─" * 50 + "\n")
            for tip in sec["expert_tips"]:
                lines.append(f"  ✦  {tip}\n")
            lines.append("\n")

        if sec.get("common_pitfalls"):
            lines.append("⚠️  COMMON PITFALLS\n")
            lines.append("─" * 50 + "\n")
            for pit in sec["common_pitfalls"]:
                lines.append(f"  ✗  {pit}\n")
            lines.append("\n")

        self._set_content("".join(lines))

    # ── Tab: Full View ─────────────────────────────────────────────────────

    def _render_all(self, sec: dict) -> None:
        lines = []
        sec_title = sec.get("section_title", "")
        ch_title  = sec.get("chapter_title", "")
        num = sec.get("section_number", "")
        lines.append(f"  {ch_title}  ›  [{num}] {sec_title}\n")
        lines.append("═" * 70 + "\n\n")

        ordered = [
            ("📜 History & Origin",          "historical_context"),
            ("🟢 Simple Understanding",       "concept_simple"),
            ("🔵 Deep Understanding (MIT)",   "concept_deep"),
            ("🔬 Expert Layer (PhD)",         "concept_expert"),
            ("📖 Full Theory",                "theory"),
            ("📐 Syntax / Formula",           "syntax_or_formula"),
            ("∑  Math Derivation",            "mathematical_derivation"),
            ("🌍 Real-World Application",     "real_world_application"),
            ("📊 Case Study",                 "case_study"),
        ]
        for label, key in ordered:
            val = sec.get(key, "")
            if val:
                lines.append(f"  {label}\n")
                lines.append("─" * 50 + "\n")
                lines.append(f"  {val}\n\n")

        # Code examples
        examples = sec.get("code_examples", [])
        if examples:
            lines.append("  💻 Code Examples\n")
            lines.append("─" * 50 + "\n")
            for i, ex in enumerate(examples, 1):
                lines.append(f"\n  Example {i}: {ex.get('title','')}\n\n")
                if ex.get("code"):
                    lines.append(f"{ex['code']}\n")
                if ex.get("output"):
                    lines.append(f"\n  Output: {ex['output']}\n")
                if ex.get("explanation"):
                    lines.append(f"  {ex['explanation']}\n")
            lines.append("\n")

        if sec.get("syntax_explanation"):
            lines.append(f"  {sec['syntax_explanation']}\n\n")

        # Key points
        if sec.get("key_points"):
            lines.append("  ▶ Key Points\n" + "─" * 50 + "\n")
            for kp in sec["key_points"]:
                lines.append(f"  •  {kp}\n")
            lines.append("\n")

        # Common pitfalls
        if sec.get("common_pitfalls"):
            lines.append("  ⚠️ Common Pitfalls\n" + "─" * 50 + "\n")
            for pit in sec["common_pitfalls"]:
                lines.append(f"  ✗  {pit}\n")
            lines.append("\n")

        # Expert tips
        if sec.get("expert_tips"):
            lines.append("  💡 Expert Tips\n" + "─" * 50 + "\n")
            for tip in sec["expert_tips"]:
                lines.append(f"  ✦  {tip}\n")
            lines.append("\n")

        # Practice
        p_levels = [
            ("🟢 Beginner",   "practice_beginner"),
            ("🔵 Intermediate","practice_intermediate"),
            ("🟠 Advanced",   "practice_advanced"),
            ("🔴 Expert",     "practice_expert"),
        ]
        has_practice = any(sec.get(k) for _, k in p_levels)
        if has_practice:
            lines.append("  🏋️ Practice\n" + "─" * 50 + "\n\n")
            for label, key in p_levels:
                if sec.get(key):
                    lines.append(f"  [{label}]  {sec[key]}\n\n")

        self._set_content("".join(lines))

    # ── Right panel ────────────────────────────────────────────────────────

    def _render_right_panel(self) -> None:
        sec = self._section_data

        def _fill(box, items, prefix="•"):
            box.configure(state="normal")
            box.delete("1.0", "end")
            if isinstance(items, list) and items:
                for item in items:
                    box.insert("end", f"{prefix}  {item}\n\n")
            elif isinstance(items, str) and items:
                box.insert("end", items)
            else:
                box.insert("end", "—")
            box.configure(state="disabled")

        _fill(self._keypoints_box,  sec.get("key_points",      []), "▶")
        _fill(self._pitfalls_box,   sec.get("common_pitfalls", []), "✗")
        _fill(self._tips_box,       sec.get("expert_tips",     []), "✦")

        # Progress
        if self._course:
            gen   = self._course.get("generated_sections", 0)
            total = self._course.get("total_sections", 0)
            pct   = int(gen / total * 100) if total else 0
            color = _GREEN if pct == 100 else _AMBER
            self._progress_lbl.configure(
                text=f"{gen}/{total} sections  ({pct}%)",
                text_color=color,
            )

    # ══════════════════════════════════════════════════════════════════════
    # TOC + Library
    # ══════════════════════════════════════════════════════════════════════

    def _update_toc(self) -> None:
        for w in self._toc_frame.winfo_children():
            w.destroy()
        if not self._course:
            return
        chapters = self._course.get("curriculum", {}).get("chapters", [])
        from app.storage.professor_store import ProfessorStore
        store = ProfessorStore()

        for ci, ch in enumerate(chapters):
            ctk.CTkLabel(
                self._toc_frame,
                text=f"Ch {ci+1}: {ch.get('title','')[:28]}",
                font=FONTS["body_sm"], text_color="gray70", anchor="w",
            ).pack(fill="x", pady=(6, 1))

            for si, sec_title in enumerate(ch.get("sections", [])):
                is_active = (ci == self._chapter_idx and si == self._section_idx)
                is_done   = store.is_section_done(self._course_id or -1, ci, si)

                indicator = "✓" if is_done else "○"
                ic_color  = _GREEN if is_done else "gray50"

                row = ctk.CTkFrame(self._toc_frame, fg_color="transparent")
                row.pack(fill="x", pady=1)

                ctk.CTkLabel(row, text=indicator, font=FONTS["body_sm"],
                              text_color=ic_color, width=14).pack(side="left")
                btn = ctk.CTkButton(
                    row,
                    text=f"{sec_title[:28]}",
                    anchor="w", height=22, corner_radius=4,
                    font=FONTS["body_sm"],
                    fg_color=("gray80","gray30") if is_active else "transparent",
                    hover_color=("gray75","gray25"),
                    command=lambda c=ci, s=si: self._jump_to(c, s),
                )
                btn.pack(side="left", fill="x", expand=True)

    def _load_course(self, course_id: int) -> None:
        from app.storage.professor_store import ProfessorStore
        course = ProfessorStore().get_course(course_id)
        if not course:
            return
        self._course_id    = course_id
        self._course       = course
        self._chapter_idx  = 0
        self._section_idx  = 0

        self._course_title_lbl.configure(text=course.get("title", ""))
        self._tagline_lbl.configure(text=course.get("tagline", ""))
        gen   = course.get("generated_sections", 0)
        total = course.get("total_sections", 0)
        self._prog_bar.set(gen / total if total else 0)
        self._prog_lbl.configure(
            text=f"{gen}/{total} sections"
                 + (" — Complete" if course.get("status") == "ready" else " — In progress"),
            text_color=_GREEN if course.get("status") == "ready" else _AMBER,
        )

        self._update_toc()
        self._load_and_render()

    def _load_library(self) -> None:
        for w in self._library_frame.winfo_children():
            w.destroy()
        try:
            from app.storage.professor_store import ProfessorStore
            courses = ProfessorStore().list_courses()
        except Exception:
            courses = []
        if not courses:
            ctk.CTkLabel(self._library_frame, text="No courses yet.",
                         font=FONTS["body_sm"], text_color="gray50").pack()
            return
        for c in courses[:8]:
            gen    = c.get("generated_sections", 0)
            total  = c.get("total_sections", 0)
            pct    = int(gen / total * 100) if total else 0
            status = c.get("status", "")
            color  = _GREEN if status == "ready" else _AMBER
            row = ctk.CTkFrame(self._library_frame, corner_radius=6, cursor="hand2")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"👨‍🏫 {c['topic'][:24]}",
                         font=FONTS["body_sm"], anchor="w").pack(side="left", padx=8, pady=4)
            ctk.CTkLabel(row, text=f"{pct}%", font=FONTS["body_sm"],
                         text_color=color).pack(side="right", padx=8)
            cid = c["id"]
            for w in (row,) + tuple(row.winfo_children()):
                w.bind("<Button-1>", lambda _e, i=cid: self._load_course(i))

    # ══════════════════════════════════════════════════════════════════════
    # EVENT BUS
    # ══════════════════════════════════════════════════════════════════════

    def _subscribe(self) -> None:
        bus.subscribe(ACTOR_PROGRESS,          self._on_progress)
        bus.subscribe(ACTOR_COMPLETED,         self._on_completed)
        bus.subscribe(ACTOR_FAILED,            self._on_failed)
        bus.subscribe(PROFESSOR_SECTION_READY, self._on_section_ready)
        bus.subscribe(PROFESSOR_COURSE_READY,  self._on_course_ready)

    def destroy(self) -> None:
        bus.unsubscribe(ACTOR_PROGRESS,          self._on_progress)
        bus.unsubscribe(ACTOR_COMPLETED,         self._on_completed)
        bus.unsubscribe(ACTOR_FAILED,            self._on_failed)
        bus.unsubscribe(PROFESSOR_SECTION_READY, self._on_section_ready)
        bus.unsubscribe(PROFESSOR_COURSE_READY,  self._on_course_ready)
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
        course_id = data.get("result")
        self.after(0, self._apply_completed, course_id)

    def _on_failed(self, data: dict) -> None:
        if data.get("actor_id") != self._running_id:
            return
        self._running_id = None
        self.after(0, self._apply_failed, data.get("error", ""))

    def _on_section_ready(self, data: dict) -> None:
        course_id = data.get("course_id")
        if course_id != self._course_id:
            return
        gen   = data.get("generated", 0)
        total = data.get("total", 1)
        self.after(0, self._apply_section_ready, gen, total, data)

    def _on_course_ready(self, data: dict) -> None:
        course_id = data.get("course_id")
        if course_id:
            self.after(0, self._load_course, course_id)
            self.after(0, self._load_library)

    def _apply_progress(self, pct: float, msg: str) -> None:
        self._prog_bar.set(pct)
        self._prog_lbl.configure(text=msg, text_color="gray60")

    def _apply_completed(self, course_id) -> None:
        self._gen_btn.configure(state="normal")
        self._resume_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        self._prog_bar.set(1.0)
        self._prog_lbl.configure(text="✓ Complete!", text_color=_GREEN)
        self._load_library()
        if course_id:
            self._load_course(course_id)

    def _apply_failed(self, error: str) -> None:
        self._gen_btn.configure(state="normal")
        self._resume_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")
        err_lower = error.lower()
        if "quota" in err_lower or "429" in err_lower or "rate" in err_lower:
            self._prog_lbl.configure(
                text="⚠️ API quota exhausted — progress saved. Resume tomorrow.",
                text_color=_AMBER,
            )
        else:
            self._prog_lbl.configure(text=f"✗ {error[:60]}", text_color=_RED)

    def _apply_section_ready(self, gen: int, total: int, data: dict) -> None:
        self._prog_bar.set(gen / total if total else 0)
        self._prog_lbl.configure(
            text=f"[{data.get('section_number','')}] {data.get('section_title','')[:40]}",
            text_color="gray60"
        )
        # Reload course to get updated counts
        if self._course_id:
            from app.storage.professor_store import ProfessorStore
            self._course = ProfessorStore().get_course(self._course_id) or self._course
        self._update_toc()
        self._render_right_panel()

        # Auto-navigate to first generated section if we're at an empty one
        if not self._section_data.get("concept_simple"):
            self._load_and_render()

    # ── Keyboard bindings ─────────────────────────────────────────────────

    def _bind_keys(self) -> None:
        try:
            root = self.winfo_toplevel()
            root.bind("<Left>",  lambda _e: self._prev_section(), add="+")
            root.bind("<Right>", lambda _e: self._next_section(), add="+")
        except Exception:
            pass

    # ── Helpers ───────────────────────────────────────────────────────────

    def _set_content(self, text: str) -> None:
        self._content.configure(state="normal")
        self._content.delete("1.0", "end")
        if text:
            self._content.insert("end", text)
        self._content.configure(state="disabled")
        # Auto-scroll to top on every content change
        self._content.see("1.0")

    def _get_content_text(self) -> str:
        self._content.configure(state="normal")
        text = self._content.get("1.0", "end")
        self._content.configure(state="disabled")
        return text
