"""
Content cache for scraped web pages and AI responses.
Avoids redundant network calls and API usage.
TTL: scrape = 7 days, AI = 30 days.
"""
from __future__ import annotations

import hashlib
from typing import Optional

from app.core.database import get_cache_conn


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class ContentCache:
    _instance: "ContentCache | None" = None

    def __new__(cls) -> "ContentCache":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # ── Scrape cache ──────────────────────────────────────────────────────

    def get_scraped(self, url: str) -> Optional[str]:
        conn = get_cache_conn()
        row  = conn.execute(
            "SELECT content FROM scrape_cache "
            "WHERE url_hash=? AND scraped_at > datetime('now', '-7 days')",
            (_hash(url),),
        ).fetchone()
        return row[0] if row else None

    def set_scraped(self, url: str, content: str, domain: str = "") -> None:
        conn = get_cache_conn()
        conn.execute(
            "INSERT OR REPLACE INTO scrape_cache (url_hash, url, content, domain) VALUES (?,?,?,?)",
            (_hash(url), url, content, domain),
        )
        conn.commit()

    # ── AI cache ──────────────────────────────────────────────────────────

    def get_ai(self, prompt: str) -> Optional[str]:
        conn = get_cache_conn()
        row  = conn.execute(
            "SELECT response FROM ai_cache "
            "WHERE prompt_hash=? AND created_at > datetime('now', '-30 days')",
            (_hash(prompt),),
        ).fetchone()
        return row[0] if row else None

    def set_ai(self, prompt: str, response: str, model: str = "", domain: str = "") -> None:
        conn = get_cache_conn()
        conn.execute(
            "INSERT OR REPLACE INTO ai_cache (prompt_hash, response, model, domain) VALUES (?,?,?,?)",
            (_hash(prompt), response, model, domain),
        )
        conn.commit()

    # ── Maintenance ───────────────────────────────────────────────────────

    def clear_old(self, days: int = 30) -> None:
        conn = get_cache_conn()
        conn.execute(
            "DELETE FROM scrape_cache WHERE scraped_at < datetime('now', ?)",
            (f"-{days} days",),
        )
        conn.execute(
            "DELETE FROM ai_cache WHERE created_at < datetime('now', ?)",
            (f"-{days} days",),
        )
        conn.commit()


cache = ContentCache()
