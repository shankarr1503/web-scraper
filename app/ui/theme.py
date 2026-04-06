"""
CustomTkinter theme configuration.
Call apply_theme() once at startup.
"""
from __future__ import annotations


def apply_theme(mode: str = "dark") -> None:
    import customtkinter as ctk
    ctk.set_appearance_mode(mode)      # "dark" | "light" | "system"
    ctk.set_default_color_theme("blue")


# Font tuples for use in CTk widgets
FONTS = {
    "heading_xl": ("Segoe UI", 22, "bold"),
    "heading_lg": ("Segoe UI", 16, "bold"),
    "heading_md": ("Segoe UI", 13, "bold"),
    "heading_sm": ("Segoe UI", 11, "bold"),
    "body":       ("Segoe UI", 12),
    "body_sm":    ("Segoe UI", 10),
    "mono":       ("Consolas", 11),
    "mono_sm":    ("Consolas", 9),
    "badge":      ("Segoe UI", 9, "bold"),
}

# Tag colours for grammar panel
SEVERITY_COLORS = {
    "error":      "#EF4444",
    "warning":    "#F59E0B",
    "suggestion": "#3B82F6",
}

DOMAIN_COLORS = {
    "computer_science":       "#6366F1",
    "mechanical_engineering": "#F97316",
    "electrical_engineering": "#EAB308",
    "management":             "#22C55E",
    "lean_six_sigma":         "#EC4899",
    "pmp":                    "#0EA5E9",
}
