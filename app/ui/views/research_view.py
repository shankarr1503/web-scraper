"""
Research View — Apify-style web research actor launcher.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS, DOMAIN_COLORS
from app.core.event_bus import bus, ACTOR_COMPLETED, ACTOR_FAILED
from app.core.app_state import state
from app.domains import DOMAIN_DISPLAY_NAMES
from app.actors.actor_registry import registry
from app.actors.web_research_actor import WebResearchActor


class ResearchView(ctk.CTkFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate = navigate_fn
        self._research_actor_id: str = ""
        self._build()
        bus.subscribe(ACTOR_COMPLETED, self._on_completed)
        bus.subscribe(ACTOR_FAILED,    self._on_failed)

    def _build(self) -> None:
        ctk.CTkLabel(self, text="🔍  Content Research", font=FONTS["heading_xl"]).pack(
            anchor="w", padx=20, pady=(20, 4)
        )
        ctk.CTkLabel(
            self,
            text="Scrape domain-appropriate sources and synthesise research context for your courses and books.",
            font=FONTS["body"], text_color="gray60",
        ).pack(anchor="w", padx=20, pady=(0, 16))

        # ── Input panel ───────────────────────────────────────────────────
        input_frame = ctk.CTkFrame(self, corner_radius=10)
        input_frame.pack(fill="x", padx=20, pady=(0,12))

        row1 = ctk.CTkFrame(input_frame, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(12,4))

        ctk.CTkLabel(row1, text="Topic", font=FONTS["body_sm"]).pack(side="left")
        self._topic_var = ctk.StringVar()
        ctk.CTkEntry(row1, textvariable=self._topic_var,
                     placeholder_text="e.g. DMAIC methodology", width=280).pack(side="left", padx=8)

        ctk.CTkLabel(row1, text="Domain", font=FONTS["body_sm"]).pack(side="left")
        self._domain_var = ctk.StringVar(value=state.active_domain)
        ctk.CTkComboBox(row1, variable=self._domain_var,
                        values=list(DOMAIN_DISPLAY_NAMES.keys()), width=200).pack(side="left", padx=8)

        row2 = ctk.CTkFrame(input_frame, fg_color="transparent")
        row2.pack(fill="x", padx=12, pady=(4,4))

        ctk.CTkLabel(row2, text="Depth", font=FONTS["body_sm"]).pack(side="left")
        self._depth_var = ctk.StringVar(value="graduate")
        ctk.CTkComboBox(row2, variable=self._depth_var,
                        values=["undergraduate","graduate","doctoral"], width=160).pack(side="left", padx=8)

        ctk.CTkLabel(row2, text="Extra URLs (comma-separated)", font=FONTS["body_sm"]).pack(side="left")
        self._urls_var = ctk.StringVar()
        ctk.CTkEntry(row2, textvariable=self._urls_var,
                     placeholder_text="https://..., https://...", width=320).pack(side="left", padx=8)

        ctk.CTkButton(
            input_frame, text="🔍 Start Research", height=36, fg_color="#7C3AED",
            hover_color="#6D28D9", command=self._start_research,
        ).pack(padx=12, pady=(8,12))

        # ── Results ───────────────────────────────────────────────────────
        results_frame = ctk.CTkFrame(self, corner_radius=10)
        results_frame.pack(fill="both", expand=True, padx=20, pady=(0,12))

        self._tab_view = ctk.CTkTabview(results_frame)
        self._tab_view.pack(fill="both", expand=True, padx=8, pady=8)
        for tab_name in ["Summary", "Expert Overview", "Sources", "Use in Project"]:
            self._tab_view.add(tab_name)

        self._summary_box = ctk.CTkTextbox(self._tab_view.tab("Summary"), state="disabled",
                                            font=FONTS["body"], wrap="word")
        self._summary_box.pack(fill="both", expand=True)

        self._expert_box = ctk.CTkTextbox(self._tab_view.tab("Expert Overview"), state="disabled",
                                           font=FONTS["body"], wrap="word")
        self._expert_box.pack(fill="both", expand=True)

        # Sources tab
        self._sources_box = ctk.CTkTextbox(self._tab_view.tab("Sources"), state="disabled",
                                            font=FONTS["body_sm"])
        self._sources_box.pack(fill="both", expand=True)

        # Use in Project tab
        use_tab = self._tab_view.tab("Use in Project")
        ctk.CTkLabel(use_tab, text="Research has been captured. Use it when generating your course or book:",
                     font=FONTS["body"], wraplength=500).pack(pady=(20, 12))
        ctk.CTkButton(
            use_tab, text="📚 Use in Course Builder", height=38, width=260,
            fg_color="#1D4ED8", hover_color="#1E40AF",
            command=lambda: self._navigate and self._navigate("course_builder"),
        ).pack(pady=4)
        ctk.CTkButton(
            use_tab, text="📖 Use in Book Writer", height=38, width=260,
            fg_color="#065F46", hover_color="#047857",
            command=lambda: self._navigate and self._navigate("book_writer"),
        ).pack(pady=4)

        self._status_lbl = ctk.CTkLabel(self, text="", font=FONTS["body_sm"], text_color="gray60")
        self._status_lbl.pack(pady=(0,8))

    # ── Actions ───────────────────────────────────────────────────────────

    def _start_research(self) -> None:
        topic = self._topic_var.get().strip()
        if not topic:
            self._status_lbl.configure(text="⚠ Please enter a topic.", text_color="#F59E0B")
            return

        extra_urls = [u.strip() for u in self._urls_var.get().split(",") if u.strip()]
        actor = WebResearchActor(
            topic=topic,
            domain=self._domain_var.get(),
            extra_urls=extra_urls,
            depth=self._depth_var.get(),
        )
        self._research_actor_id = actor.actor_id
        state.active_domain = self._domain_var.get()
        registry.submit(actor)
        self._status_lbl.configure(
            text=f"⏳ Researching '{topic}'…", text_color="#3B82F6"
        )

    def _on_completed(self, data: dict) -> None:
        if data.get("actor_id") != self._research_actor_id:
            return
        result = data.get("result", {})
        if not isinstance(result, dict):
            return
        state.research_result = result
        self.after(0, self._display_results, result)

    def _on_failed(self, data: dict) -> None:
        if data.get("actor_id") == self._research_actor_id:
            self.after(0, self._status_lbl.configure, {
                "text": f"✗ Research failed: {data.get('error','')}",
                "text_color": "#EF4444",
            })

    def _display_results(self, result: dict) -> None:
        self._set_box(self._summary_box, result.get("synthesis", "(no synthesis)"))
        self._set_box(self._expert_box,  result.get("expert_response", "(no expert overview)"))
        sources = "\n".join(f"• {s}" for s in result.get("sources", []))
        self._set_box(self._sources_box, sources or "No sources collected.")
        self._status_lbl.configure(
            text=f"✓ Research complete. {len(result.get('sources',[]))} sources scraped.",
            text_color="#22C55E",
        )
        self._tab_view.set("Summary")

    @staticmethod
    def _set_box(box: ctk.CTkTextbox, text: str) -> None:
        box.configure(state="normal")
        box.delete("1.0","end")
        box.insert("1.0", text)
        box.configure(state="disabled")
