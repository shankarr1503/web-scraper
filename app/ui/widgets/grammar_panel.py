"""
Right-side grammar issues panel.
Displays GrammarIssue list with colour-coded severity badges.
Clicking an issue highlights the offending span in the bound editor.
"""
from __future__ import annotations

import customtkinter as ctk
from typing import Callable, List, Optional
from app.ui.theme import FONTS, SEVERITY_COLORS
from app.grammar.suggestion_model import GrammarIssue


class IssueRow(ctk.CTkFrame):
    CATEGORY_ICONS = {
        "grammar":     "🔴",
        "style":       "🟡",
        "spelling":    "🔴",
        "domain":      "🔵",
        "readability": "🟣",
    }

    def __init__(self, parent, issue: GrammarIssue, click_cb: Optional[Callable] = None, **kwargs) -> None:
        super().__init__(parent, corner_radius=6, **kwargs)
        self._issue    = issue
        self._click_cb = click_cb

        icon  = self.CATEGORY_ICONS.get(issue.category, "⚪")
        color = SEVERITY_COLORS.get(issue.severity, "#9CA3AF")

        badge = ctk.CTkLabel(
            self, text=f" {issue.severity.upper()} ",
            font=FONTS["badge"], text_color="white",
            fg_color=color, corner_radius=4,
        )
        badge.pack(side="left", padx=(6,4), pady=6)

        cat_lbl = ctk.CTkLabel(self, text=f"{icon} {issue.category}", font=FONTS["body_sm"],
                                text_color="gray60")
        cat_lbl.pack(side="left", padx=(0,6))

        msg_lbl = ctk.CTkLabel(self, text=issue.message, font=FONTS["body_sm"],
                                wraplength=220, justify="left", anchor="w")
        msg_lbl.pack(fill="x", padx=6, pady=(0,2))

        if issue.suggestions:
            sugg_frame = ctk.CTkFrame(self, fg_color="transparent")
            sugg_frame.pack(fill="x", padx=6, pady=(0,4))
            for sugg in issue.suggestions[:2]:
                btn = ctk.CTkButton(
                    sugg_frame, text=f"→ {sugg[:30]}", font=FONTS["body_sm"],
                    height=22, width=0, corner_radius=4,
                    fg_color=("gray85","gray25"), text_color=("gray10","gray90"),
                    hover_color=("gray75","gray35"),
                )
                btn.pack(side="left", padx=(0,4))

        # Click to navigate to span
        for widget in [badge, cat_lbl, msg_lbl]:
            widget.bind("<Button-1>", lambda _e: self._on_click())
        self.bind("<Button-1>", lambda _e: self._on_click())

    def _on_click(self) -> None:
        if self._click_cb:
            self._click_cb(self._issue)


class GrammarPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, **kwargs) -> None:
        super().__init__(parent, label_text="  Grammar & Style", **kwargs)
        self._rows: List[IssueRow] = []
        self._click_cb: Optional[Callable] = None

        self._summary_lbl = ctk.CTkLabel(self, text="", font=FONTS["body_sm"])
        self._summary_lbl.pack(fill="x", padx=6, pady=(4,8))

        self._empty_lbl = ctk.CTkLabel(self, text="No issues found ✓",
                                        font=FONTS["body_sm"], text_color="#22C55E")
        self._empty_lbl.pack(pady=20)

    def set_click_callback(self, cb: Callable) -> None:
        self._click_cb = cb

    def update_issues(self, issues: List[GrammarIssue]) -> None:
        for row in self._rows:
            row.destroy()
        self._rows.clear()

        if not issues:
            self._empty_lbl.pack(pady=20)
            self._summary_lbl.configure(text="")
            return

        self._empty_lbl.pack_forget()

        errors      = sum(1 for i in issues if i.severity == "error")
        warnings    = sum(1 for i in issues if i.severity == "warning")
        suggestions = sum(1 for i in issues if i.severity == "suggestion")
        self._summary_lbl.configure(
            text=f"🔴 {errors} errors  🟡 {warnings} warnings  🔵 {suggestions} suggestions"
        )

        for issue in issues[:80]:  # cap display to avoid overwhelming
            row = IssueRow(self, issue=issue, click_cb=self._click_cb)
            row.pack(fill="x", padx=4, pady=2)
            self._rows.append(row)

    def clear(self) -> None:
        self.update_issues([])
