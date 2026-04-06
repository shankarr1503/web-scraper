"""
Grammar Check View — standalone Grammarly-style text analyser.
"""
from __future__ import annotations

import customtkinter as ctk
from typing import List

from app.ui.theme import FONTS, SEVERITY_COLORS
from app.ui.widgets.grammar_panel import GrammarPanel
from app.core.event_bus import bus, ACTOR_COMPLETED
from app.core.app_state import state
from app.domains import DOMAIN_DISPLAY_NAMES
from app.actors.actor_registry import registry
from app.actors.grammar_check_actor import GrammarCheckActor
from app.grammar.style_checker import StyleChecker
from app.grammar.suggestion_model import GrammarIssue


class GrammarView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._actor_id  = ""
        self._issues:   List[GrammarIssue] = []
        self._build()
        bus.subscribe(ACTOR_COMPLETED, self._on_completed)

    def _build(self) -> None:
        ctk.CTkLabel(self, text="✅  Grammar & Style Check", font=FONTS["heading_xl"]).pack(
            anchor="w", padx=20, pady=(20,4)
        )
        ctk.CTkLabel(
            self,
            text="Grammarly-style analysis: grammar, style, readability, and domain-specific terminology.",
            font=FONTS["body"], text_color="gray60",
        ).pack(anchor="w", padx=20, pady=(0,12))

        # ── Options bar ───────────────────────────────────────────────────
        opts = ctk.CTkFrame(self, fg_color="transparent")
        opts.pack(fill="x", padx=20, pady=(0,8))

        ctk.CTkLabel(opts, text="Domain:", font=FONTS["body_sm"]).pack(side="left")
        self._domain_var = ctk.StringVar(value=state.active_domain)
        ctk.CTkComboBox(opts, variable=self._domain_var,
                        values=list(DOMAIN_DISPLAY_NAMES.keys()), width=200).pack(side="left", padx=8)

        ctk.CTkLabel(opts, text="Audience:", font=FONTS["body_sm"]).pack(side="left")
        self._audience_var = ctk.StringVar(value="professional")
        ctk.CTkComboBox(opts, variable=self._audience_var,
                        values=["general","professional","academic"], width=160).pack(side="left", padx=8)

        ctk.CTkButton(opts, text="Check Now", height=30, width=110,
                      command=self._run_check).pack(side="left", padx=8)
        ctk.CTkButton(opts, text="Clear", height=30, width=70,
                      fg_color="gray40", command=self._clear).pack(side="left")
        ctk.CTkButton(opts, text="📋 Copy Report", height=30, width=120,
                      command=self._copy_report).pack(side="right")

        # ── Two-pane layout ───────────────────────────────────────────────
        panes = ctk.CTkFrame(self, fg_color="transparent")
        panes.pack(fill="both", expand=True, padx=20)

        # Input
        left = ctk.CTkFrame(panes, corner_radius=10)
        left.pack(side="left", fill="both", expand=True, padx=(0,8))

        ctk.CTkLabel(left, text="Paste or type your text here:", font=FONTS["body_sm"]).pack(
            anchor="w", padx=10, pady=(8,2)
        )
        self._input = ctk.CTkTextbox(left, font=FONTS["body"], wrap="word", height=300, undo=True)
        self._input.pack(fill="both", expand=True, padx=8, pady=(0,8))

        # Metrics bar
        self._metrics_frame = ctk.CTkFrame(left, fg_color="transparent")
        self._metrics_frame.pack(fill="x", padx=8, pady=(0,4))
        self._metric_labels: dict = {}
        for key in ["word_count","sentence_count","grade_level","reading_ease","reading_time_min"]:
            lbl = ctk.CTkLabel(self._metrics_frame, text="—", font=FONTS["body_sm"], text_color="gray60")
            lbl.pack(side="left", padx=6)
            self._metric_labels[key] = lbl

        # Issues panel
        right = ctk.CTkFrame(panes, width=300, corner_radius=10)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self._grammar_panel = GrammarPanel(right, width=290)
        self._grammar_panel.pack(fill="both", expand=True, padx=4, pady=4)
        self._grammar_panel.set_click_callback(self._on_issue_click)

        # Status
        self._status = ctk.CTkLabel(self, text="", font=FONTS["body_sm"], text_color="gray60")
        self._status.pack(pady=(4,8))

    # ── Actions ───────────────────────────────────────────────────────────

    def _run_check(self) -> None:
        text = self._input.get("1.0","end").strip()
        if not text:
            return
        self._status.configure(text="⏳ Analysing…", text_color="#3B82F6")
        actor = GrammarCheckActor(
            text=text, domain=self._domain_var.get(), audience=self._audience_var.get()
        )
        self._actor_id = actor.actor_id
        registry.submit(actor)

        # Show metrics immediately (they don't need Gemini)
        metrics = StyleChecker.get_metrics(text)
        self._update_metrics(metrics)

    def _clear(self) -> None:
        self._input.delete("1.0","end")
        self._grammar_panel.clear()
        self._status.configure(text="")
        for lbl in self._metric_labels.values():
            lbl.configure(text="—")

    def _on_completed(self, data: dict) -> None:
        if data.get("actor_id") != self._actor_id:
            return
        issues = data.get("result", [])
        self._issues = issues if isinstance(issues, list) else []
        self.after(0, self._apply_results)

    def _apply_results(self) -> None:
        self._grammar_panel.update_issues(self._issues)
        n = len(self._issues)
        e = sum(1 for i in self._issues if i.severity=="error")
        color = "#EF4444" if e else "#F59E0B" if n else "#22C55E"
        self._status.configure(
            text=f"✓ Analysis complete. {n} issues found ({e} errors).",
            text_color=color,
        )
        # Highlight errors in input
        self._input.tag_remove("err", "1.0","end")
        self._input.tag_remove("warn","1.0","end")
        self._input.tag_config("err",  foreground="#EF4444", underline=True)
        self._input.tag_config("warn", foreground="#F59E0B", underline=True)
        for issue in self._issues[:60]:
            tag  = "err" if issue.severity=="error" else "warn"
            s_idx = f"1.0 + {issue.start} chars"
            e_idx = f"1.0 + {issue.end} chars"
            try:
                self._input.tag_add(tag, s_idx, e_idx)
            except Exception:
                pass

    def _on_issue_click(self, issue: GrammarIssue) -> None:
        try:
            idx = f"1.0 + {issue.start} chars"
            self._input.mark_set("insert", idx)
            self._input.see(idx)
            self._input.focus()
        except Exception:
            pass

    def _copy_report(self) -> None:
        if not self._issues:
            return
        lines = ["Grammar & Style Report", "=" * 40, ""]
        for i, issue in enumerate(self._issues, 1):
            lines.append(f"{i}. [{issue.severity.upper()}] {issue.category}: {issue.message}")
            if issue.suggestions:
                lines.append(f"   Suggestion: {', '.join(issue.suggestions[:2])}")
        report = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(report)
        self._status.configure(text="📋 Report copied to clipboard.", text_color="#22C55E")

    def _update_metrics(self, metrics: dict) -> None:
        labels_map = {
            "word_count":      lambda v: f"Words: {v}",
            "sentence_count":  lambda v: f"Sentences: {v}",
            "grade_level":     lambda v: f"Grade: {v}",
            "reading_ease":    lambda v: f"Ease: {v}/100",
            "reading_time_min":lambda v: f"⏱ {v} min",
        }
        for key, fn in labels_map.items():
            if key in self._metric_labels and key in metrics:
                self._metric_labels[key].configure(text=fn(metrics[key]))
