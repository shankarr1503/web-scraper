"""
Course Builder View — three-panel layout:
  Left:   Module tree
  Center: Content editor (with live grammar check)
  Right:  Tools panel (generate, AI improve, export)
"""
from __future__ import annotations

import json
import customtkinter as ctk
from typing import Optional

from app.ui.theme import FONTS, DOMAIN_COLORS, SEVERITY_COLORS
from app.ui.widgets.grammar_panel import GrammarPanel
from app.core.event_bus import bus, ACTOR_COMPLETED, ACTOR_FAILED
from app.core.app_state import state
from app.domains import DOMAIN_DISPLAY_NAMES, get_domain
from app.storage.project_store import ProjectStore, CourseProject
from app.actors.actor_registry import registry
from app.actors.course_builder_actor import CourseBuilderActor
from app.actors.grammar_check_actor import GrammarCheckActor
from app.utils.thread_utils import Debouncer
from app.utils.text_utils import word_count


class CourseBuilderView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate    = navigate_fn
        self._project: Optional[CourseProject] = None
        self._active_module_idx: int = -1
        self._grammar_panel: Optional[GrammarPanel] = None
        self._debouncer    = Debouncer(self._trigger_grammar_check, delay_ms=600)
        self._grammar_actor_id: Optional[str] = None
        self._build()
        bus.subscribe(ACTOR_COMPLETED, self._on_actor_completed)
        bus.subscribe(ACTOR_FAILED,    self._on_actor_failed)

    def _build(self) -> None:
        # ── Top toolbar ───────────────────────────────────────────────────
        toolbar = ctk.CTkFrame(self, height=48, corner_radius=0)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)

        ctk.CTkLabel(toolbar, text="📚  Course Builder", font=FONTS["heading_md"]).pack(
            side="left", padx=16, pady=12
        )
        ctk.CTkButton(toolbar, text="💾 Save", width=90, height=30, font=FONTS["body_sm"],
                      command=self._save).pack(side="right", padx=6, pady=9)
        ctk.CTkButton(toolbar, text="📤 Export", width=90, height=30, font=FONTS["body_sm"],
                      command=self._show_export_dialog).pack(side="right", padx=2, pady=9)
        ctk.CTkButton(toolbar, text="+ New Course", width=110, height=30, font=FONTS["body_sm"],
                      fg_color="#1D4ED8", hover_color="#1E40AF",
                      command=self._show_new_course_dialog).pack(side="right", padx=8, pady=9)

        # ── Main content area (3 columns) ─────────────────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)

        # Left: module tree
        self._tree_frame = ctk.CTkScrollableFrame(content, width=220, label_text="  Modules")
        self._tree_frame.pack(side="left", fill="y", padx=(8,4), pady=8)

        # Center: editor
        editor_frame = ctk.CTkFrame(content, corner_radius=8)
        editor_frame.pack(side="left", fill="both", expand=True, padx=4, pady=8)
        self._build_editor(editor_frame)

        # Right: tools
        tools_frame = ctk.CTkFrame(content, width=220, corner_radius=8)
        tools_frame.pack(side="right", fill="y", padx=(4,8), pady=8)
        self._build_tools_panel(tools_frame)

        self._show_empty_state()

    def _build_editor(self, parent) -> None:
        # Header row
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=8, pady=(8,0))

        self._module_title_var = ctk.StringVar(value="Select or generate a module")
        self._module_title_entry = ctk.CTkEntry(
            hdr, textvariable=self._module_title_var,
            font=FONTS["heading_md"], height=32,
        )
        self._module_title_entry.pack(fill="x", expand=True, side="left")

        self._word_count_lbl = ctk.CTkLabel(hdr, text="0 words", font=FONTS["body_sm"],
                                             text_color="gray50")
        self._word_count_lbl.pack(side="right", padx=8)

        # Text editor
        self._editor = ctk.CTkTextbox(parent, font=FONTS["body"], wrap="word", undo=True)
        self._editor.pack(fill="both", expand=True, padx=8, pady=8)
        self._editor.bind("<KeyRelease>", self._on_text_change)

        # Grammar panel strip (embedded below editor)
        self._grammar_strip = ctk.CTkLabel(
            parent, text="", font=FONTS["body_sm"], text_color="gray50", height=20
        )
        self._grammar_strip.pack(fill="x", padx=8, pady=(0,4))

    def _build_tools_panel(self, parent) -> None:
        ctk.CTkLabel(parent, text="AI Tools", font=FONTS["heading_sm"]).pack(pady=(12,4), padx=12)

        ctk.CTkButton(
            parent, text="✨ Improve Content", command=self._ai_improve,
            height=32, font=FONTS["body_sm"],
        ).pack(fill="x", padx=8, pady=3)

        ctk.CTkButton(
            parent, text="📝 Generate Exercises", command=self._generate_exercises,
            height=32, font=FONTS["body_sm"],
        ).pack(fill="x", padx=8, pady=3)

        ctk.CTkButton(
            parent, text="❓ Generate Quiz", command=self._generate_quiz,
            height=32, font=FONTS["body_sm"],
        ).pack(fill="x", padx=8, pady=3)

        ctk.CTkButton(
            parent, text="🎯 Learning Objectives", command=self._gen_objectives,
            height=32, font=FONTS["body_sm"],
        ).pack(fill="x", padx=8, pady=3)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=8, pady=8)

        ctk.CTkLabel(parent, text="Module Stats", font=FONTS["heading_sm"]).pack(pady=(0,4), padx=12)
        self._stats_lbl = ctk.CTkLabel(parent, text="—", font=FONTS["body_sm"],
                                        text_color="gray60", wraplength=190)
        self._stats_lbl.pack(padx=12)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=8, pady=8)

        # Grammar summary
        ctk.CTkLabel(parent, text="Grammar Summary", font=FONTS["heading_sm"]).pack(pady=(0,4), padx=12)
        self._grammar_summary_lbl = ctk.CTkLabel(
            parent, text="Type to check…", font=FONTS["body_sm"],
            text_color="gray60", wraplength=190,
        )
        self._grammar_summary_lbl.pack(padx=12)

    # ── Module tree ───────────────────────────────────────────────────────

    def _render_tree(self) -> None:
        for w in self._tree_frame.winfo_children():
            w.destroy()
        if not self._project:
            return
        for i, mod in enumerate(self._project.modules):
            is_active = i == self._active_module_idx
            btn = ctk.CTkButton(
                self._tree_frame,
                text=f"  {i+1}. {mod.title[:22]}",
                anchor="w", height=34, corner_radius=6,
                font=FONTS["body_sm"],
                fg_color=("gray80","gray25") if is_active else "transparent",
                hover_color=("gray75","gray30"),
                command=lambda idx=i: self._select_module(idx),
            )
            btn.pack(fill="x", padx=4, pady=2)

    # ── Module selection & editing ────────────────────────────────────────

    def _select_module(self, idx: int) -> None:
        if not self._project or idx >= len(self._project.modules):
            return
        self._active_module_idx = idx
        mod = self._project.modules[idx]
        self._module_title_var.set(mod.title)

        # Build editor text from content dict
        c    = mod.content
        text = f"# {mod.title}\n\n"
        if c.get("introduction"):
            text += c["introduction"] + "\n\n"
        for section in c.get("sections", []):
            if section.get("title"):
                text += f"## {section['title']}\n\n"
            if section.get("content"):
                text += section["content"] + "\n\n"
        if c.get("summary"):
            text += f"## Summary\n\n{c['summary']}\n\n"

        self._editor.delete("1.0", "end")
        self._editor.insert("1.0", text)
        self._update_word_count()
        self._update_stats(mod)
        self._render_tree()

    def _on_text_change(self, _event=None) -> None:
        self._update_word_count()
        domain = state.active_domain
        text   = self._editor.get("1.0", "end")
        self._debouncer.call(text, domain)

    def _update_word_count(self) -> None:
        text = self._editor.get("1.0", "end")
        wc   = word_count(text)
        self._word_count_lbl.configure(text=f"{wc:,} words")

    def _update_stats(self, mod) -> None:
        c = mod.content
        sections  = len(c.get("sections", []))
        exercises = len(c.get("exercises", []))
        quiz      = len(c.get("quiz_questions", []))
        hours     = c.get("duration_hours", 2)
        self._stats_lbl.configure(
            text=f"Sections: {sections}\nExercises: {exercises}\nQuiz: {quiz} Q\nDuration: {hours}h"
        )

    # ── Grammar ───────────────────────────────────────────────────────────

    def _trigger_grammar_check(self, text: str, domain: str) -> None:
        actor = GrammarCheckActor(text=text, domain=domain)
        self._grammar_actor_id = actor.actor_id
        registry.submit(actor)

    def _on_actor_completed(self, data: dict) -> None:
        actor_id = data.get("actor_id")
        result   = data.get("result")

        # Grammar check result
        if actor_id == self._grammar_actor_id:
            issues = result if isinstance(result, list) else []
            severity_rank = {"error": 3, "warning": 2, "suggestion": 1}
            summary = {
                "errors":      sum(1 for i in issues if i.severity == "error"),
                "warnings":    sum(1 for i in issues if i.severity == "warning"),
                "suggestions": sum(1 for i in issues if i.severity == "suggestion"),
            }
            self.after(0, self._apply_grammar_results, issues, summary)
            return

        # Course builder finished — auto-load the new project
        if isinstance(result, int):
            try:
                proj = ProjectStore().get_course_project(result)
                if proj:
                    self.after(0, self.load_project, proj)
            except Exception:
                pass

    def _on_actor_failed(self, data: dict) -> None:
        pass

    def _apply_grammar_results(self, issues, summary) -> None:
        e = summary.get("errors", 0)
        w = summary.get("warnings", 0)
        s = summary.get("suggestions", 0)
        color = "#EF4444" if e > 0 else "#F59E0B" if w > 0 else "#22C55E"
        self._grammar_summary_lbl.configure(
            text=f"🔴 {e} errors\n🟡 {w} warnings\n🔵 {s} suggestions",
            text_color=color,
        )
        self._grammar_strip.configure(
            text=f"{e} errors · {w} warnings · {s} suggestions",
            text_color=color,
        )
        # Highlight first error in editor
        self._editor.tag_remove("grammar_error", "1.0", "end")
        for issue in issues[:20]:
            if issue.severity == "error":
                start_idx = f"1.0 + {issue.start} chars"
                end_idx   = f"1.0 + {issue.end} chars"
                try:
                    self._editor.tag_add("grammar_error", start_idx, end_idx)
                    self._editor.tag_config("grammar_error", underline=True, foreground="#EF4444")
                except Exception:
                    pass

    # ── New Course Dialog ─────────────────────────────────────────────────

    def _show_new_course_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("New Course")
        dlg.geometry("480x500")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Create New Course", font=FONTS["heading_lg"]).pack(pady=(20,8))

        # Title
        ctk.CTkLabel(dlg, text="Course Title", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        title_var = ctk.StringVar()
        ctk.CTkEntry(dlg, textvariable=title_var, placeholder_text="e.g. Introduction to Python Programming").pack(
            fill="x", padx=20, pady=(0,8)
        )

        # Domain
        ctk.CTkLabel(dlg, text="Domain", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        domain_var = ctk.StringVar(value="computer_science")
        ctk.CTkComboBox(dlg, variable=domain_var,
                        values=list(DOMAIN_DISPLAY_NAMES.keys())).pack(fill="x", padx=20, pady=(0,8))

        # Level
        ctk.CTkLabel(dlg, text="Level", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        level_var = ctk.StringVar(value="Intermediate")
        ctk.CTkComboBox(dlg, variable=level_var,
                        values=["Beginner","Intermediate","Advanced","Expert"]).pack(fill="x", padx=20, pady=(0,8))

        # Modules count
        ctk.CTkLabel(dlg, text="Number of Modules", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        modules_var = ctk.IntVar(value=6)
        ctk.CTkSlider(dlg, from_=2, to=16, number_of_steps=14, variable=modules_var).pack(
            fill="x", padx=20, pady=(0,2)
        )
        modules_lbl = ctk.CTkLabel(dlg, textvariable=ctk.StringVar(), font=FONTS["body_sm"])
        modules_lbl.pack()
        def _upd(*_): modules_lbl.configure(text=f"{int(modules_var.get())} modules")
        modules_var.trace_add("write", _upd); _upd()

        # Use research context checkbox
        use_research_var = ctk.BooleanVar(value=bool(state.research_result))
        ctk.CTkCheckBox(dlg, text="Use current research context",
                        variable=use_research_var).pack(padx=20, pady=4, anchor="w")

        def _create() -> None:
            t  = title_var.get().strip()
            if not t:
                return
            research_ctx = ""
            if use_research_var.get() and state.research_result:
                research_ctx = state.research_result.get("context_text", "")

            actor = CourseBuilderActor(
                title=t,
                domain=domain_var.get(),
                level=level_var.get(),
                num_modules=int(modules_var.get()),
                research_context=research_ctx,
            )
            state.active_domain = domain_var.get()
            registry.submit(actor)
            dlg.destroy()

        ctk.CTkButton(dlg, text="🚀 Generate Course", command=_create,
                      height=38, fg_color="#1D4ED8").pack(padx=20, pady=16, fill="x")

    # ── Save ──────────────────────────────────────────────────────────────

    def _save(self) -> None:
        if not self._project or self._active_module_idx < 0:
            return
        text  = self._editor.get("1.0", "end")
        title = self._module_title_var.get()
        mod   = self._project.modules[self._active_module_idx]
        mod.content["_raw_text"] = text
        mod.title = title
        ProjectStore().save_module(
            project_id=self._project.id,
            order_index=mod.order_index,
            title=title,
            content=mod.content,
            module_id=mod.id,
        )
        state.mark_clean()
        bus.publish("project.saved", {})

    # ── Export shortcut ───────────────────────────────────────────────────

    def _show_export_dialog(self) -> None:
        if self._navigate:
            self._navigate("export")

    # ── AI helpers (stubs that call Gemini via GeminiClient) ──────────────

    def _ai_improve(self) -> None:
        if not self._project or self._active_module_idx < 0:
            return
        text = self._editor.get("1.0", "end").strip()
        if not text:
            return
        from app.ai.gemini_client import get_client
        from app.domains import get_domain
        domain = get_domain(state.active_domain)
        prompt = f"Improve and expand this educational content. Keep structure:\n\n{text[:3000]}"
        def _do():
            result = get_client().generate(prompt, domain.get_ai_system_prompt())
            self.after(0, lambda: (self._editor.delete("1.0","end"),
                                   self._editor.insert("1.0", result)))
        from app.utils.thread_utils import run_in_thread
        run_in_thread(_do)

    def _generate_exercises(self) -> None:
        text = self._editor.get("1.0", "end").strip()
        if not text:
            return
        self._ai_tool_call(
            "Generate 5 practical exercises for this module content. "
            "Format each as: [Title] — [Description] — [Difficulty: Easy/Medium/Hard]\n\n"
            + text[:3000]
        )

    def _generate_quiz(self) -> None:
        text = self._editor.get("1.0", "end").strip()
        if not text:
            return
        self._ai_tool_call(
            "Generate 5 multiple-choice quiz questions for this module. "
            "Format: Q: [question]\nA) ... B) ... C) ... D) ...\nAnswer: [letter]\n\n"
            + text[:3000]
        )

    def _gen_objectives(self) -> None:
        text = self._editor.get("1.0", "end").strip()
        if not text:
            return
        self._ai_tool_call(
            "Write 6 Bloom's taxonomy learning objectives for this module content. "
            "Each must start with a measurable action verb (e.g. Analyse, Design, Apply).\n\n"
            + text[:3000]
        )

    def _ai_tool_call(self, prompt: str) -> None:
        from app.ai.gemini_client import get_client
        from app.domains import get_domain
        from app.utils.thread_utils import run_in_thread
        domain = get_domain(state.active_domain)
        def _do():
            result = get_client().generate(prompt, domain.get_ai_system_prompt())
            self.after(0, lambda: (
                self._editor.delete("1.0", "end"),
                self._editor.insert("1.0", result),
            ))
        run_in_thread(_do)

    # ── Empty state ───────────────────────────────────────────────────────

    def _show_empty_state(self) -> None:
        self._editor.insert("1.0", "← Click 'New Course' to generate a course\n   or select an existing project.")
        self._editor.configure(state="disabled")

    # ── Load existing project ─────────────────────────────────────────────

    def load_project(self, project: CourseProject) -> None:
        self._project = project
        state.current_project = project
        state.active_domain   = project.domain
        self._editor.configure(state="normal")
        self._editor.delete("1.0", "end")
        self._render_tree()
        if project.modules:
            self._select_module(0)
        self._debouncer.bind_app_root(self)
