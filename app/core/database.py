"""
SQLite connection manager for the desktop app.

Two databases are managed:
  - projects.db  → course & book projects
  - cache.db     → scraped content + AI response cache
"""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

# Place databases next to the app/ directory so they survive re-installs
_APP_DIR = Path(__file__).resolve().parent.parent
_DB_DIR  = _APP_DIR / "data" / "appdb"
_DB_DIR.mkdir(parents=True, exist_ok=True)

PROJECTS_DB = str(_DB_DIR / "projects.db")
CACHE_DB    = str(_DB_DIR / "cache.db")


class _ConnectionPool:
    """Thread-local SQLite connections with WAL mode enabled."""

    def __init__(self, path: str) -> None:
        self._path = path
        self._local = threading.local()

    def get(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(self._path, check_same_thread=False)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.row_factory = sqlite3.Row
            self._local.conn = conn
        return self._local.conn

    def close(self) -> None:
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


_projects_pool = _ConnectionPool(PROJECTS_DB)
_cache_pool    = _ConnectionPool(CACHE_DB)


def get_projects_conn() -> sqlite3.Connection:
    return _projects_pool.get()


def get_cache_conn() -> sqlite3.Connection:
    return _cache_pool.get()


def execute(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> sqlite3.Cursor:
    return conn.execute(sql, params)


def fetchall(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list:
    return conn.execute(sql, params).fetchall()


def fetchone(conn: sqlite3.Connection, sql: str, params: tuple = ()):
    return conn.execute(sql, params).fetchone()
