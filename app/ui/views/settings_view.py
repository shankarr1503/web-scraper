"""
Settings View — API keys, defaults, theme, grammar options.
"""
from __future__ import annotations

import customtkinter as ctk
from app.ui.theme import FONTS
from app.core.settings import settings
from app.domains import DOMAIN_DISPLAY_NAMES


class SettingsView(ctk.CTkScrollableFrame):
    def __init__(self, parent, navigate_fn=None, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._navigate = navigate_fn
        self._build()

    def _build(self) -> None:
        ctk.CTkLabel(self, text="⚙️  Settings", font=FONTS["heading_xl"]).pack(
            anchor="w", padx=20, pady=(20,16)
        )

        # ── AI Configuration ──────────────────────────────────────────────
        self._section("AI Configuration")
        self._api_key_var = self._field("Gemini API Key", settings.get("gemini_api_key") or "", show="*")
        ctk.CTkLabel(self, text="Get a free key at https://aistudio.google.com/",
                     font=FONTS["body_sm"], text_color="gray50").pack(anchor="w", padx=28, pady=(0,4))
        self._model_var = self._combo("Model", settings.get("gemini_model") or "gemini-2.5-flash",
                                       ["gemini-2.5-flash","gemini-2.5-flash-preview-05-20",
                                        "gemini-2.0-flash","gemini-2.0-flash-lite","gemini-1.5-flash","gemini-1.5-pro"])
        ctk.CTkButton(self, text="🔌 Test Connection", height=30, width=160,
                      command=self._test_connection).pack(anchor="w", padx=20, pady=(0,12))
        self._conn_lbl = ctk.CTkLabel(self, text="", font=FONTS["body_sm"])
        self._conn_lbl.pack(anchor="w", padx=20)

        # ── Defaults ──────────────────────────────────────────────────────
        self._section("Defaults")
        self._default_domain_var = self._combo("Default Domain", settings.get("default_domain"),
                                                list(DOMAIN_DISPLAY_NAMES.keys()))
        self._expertise_var = self._combo("Default Expertise Level", settings.get("default_expertise"),
                                           ["undergraduate","graduate","doctoral"])
        self._export_path_var = self._field("Export Directory", settings.get("export_path"),
                                             placeholder="Leave blank to use Desktop")

        # ── Grammar ───────────────────────────────────────────────────────
        self._section("Grammar Engine")
        self._grammar_enabled_var = self._toggle("Enable Live Grammar Check",
                                                   settings.get_bool("grammar_enabled", True))
        self._lt_enabled_var = self._toggle("Use LanguageTool (requires Java)",
                                             settings.get_bool("language_tool_enabled", True))
        ctk.CTkLabel(self, text="LanguageTool auto-downloads a Java runtime on first use (~40 MB).",
                     font=FONTS["body_sm"], text_color="gray50").pack(anchor="w", padx=28, pady=(0,8))

        # ── Appearance ────────────────────────────────────────────────────
        self._section("Appearance")
        self._theme_var = self._combo("Theme", settings.get("theme","dark"),
                                       ["dark","light","system"])
        ctk.CTkButton(self, text="Apply Theme", height=30, width=120,
                      command=self._apply_theme).pack(anchor="w", padx=20, pady=(0,12))

        # ── Save ─────────────────────────────────────────────────────────
        ctk.CTkButton(
            self, text="💾 Save Settings", height=40, fg_color="#1D4ED8",
            command=self._save,
        ).pack(padx=20, pady=(12,4), fill="x")

        self._save_lbl = ctk.CTkLabel(self, text="", font=FONTS["body_sm"])
        self._save_lbl.pack()

    # ── Widget builders ───────────────────────────────────────────────────

    def _section(self, title: str) -> None:
        ctk.CTkLabel(self, text=title, font=FONTS["heading_md"]).pack(
            anchor="w", padx=20, pady=(16,4)
        )
        ctk.CTkFrame(self, height=1, fg_color="gray40").pack(fill="x", padx=20, pady=(0,8))

    def _field(self, label: str, value: str, show: str = "", placeholder: str = "") -> ctk.StringVar:
        ctk.CTkLabel(self, text=label, font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        var = ctk.StringVar(value=value)
        ctk.CTkEntry(self, textvariable=var, show=show, placeholder_text=placeholder).pack(
            fill="x", padx=20, pady=(0,8)
        )
        return var

    def _combo(self, label: str, value: str, choices: list) -> ctk.StringVar:
        ctk.CTkLabel(self, text=label, font=FONTS["body_sm"]).pack(anchor="w", padx=20)
        var = ctk.StringVar(value=value)
        ctk.CTkComboBox(self, variable=var, values=choices).pack(fill="x", padx=20, pady=(0,8))
        return var

    def _toggle(self, label: str, value: bool) -> ctk.BooleanVar:
        var = ctk.BooleanVar(value=value)
        ctk.CTkCheckBox(self, text=label, variable=var, font=FONTS["body"]).pack(
            anchor="w", padx=20, pady=(0,6)
        )
        return var

    # ── Actions ───────────────────────────────────────────────────────────

    def _save(self) -> None:
        settings.set("gemini_api_key",         self._api_key_var.get())
        settings.set("gemini_model",            self._model_var.get())
        settings.set("default_domain",          self._default_domain_var.get())
        settings.set("default_expertise",       self._expertise_var.get())
        settings.set("export_path",             self._export_path_var.get())
        settings.set("grammar_enabled",         str(self._grammar_enabled_var.get()).lower())
        settings.set("language_tool_enabled",   str(self._lt_enabled_var.get()).lower())
        settings.set("theme",                   self._theme_var.get())

        # Refresh Gemini client
        from app.ai.gemini_client import refresh_client
        refresh_client()

        from app.core.event_bus import bus
        bus.publish("settings.changed", {})
        self._save_lbl.configure(text="✓ Settings saved.", text_color="#22C55E")
        self.after(3000, lambda: self._save_lbl.configure(text=""))

    def _test_connection(self) -> None:
        self._conn_lbl.configure(text="Testing…", text_color="#3B82F6")
        from app.ai.gemini_client import GeminiClient
        from app.utils.thread_utils import run_in_thread
        key = self._api_key_var.get().strip()
        def _test():
            client = GeminiClient(api_key=key, model=self._model_var.get())
            return client.test_connection()
        def _result(r):
            ok, msg = r if r else (False, "No response")
            color   = "#22C55E" if ok else "#EF4444"
            self._conn_lbl.configure(text=("✓ " if ok else "✗ ") + msg, text_color=color)
        run_in_thread(_test, _result)

    def _apply_theme(self) -> None:
        from app.ui.theme import apply_theme
        apply_theme(self._theme_var.get())
