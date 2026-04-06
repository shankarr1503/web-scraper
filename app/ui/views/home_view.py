"""
Home / Dashboard view.
Shows recent projects, quick-start wizard, and API status.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS, DOMAIN_COLORS
from app.storage.project_store import ProjectStore
from app.core.event_bus import bus, NAVIGATE_TO
from app.domains import DOMAIN_DISPLAY_NAMES


class HomeView(ctk.CTkScrollableFrame):
    def __init__(self, parent, navigate_fn, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate = navigate_fn
        self._build()

    def _build(self) -> None:
        # Header
        ctk.CTkLabel(self, text="Welcome to EdTech Author", font=FONTS["heading_xl"]).pack(
            anchor="w", padx=20, pady=(20, 4)
        )
        ctk.CTkLabel(
            self,
            text="Structure courses and write books powered by AI + domain expertise.",
            font=FONTS["body"], text_color="gray60",
        ).pack(anchor="w", padx=20, pady=(0, 20))

        # Quick start cards
        ctk.CTkLabel(self, text="Quick Start", font=FONTS["heading_md"]).pack(
            anchor="w", padx=20, pady=(0, 8)
        )
        qs_frame = ctk.CTkFrame(self, fg_color="transparent")
        qs_frame.pack(fill="x", padx=20, pady=(0, 20))

        self._add_qs_card(qs_frame, "👨‍🏫", "Professor",      "PhD-depth mastery on any topic",           "professor")
        self._add_qs_card(qs_frame, "📚", "New Course",     "Structure a full course curriculum",       "course_builder")
        self._add_qs_card(qs_frame, "📖", "New Book",      "Write a complete academic book",           "book_writer")
        self._add_qs_card(qs_frame, "🎓", "Learn Layered", "MIT+IIT+W3Schools layered knowledge",      "layered_learn")
        self._add_qs_card(qs_frame, "🧠", "Knowledge OS",  "Build AI knowledge from any topic",        "knowledge_os")
        self._add_qs_card(qs_frame, "🕸️", "Graph Explorer","Explore concept relationship graphs",      "graph_explorer")
        self._add_qs_card(qs_frame, "🔍", "Research",      "Scrape & synthesise domain content",       "research")
        self._add_qs_card(qs_frame, "✅", "Grammar",       "Check writing quality & style",             "grammar")

        # Domain selector
        ctk.CTkLabel(self, text="Supported Domains", font=FONTS["heading_md"]).pack(
            anchor="w", padx=20, pady=(0, 8)
        )
        dom_frame = ctk.CTkFrame(self, fg_color="transparent")
        dom_frame.pack(fill="x", padx=20, pady=(0, 24))
        for key, name in DOMAIN_DISPLAY_NAMES.items():
            color = DOMAIN_COLORS.get(key, "#6366F1")
            badge = ctk.CTkLabel(
                dom_frame, text=f"  {name}  ",
                font=FONTS["badge"], text_color="white",
                fg_color=color, corner_radius=12, height=28,
            )
            badge.pack(side="left", padx=(0, 8), pady=4)

        # Recent projects
        ctk.CTkLabel(self, text="Recent Projects", font=FONTS["heading_md"]).pack(
            anchor="w", padx=20, pady=(0, 8)
        )
        self._recent_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._recent_frame.pack(fill="x", padx=20)
        self._load_recent()

    def _add_qs_card(self, parent, icon, title, desc, nav_key) -> None:
        card = ctk.CTkFrame(parent, corner_radius=10, cursor="hand2")
        card.pack(side="left", padx=(0, 12), pady=4, ipadx=12, ipady=10)

        ctk.CTkLabel(card, text=icon, font=("Segoe UI Emoji", 28)).pack(pady=(10, 2))
        ctk.CTkLabel(card, text=title, font=FONTS["heading_sm"]).pack()
        ctk.CTkLabel(card, text=desc, font=FONTS["body_sm"], text_color="gray60",
                     wraplength=130).pack(padx=8, pady=(2, 10))

        card.bind("<Button-1>",   lambda _: self._navigate(nav_key))
        for child in card.winfo_children():
            child.bind("<Button-1>", lambda _: self._navigate(nav_key))

    def _load_recent(self) -> None:
        for w in self._recent_frame.winfo_children():
            w.destroy()
        try:
            projects = ProjectStore().list_projects(limit=6)
        except Exception:
            projects = []

        if not projects:
            ctk.CTkLabel(self._recent_frame, text="No projects yet. Create your first course or book!",
                         font=FONTS["body_sm"], text_color="gray50").pack(pady=10)
            return

        for proj in projects:
            color    = DOMAIN_COLORS.get(proj.domain, "#6366F1")
            nav_dest = "course_builder" if proj.type == "course" else "book_writer"
            row = ctk.CTkFrame(self._recent_frame, corner_radius=8, cursor="hand2")
            row.pack(fill="x", pady=3, padx=2)

            icon_lbl = ctk.CTkLabel(row, text=f"{'📚' if proj.type == 'course' else '📖'} {proj.title}",
                         font=FONTS["body"], anchor="w")
            icon_lbl.pack(side="left", padx=12, pady=8)
            dom_lbl = ctk.CTkLabel(row, text=proj.domain.replace("_"," ").title(),
                         font=FONTS["badge"], text_color=color)
            dom_lbl.pack(side="left")
            date_lbl = ctk.CTkLabel(row, text=proj.updated_at[:10],
                         font=FONTS["body_sm"], text_color="gray50")
            date_lbl.pack(side="right", padx=12)

            for widget in (row, icon_lbl, dom_lbl, date_lbl):
                widget.bind("<Button-1>", lambda _e, d=nav_dest: self._navigate(d))
