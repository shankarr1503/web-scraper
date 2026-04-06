"""
Knowledge Graph Explorer — text-based concept graph browser.

Shows all topics with their atoms and edges. Lets you filter by topic
and inspect individual concept nodes.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.event_bus import bus, ATOMS_UPDATED, GRAPH_UPDATED


class GraphExplorerView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate     = navigate_fn
        self._topic_filter = ""
        self._build()
        self._subscribe()
        self.after(100, self._refresh)

    # ── Build ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=240)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left — topic list + controls
        left = ctk.CTkScrollableFrame(self, width=240, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        self._build_left(left)

        # Right — graph view
        right = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self._build_right(right)

    def _build_left(self, parent) -> None:
        ctk.CTkLabel(parent, text="🕸️  Graph Explorer", font=FONTS["heading_lg"]).pack(
            anchor="w", padx=14, pady=(20, 4)
        )
        ctk.CTkLabel(parent, text="Browse concept graphs\nbuilt by Knowledge OS.",
                     font=FONTS["body_sm"], text_color="gray60", justify="left").pack(
            anchor="w", padx=14, pady=(0, 14)
        )

        ctk.CTkButton(
            parent, text="↺ Refresh", height=30,
            fg_color="transparent", border_width=1,
            command=self._refresh,
        ).pack(fill="x", padx=14, pady=(0, 8))

        ctk.CTkButton(
            parent, text="🧠 Go to Knowledge OS", height=30,
            fg_color="transparent", border_width=1,
            command=lambda: self._navigate("knowledge_os") if self._navigate else None,
        ).pack(fill="x", padx=14, pady=(0, 14))

        ctk.CTkFrame(parent, height=1, fg_color="gray40").pack(fill="x", padx=14, pady=(0, 8))
        ctk.CTkLabel(parent, text="Topics", font=FONTS["heading_sm"]).pack(
            anchor="w", padx=14, pady=(0, 4)
        )

        self._topics_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._topics_frame.pack(fill="x", padx=14)

    def _build_right(self, parent) -> None:
        # Top bar
        ctk.CTkLabel(parent, text="Concept Graph", font=FONTS["heading_md"]).grid(
            row=0, column=0, sticky="w", padx=20, pady=(16, 0)
        )
        self._topic_lbl = ctk.CTkLabel(parent, text="Select a topic →",
                                        font=FONTS["body_sm"], text_color="gray60")
        self._topic_lbl.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 8))

        # Search within graph
        search_frame = ctk.CTkFrame(parent, fg_color="transparent")
        search_frame.grid(row=1, column=0, sticky="e", padx=20, pady=(0, 8))
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self.after(0, self._apply_search))
        ctk.CTkEntry(search_frame, textvariable=self._search_var,
                     placeholder_text="Search concepts…", width=200).pack(side="left")

        # Main graph text display
        self._graph_box = ctk.CTkTextbox(parent, wrap="word", state="disabled")
        self._graph_box.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 16))

        # Node detail panel at bottom
        self._detail_lbl = ctk.CTkLabel(
            parent, text="Click a concept to see details.",
            font=FONTS["body_sm"], text_color="gray60",
        )
        self._detail_lbl.grid(row=3, column=0, sticky="w", padx=20, pady=(0, 12))

    # ── Data loading ───────────────────────────────────────────────────────

    def _refresh(self) -> None:
        try:
            from app.storage.knowledge_store import KnowledgeStore
            self._store = KnowledgeStore()
            topics = self._store.get_all_topics()
        except Exception:
            topics = []

        self._topics = topics
        self._render_topic_list()

        if self._topic_filter and self._topic_filter in topics:
            self._load_topic(self._topic_filter)
        elif topics:
            self._load_topic(topics[0])

    def _render_topic_list(self) -> None:
        for w in self._topics_frame.winfo_children():
            w.destroy()
        if not self._topics:
            ctk.CTkLabel(self._topics_frame, text="No topics yet.\nRun Knowledge OS first.",
                         font=FONTS["body_sm"], text_color="gray50").pack(pady=8)
            return
        for topic in self._topics:
            btn = ctk.CTkButton(
                self._topics_frame,
                text=topic[:30],
                anchor="w",
                height=32,
                corner_radius=6,
                font=FONTS["body_sm"],
                fg_color="transparent" if topic != self._topic_filter else ("gray80", "gray30"),
                hover_color=("gray75", "gray25"),
                command=lambda t=topic: self._load_topic(t),
            )
            btn.pack(fill="x", pady=2)

    def _load_topic(self, topic: str) -> None:
        self._topic_filter = topic
        self._render_topic_list()
        self._topic_lbl.configure(text=f"Topic: {topic}")

        try:
            atoms = self._store.get_atoms(topic)
            edges = self._store.get_edges_for_topic(topic)
        except Exception as exc:
            self._set_graph(f"[Error loading graph: {exc}]")
            return

        self._current_atoms = atoms
        self._current_edges = edges
        self._render_graph(atoms, edges, filter_text="")

    def _render_graph(self, atoms: list, edges: list, filter_text: str = "") -> None:
        lines = []
        ft = filter_text.lower()

        lines.append(f"  {len(atoms)} concepts  ·  {len(edges)} edges\n")
        lines.append("─" * 60 + "\n\n")

        # Concepts
        lines.append("CONCEPTS\n")
        for atom in atoms:
            concept = atom.get("concept", "")
            defn    = atom.get("definition", "")[:80]
            if ft and ft not in concept.lower() and ft not in defn.lower():
                continue
            lines.append(f"  ◆ {concept}\n")
            lines.append(f"    {defn}{'…' if len(atom.get('definition','')) > 80 else ''}\n")
            deps = atom.get("dependencies", [])
            if deps:
                lines.append(f"    depends on: {', '.join(deps[:4])}\n")
            lines.append("\n")

        # Edges
        if edges:
            lines.append("\nRELATIONSHIPS\n")
            rel_symbols = {
                "depends_on": "→",
                "leads_to":   "⇒",
                "related":    "↔",
                "example_of": "⊂",
            }
            for edge in edges:
                src = edge.get("source_concept", "")
                tgt = edge.get("target_concept", "")
                rel = edge.get("relation", "related")
                wt  = edge.get("weight", 1.0)
                if ft and ft not in src.lower() and ft not in tgt.lower():
                    continue
                sym = rel_symbols.get(rel, "→")
                lines.append(f"  {src}  {sym}[{rel}]  {tgt}  (w={wt:.2f})\n")

        self._set_graph("".join(lines))

    def _apply_search(self) -> None:
        ft = self._search_var.get()
        if hasattr(self, "_current_atoms"):
            self._render_graph(self._current_atoms, self._current_edges, filter_text=ft)

    # ── Event handlers ────────────────────────────────────────────────────

    def _subscribe(self) -> None:
        bus.subscribe(ATOMS_UPDATED, self._on_data_changed)
        bus.subscribe(GRAPH_UPDATED, self._on_data_changed)

    def destroy(self) -> None:
        bus.unsubscribe(ATOMS_UPDATED, self._on_data_changed)
        bus.unsubscribe(GRAPH_UPDATED, self._on_data_changed)
        super().destroy()

    def _on_data_changed(self, data: dict) -> None:
        self.after(500, self._refresh)

    # ── Helpers ───────────────────────────────────────────────────────────

    def _set_graph(self, text: str) -> None:
        self._graph_box.configure(state="normal")
        self._graph_box.delete("1.0", "end")
        self._graph_box.insert("end", text)
        self._graph_box.configure(state="disabled")
