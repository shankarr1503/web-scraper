"""
Book Writer View — chapter tree + rich text editor + AI tools.
"""
from __future__ import annotations

import customtkinter as ctk
from typing import Optional

from app.ui.theme import FONTS, DOMAIN_COLORS
from app.core.event_bus import bus, ACTOR_COMPLETED, ACTOR_FAILED
from app.core.app_state import state
from app.domains import DOMAIN_DISPLAY_NAMES
from app.storage.project_store import ProjectStore, BookProject
from app.actors.actor_registry import registry
from app.actors.book_writer_actor import BookWriterActor
from app.actors.grammar_check_actor import GrammarCheckActor
from app.utils.thread_utils import Debouncer
from app.utils.text_utils import word_count


class BookWriterView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate = navigate_fn
        self._project: Optional[BookProject] = None
        self._active_chapter_idx: int = -1
        self._debouncer  = Debouncer(self._trigger_grammar_check, 700)
        self._grammar_id: Optional[str] = None
        self._build()
        bus.subscribe(ACTOR_COMPLETED, self._on_actor_completed)

    def _build(self) -> None:
        # ── Toolbar ───────────────────────────────────────────────────────
        toolbar = ctk.CTkFrame(self, height=48, corner_radius=0)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        ctk.CTkLabel(toolbar, text="📖  Book Writer", font=FONTS["heading_md"]).pack(
            side="left", padx=16, pady=12
        )
        ctk.CTkButton(toolbar, text="💾 Save", width=90, height=30, font=FONTS["body_sm"],
                      command=self._save).pack(side="right", padx=6, pady=9)
        ctk.CTkButton(toolbar, text="📤 Export", width=90, height=30, font=FONTS["body_sm"],
                      command=lambda: self._navigate and self._navigate("export")).pack(side="right", padx=2, pady=9)
        ctk.CTkButton(toolbar, text="+ New Book", width=110, height=30,
                      font=FONTS["body_sm"], fg_color="#065F46", hover_color="#047857",
                      command=self._show_new_book_dialog).pack(side="right", padx=8, pady=9)

        # ── Layout ────────────────────────────────────────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)

        self._chapter_frame = ctk.CTkScrollableFrame(content, width=220, label_text="  Chapters")
        self._chapter_frame.pack(side="left", fill="y", padx=(8,4), pady=8)

        editor_frame = ctk.CTkFrame(content, corner_radius=8)
        editor_frame.pack(side="left", fill="both", expand=True, padx=4, pady=8)
        self._build_editor(editor_frame)

        tools = ctk.CTkFrame(content, width=220)
        tools.pack(side="right", fill="y", padx=(4,8), pady=8)
        self._build_tools(tools)

        self._show_empty()

    def _build_editor(self, parent) -> None:
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=8, pady=(8,0))

        self._chapter_title_var = ctk.StringVar(value="Select or generate a chapter")
        ctk.CTkEntry(hdr, textvariable=self._chapter_title_var,
                     font=FONTS["heading_md"], height=32).pack(fill="x", expand=True, side="left")

        self._wc_lbl = ctk.CTkLabel(hdr, text="0 words", font=FONTS["body_sm"], text_color="gray50")
        self._wc_lbl.pack(side="right", padx=8)

        self._editor = ctk.CTkTextbox(parent, font=FONTS["body"], wrap="word", undo=True)
        self._editor.pack(fill="both", expand=True, padx=8, pady=8)
        self._editor.bind("<KeyRelease>", self._on_text_change)

        self._grammar_strip = ctk.CTkLabel(parent, text="", font=FONTS["body_sm"],
                                            text_color="gray50", height=20)
        self._grammar_strip.pack(fill="x", padx=8, pady=(0,4))

    def _build_tools(self, parent) -> None:
        ctk.CTkLabel(parent, text="AI Writing Tools", font=FONTS["heading_sm"]).pack(pady=(12,4), padx=12)
        for label, cmd in [
            ("✨ Expand Section",    self._ai_expand),
            ("🗒️ Simplify Text",    self._ai_simplify),
            ("📋 Key Terms",        self._extract_key_terms),
            ("❓ Review Questions", self._gen_review_questions),
            ("📚 Add References",   self._gen_references),
            ("📖 Generate Glossary",self._gen_glossary),
        ]:
            ctk.CTkButton(parent, text=label, command=cmd, height=32,
                          font=FONTS["body_sm"]).pack(fill="x", padx=8, pady=2)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=8, pady=8)
        ctk.CTkLabel(parent, text="Writing Stats", font=FONTS["heading_sm"]).pack(padx=12)
        self._stats_lbl = ctk.CTkLabel(parent, text="—", font=FONTS["body_sm"],
                                        text_color="gray60", wraplength=190)
        self._stats_lbl.pack(padx=12, pady=4)

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=8, pady=4)
        ctk.CTkLabel(parent, text="Grammar", font=FONTS["heading_sm"]).pack(padx=12)
        self._grammar_lbl = ctk.CTkLabel(parent, text="Type to check…", font=FONTS["body_sm"],
                                          text_color="gray60", wraplength=190)
        self._grammar_lbl.pack(padx=12, pady=4)

    # ── Chapter tree ──────────────────────────────────────────────────────

    def _render_chapters(self) -> None:
        for w in self._chapter_frame.winfo_children():
            w.destroy()
        if not self._project:
            return
        for i, ch in enumerate(self._project.chapters):
            if ch.title == "__meta__":
                continue
            is_active = i == self._active_chapter_idx
            ctk.CTkButton(
                self._chapter_frame,
                text=f"  Ch.{ch.order_index+1} {ch.title[:18]}",
                anchor="w", height=34, corner_radius=6, font=FONTS["body_sm"],
                fg_color=("gray80","gray25") if is_active else "transparent",
                hover_color=("gray75","gray30"),
                command=lambda idx=i: self._select_chapter(idx),
            ).pack(fill="x", padx=4, pady=2)

    def _select_chapter(self, idx: int) -> None:
        if not self._project or idx >= len(self._project.chapters):
            return
        self._active_chapter_idx = idx
        ch = self._project.chapters[idx]
        self._chapter_title_var.set(ch.title)
        c  = ch.content
        text = f"# {ch.title}\n\n"
        if c.get("introduction"):
            text += c["introduction"] + "\n\n"
        for sec in c.get("sections", []):
            if sec.get("title"):
                text += f"## {sec['title']}\n\n"
            if sec.get("content"):
                text += sec["content"] + "\n\n"
        if c.get("summary"):
            text += f"## Summary\n\n{c['summary']}\n"
        self._editor.delete("1.0", "end")
        self._editor.insert("1.0", text)
        self._update_wc()
        wc = word_count(text)
        sections = len(c.get("sections", []))
        self._stats_lbl.configure(text=f"Words: {wc:,}\nSections: {sections}\nKey terms: {len(c.get('key_terms',[]))}")
        self._render_chapters()

    def _on_text_change(self, _e=None) -> None:
        self._update_wc()
        self._debouncer.call(self._editor.get("1.0","end"), state.active_domain)

    def _update_wc(self) -> None:
        wc = word_count(self._editor.get("1.0","end"))
        self._wc_lbl.configure(text=f"{wc:,} words")

    def _trigger_grammar_check(self, text: str, domain: str) -> None:
        actor = GrammarCheckActor(text=text, domain=domain)
        self._grammar_id = actor.actor_id
        registry.submit(actor)

    def _on_actor_completed(self, data: dict) -> None:
        if data.get("actor_id") == self._grammar_id:
            issues = data.get("result", [])
            e = sum(1 for i in issues if i.severity=="error")
            w = sum(1 for i in issues if i.severity=="warning")
            s = sum(1 for i in issues if i.severity=="suggestion")
            color = "#EF4444" if e else "#F59E0B" if w else "#22C55E"
            self.after(0, self._grammar_lbl.configure,
                       {"text": f"🔴 {e}  🟡 {w}  🔵 {s}", "text_color": color})
        # Refresh chapter tree when a book writer actor completes
        actor_name = data.get("name", "")
        result = data.get("result")
        if isinstance(result, int) and actor_name.startswith("Write Book:"):
            try:
                proj = ProjectStore().get_book_project(result)
                if proj:
                    self.after(0, self.load_project, proj)
            except Exception:
                pass

    # ── New Book Dialog ───────────────────────────────────────────────────

    def _show_new_book_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("New Book")
        dlg.geometry("480x540")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Create New Book", font=FONTS["heading_lg"]).pack(pady=(20,8))

        fields = {}
        for label, placeholder, key in [
            ("Book Title",     "e.g. Lean Six Sigma: A Practical Guide", "title"),
            ("Author Name",    "Your name",                              "author"),
            ("Target Reader",  "e.g. Engineering professionals",         "reader"),
        ]:
            ctk.CTkLabel(dlg, text=label, font=FONTS["body_sm"]).pack(anchor="w", padx=20)
            var = ctk.StringVar()
            ctk.CTkEntry(dlg, textvariable=var, placeholder_text=placeholder).pack(
                fill="x", padx=20, pady=(0,8)
            )
            fields[key] = var

        ctk.CTkLabel(dlg, text="Domain", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        domain_var = ctk.StringVar(value="lean_six_sigma")
        ctk.CTkComboBox(dlg, variable=domain_var, values=list(DOMAIN_DISPLAY_NAMES.keys())).pack(
            fill="x", padx=20, pady=(0,8)
        )

        ctk.CTkLabel(dlg, text="Number of Chapters", font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        chapters_var = ctk.IntVar(value=10)
        ctk.CTkSlider(dlg, from_=4, to=20, number_of_steps=16, variable=chapters_var).pack(
            fill="x", padx=20
        )
        ch_lbl = ctk.CTkLabel(dlg, text="10 chapters", font=FONTS["body_sm"])
        ch_lbl.pack()
        chapters_var.trace_add("write", lambda *_: ch_lbl.configure(text=f"{int(chapters_var.get())} chapters"))

        use_research_var = ctk.BooleanVar(value=bool(state.research_result))
        ctk.CTkCheckBox(dlg, text="Use current research context",
                        variable=use_research_var).pack(padx=20, pady=4, anchor="w")

        def _create():
            t = fields["title"].get().strip()
            if not t:
                return
            rc = state.research_result.get("context_text","") if use_research_var.get() and state.research_result else ""
            actor = BookWriterActor(
                title=t, domain=domain_var.get(),
                target_reader=fields["reader"].get(),
                num_chapters=int(chapters_var.get()),
                author=fields["author"].get(),
                research_context=rc,
            )
            state.active_domain = domain_var.get()
            registry.submit(actor)
            dlg.destroy()

        ctk.CTkButton(dlg, text="📖 Generate Book", command=_create,
                      height=38, fg_color="#065F46").pack(padx=20, pady=16, fill="x")

    # ── Save ─────────────────────────────────────────────────────────────

    def _save(self) -> None:
        if not self._project or self._active_chapter_idx < 0:
            return
        ch   = self._project.chapters[self._active_chapter_idx]
        text = self._editor.get("1.0","end")
        ch.content["_raw_text"] = text
        ch.title = self._chapter_title_var.get()
        ProjectStore().save_chapter(
            project_id=self._project.id,
            order_index=ch.order_index,
            title=ch.title,
            content=ch.content,
            chapter_id=ch.id,
        )
        state.mark_clean()

    # ── AI tools ──────────────────────────────────────────────────────────

    def _ai_expand(self): self._ai_call("Expand and enrich this content with more detail, examples, and explanations:")
    def _ai_simplify(self): self._ai_call("Simplify this text. Use shorter sentences and common words:")
    def _extract_key_terms(self): self._ai_call("List the key technical terms from this text as a bullet list. Add a one-line definition for each:")
    def _gen_review_questions(self): self._ai_call("Generate 5 review questions for this chapter content:")
    def _gen_references(self): self._ai_call("Suggest 5 relevant academic references (author, title, year) for this content:")
    def _gen_glossary(self): self._ai_call("Build a glossary of all technical terms in this content. Format: Term: Definition")

    def _ai_call(self, prefix: str) -> None:
        text = self._editor.get("1.0","end").strip()
        if not text:
            return
        from app.ai.gemini_client import get_client
        from app.domains import get_domain
        domain = get_domain(state.active_domain)
        prompt = f"{prefix}\n\n{text[:3000]}"
        def _do():
            result = get_client().generate(prompt, domain.get_ai_system_prompt())
            self.after(0, lambda: (
                self._editor.delete("1.0","end"),
                self._editor.insert("1.0", result),
            ))
        from app.utils.thread_utils import run_in_thread
        run_in_thread(_do)

    def _show_empty(self) -> None:
        self._editor.insert("1.0", "← Click 'New Book' to generate a book\n   or select an existing project.")
        self._editor.configure(state="disabled")

    def load_project(self, project: BookProject) -> None:
        self._project = project
        state.current_project = project
        state.active_domain   = project.domain
        self._editor.configure(state="normal")
        self._editor.delete("1.0","end")
        self._render_chapters()
        real_chapters = [c for c in project.chapters if c.title != "__meta__"]
        if real_chapters:
            self._select_chapter(project.chapters.index(real_chapters[0]))
        self._debouncer.bind_app_root(self)
