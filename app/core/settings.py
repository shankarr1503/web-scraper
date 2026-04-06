"""
Persistent user settings stored in the projects SQLite database.
Settings are key/value strings; typed helpers do conversion.
"""
from __future__ import annotations

from .database import get_projects_conn

_DEFAULTS: dict[str, str] = {
    "gemini_api_key":       "",
    "gemini_model":         "gemini-2.5-flash",
    "default_domain":       "computer_science",
    "export_path":          "",          # empty = user home
    "grammar_enabled":      "true",
    "language_tool_enabled": "true",
    "theme":                "dark",
    "autosave_interval":    "120",       # seconds
    "default_expertise":    "graduate",
    "resend_api_key":       "",
}


class Settings:
    """Thread-safe settings wrapper (singleton)."""

    _instance: "Settings | None" = None

    def __new__(cls) -> "Settings":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._ensure_table()
        return cls._instance

    # ── internal ──────────────────────────────────────────────────────────

    def _ensure_table(self) -> None:
        conn = get_projects_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.commit()
        # seed defaults that are not yet present
        for k, v in _DEFAULTS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v)
            )
        conn.commit()

    # ── public API ────────────────────────────────────────────────────────

    def get(self, key: str, default: str = "") -> str:
        conn = get_projects_conn()
        row  = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        if row:
            return row[0]
        return _DEFAULTS.get(key, default)

    def get_bool(self, key: str, default: bool = False) -> bool:
        return self.get(key, str(default)).lower() in ("true", "1", "yes")

    def get_int(self, key: str, default: int = 0) -> int:
        try:
            return int(self.get(key, str(default)))
        except ValueError:
            return default

    def set(self, key: str, value: str) -> None:
        conn = get_projects_conn()
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value))
        )
        conn.commit()

    def get_all(self) -> dict[str, str]:
        conn  = get_projects_conn()
        rows  = conn.execute("SELECT key, value FROM settings").fetchall()
        result = dict(_DEFAULTS)
        result.update({r[0]: r[1] for r in rows})
        return result


# Module-level singleton
settings = Settings()
