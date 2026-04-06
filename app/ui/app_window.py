"""
Root application window.
Three-panel layout: Sidebar | Main Content | Progress Panel
"""
from __future__ import annotations

import sys
import customtkinter as ctk

from app.ui.theme import FONTS, apply_theme
from app.ui.widgets.sidebar import Sidebar
from app.ui.widgets.progress_panel import ProgressPanel
from app.core.settings import settings
from app.core.app_state import state
from app.utils.thread_utils import set_root


class AppWindow(ctk.CTk):
    """Root window — manages view routing and layout."""

    def __init__(self) -> None:
        super().__init__()
        apply_theme(settings.get("theme", "dark"))
        self.title("Content Studio — W3Schools · IIT · MIT Depth Engine")
        self.geometry("1400x860")
        self.minsize(1100, 700)

        set_root(self)
        self._current_view = None
        self._views: dict = {}

        self._build_layout()
        self._navigate("professor")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Layout ────────────────────────────────────────────────────────────

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=200)   # sidebar — fixed
        self.grid_columnconfigure(1, weight=1)                # content — stretches
        self.grid_columnconfigure(2, weight=0, minsize=260)   # progress — fixed
        self.grid_rowconfigure(0, weight=1)

        # Sidebar (col 0)
        self._sidebar = Sidebar(self, navigate_fn=self._navigate, width=200, corner_radius=0)
        self._sidebar.grid(row=0, column=0, sticky="nsew")

        # Main content area (col 1)
        self._content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self._content_frame.grid(row=0, column=1, sticky="nsew")
        self._content_frame.grid_rowconfigure(0, weight=1)
        self._content_frame.grid_columnconfigure(0, weight=1)

        # Progress panel (col 2)
        self._progress_panel = ProgressPanel(self, width=260, corner_radius=0)
        self._progress_panel.grid(row=0, column=2, sticky="nsew")
        self._progress_panel.bind_app_root(self)

    # ── View routing ──────────────────────────────────────────────────────

    def _navigate(self, view_name: str) -> None:
        if self._current_view is not None:
            self._current_view.grid_forget()

        view = self._get_view(view_name)
        view.grid(row=0, column=0, sticky="nsew")
        self._current_view = view
        self._sidebar.set_active_from_outside(view_name)

    def _get_view(self, view_name: str) -> ctk.CTkFrame:
        """Create views lazily and cache them."""
        if view_name not in self._views:
            self._views[view_name] = self._create_view(view_name)
        return self._views[view_name]

    def _create_view(self, view_name: str) -> ctk.CTkFrame:
        parent = self._content_frame

        if view_name == "home":
            from app.ui.views.home_view import HomeView
            return HomeView(parent, navigate_fn=self._navigate)

        if view_name == "course_builder":
            from app.ui.views.course_builder_view import CourseBuilderView
            v = CourseBuilderView(parent, navigate_fn=self._navigate)
            # Auto-load open course project if any
            if state.current_project and state.current_project.type == "course":
                v.load_project(state.current_project)
            return v

        if view_name == "book_writer":
            from app.ui.views.book_writer_view import BookWriterView
            v = BookWriterView(parent, navigate_fn=self._navigate)
            if state.current_project and state.current_project.type == "book":
                v.load_project(state.current_project)
            return v

        if view_name == "research":
            from app.ui.views.research_view import ResearchView
            return ResearchView(parent, navigate_fn=self._navigate)

        if view_name == "grammar":
            from app.ui.views.grammar_view import GrammarView
            return GrammarView(parent, navigate_fn=self._navigate)

        if view_name == "export":
            from app.ui.views.export_view import ExportView
            return ExportView(parent, navigate_fn=self._navigate)

        if view_name == "professor":
            from app.ui.views.professor_view import ProfessorView
            return ProfessorView(parent, navigate_fn=self._navigate)

        if view_name == "layered_learn":
            from app.ui.views.layered_knowledge_view import LayeredKnowledgeView
            return LayeredKnowledgeView(parent, navigate_fn=self._navigate)

        if view_name == "knowledge_os":
            from app.ui.views.knowledge_os_view import KnowledgeOSView
            return KnowledgeOSView(parent, navigate_fn=self._navigate)

        if view_name == "graph_explorer":
            from app.ui.views.graph_explorer_view import GraphExplorerView
            return GraphExplorerView(parent, navigate_fn=self._navigate)

        if view_name == "settings":
            from app.ui.views.settings_view import SettingsView
            return SettingsView(parent, navigate_fn=self._navigate)

        # Fallback
        fallback = ctk.CTkFrame(parent)
        ctk.CTkLabel(fallback, text=f"View '{view_name}' not found.", font=FONTS["heading_md"]).pack(pady=40)
        return fallback

    def invalidate_view(self, view_name: str) -> None:
        """Force re-creation of a view (e.g., after project load)."""
        if view_name in self._views:
            self._views[view_name].destroy()
            del self._views[view_name]

    # ── Close ─────────────────────────────────────────────────────────────

    def _on_close(self) -> None:
        if state.dirty:
            # Could show a save dialog here
            pass
        from app.actors.actor_registry import registry
        registry.shutdown()
        self.destroy()
        sys.exit(0)
