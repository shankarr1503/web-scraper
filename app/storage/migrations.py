"""
Sequential SQLite migrations.
Each migration is a plain function; run_migrations() applies them in order
and records the applied version in the schema_version table.
"""
from __future__ import annotations

import sqlite3

from app.core.database import get_projects_conn, get_cache_conn


# ── migrations list ────────────────────────────────────────────────────────

def _m001_create_projects(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            domain      TEXT    NOT NULL,
            type        TEXT    NOT NULL CHECK(type IN ('course','book')),
            description TEXT    DEFAULT '',
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            status      TEXT    NOT NULL DEFAULT 'draft'
        );

        CREATE TABLE IF NOT EXISTS modules (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            order_index  INTEGER NOT NULL DEFAULT 0,
            title        TEXT    NOT NULL,
            content_json TEXT    NOT NULL DEFAULT '{}',
            created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS chapters (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            order_index  INTEGER NOT NULL DEFAULT 0,
            title        TEXT    NOT NULL,
            content_json TEXT    NOT NULL DEFAULT '{}',
            created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS citations (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id    INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            source_url    TEXT,
            title         TEXT,
            authors       TEXT,
            year          TEXT,
            formatted_apa TEXT,
            formatted_ieee TEXT,
            formatted_mla  TEXT
        );

        CREATE TABLE IF NOT EXISTS export_history (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            format     TEXT    NOT NULL,
            path       TEXT    NOT NULL,
            exported_at TEXT   NOT NULL DEFAULT (datetime('now'))
        );
        """
    )


def _m002_create_cache(cache_conn: sqlite3.Connection) -> None:
    cache_conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS scrape_cache (
            url_hash   TEXT PRIMARY KEY,
            url        TEXT NOT NULL,
            content    TEXT NOT NULL,
            scraped_at TEXT NOT NULL DEFAULT (datetime('now')),
            domain     TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS ai_cache (
            prompt_hash TEXT PRIMARY KEY,
            response    TEXT NOT NULL,
            model       TEXT NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            domain      TEXT DEFAULT ''
        );
        """
    )


def _m003_settings_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )


def _m004_knowledge_atoms(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS knowledge_atoms (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            topic          TEXT    NOT NULL,
            concept        TEXT    NOT NULL,
            definition     TEXT    NOT NULL,
            formula        TEXT    DEFAULT '',
            latex          TEXT    DEFAULT '',
            dependencies   TEXT    DEFAULT '[]',
            applications   TEXT    DEFAULT '[]',
            source_url     TEXT    DEFAULT '',
            quality_score  REAL    DEFAULT 0.0,
            embedding_hash TEXT    DEFAULT '',
            created_at     TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_atoms_topic ON knowledge_atoms(topic);
        CREATE INDEX IF NOT EXISTS idx_atoms_hash  ON knowledge_atoms(embedding_hash);
        """
    )


def _m005_knowledge_graph(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS graph_edges (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id    INTEGER NOT NULL REFERENCES knowledge_atoms(id) ON DELETE CASCADE,
            target_id    INTEGER NOT NULL REFERENCES knowledge_atoms(id) ON DELETE CASCADE,
            relation     TEXT    NOT NULL CHECK(relation IN ('depends_on','leads_to','related','example_of')),
            weight       REAL    NOT NULL DEFAULT 1.0,
            created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_edges_unique
            ON graph_edges(source_id, target_id, relation);

        CREATE TABLE IF NOT EXISTS master_books (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            topic           TEXT    NOT NULL,
            title           TEXT    NOT NULL,
            content_json    TEXT    NOT NULL DEFAULT '{}',
            quality_score   REAL    DEFAULT 0.0,
            atom_count      INTEGER DEFAULT 0,
            status          TEXT    NOT NULL DEFAULT 'generating',
            created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at      TEXT    NOT NULL DEFAULT (datetime('now'))
        );
        """
    )


# ── runner ────────────────────────────────────────────────────────────────

def _m006_layered_documents(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS layered_documents (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            topic          TEXT    NOT NULL,
            title          TEXT    NOT NULL,
            content_json   TEXT    NOT NULL DEFAULT '{}',
            quality_score  REAL    DEFAULT 0.0,
            section_count  INTEGER DEFAULT 0,
            status         TEXT    NOT NULL DEFAULT 'generating',
            created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at     TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_layered_topic ON layered_documents(topic);
        """
    )


def _m007_professor_courses(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS professor_courses (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            topic              TEXT    NOT NULL,
            title              TEXT    NOT NULL,
            tagline            TEXT    DEFAULT '',
            overview           TEXT    DEFAULT '',
            subject_type       TEXT    DEFAULT 'general',
            curriculum_json    TEXT    NOT NULL DEFAULT '{}',
            total_sections     INTEGER DEFAULT 0,
            generated_sections INTEGER DEFAULT 0,
            status             TEXT    NOT NULL DEFAULT 'generating',
            created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at         TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS professor_sections (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id       INTEGER NOT NULL REFERENCES professor_courses(id) ON DELETE CASCADE,
            chapter_idx     INTEGER NOT NULL,
            section_idx     INTEGER NOT NULL,
            chapter_title   TEXT    DEFAULT '',
            section_title   TEXT    DEFAULT '',
            section_number  TEXT    DEFAULT '',
            content_json    TEXT    NOT NULL DEFAULT '{}',
            created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
            UNIQUE(course_id, chapter_idx, section_idx)
        );

        CREATE INDEX IF NOT EXISTS idx_prof_sections ON professor_sections(course_id);
        """
    )


_MIGRATIONS_PROJECTS = [
    (1, _m001_create_projects),
    (3, _m003_settings_table),
    (4, _m004_knowledge_atoms),
    (5, _m005_knowledge_graph),
    (6, _m006_layered_documents),
    (7, _m007_professor_courses),
]

_MIGRATIONS_CACHE = [
    (2, _m002_create_cache),
]


def _ensure_version_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    conn.commit()


def _applied_versions(conn: sqlite3.Connection) -> set:
    return {
        row[0]
        for row in conn.execute("SELECT version FROM schema_version").fetchall()
    }


def _apply(conn: sqlite3.Connection, version: int, fn) -> None:
    fn(conn)
    conn.execute(
        "INSERT OR IGNORE INTO schema_version (version) VALUES (?)", (version,)
    )
    conn.commit()


def run_migrations() -> None:
    """Call once at application startup."""
    pconn = get_projects_conn()
    cconn = get_cache_conn()

    _ensure_version_table(pconn)
    _ensure_version_table(cconn)

    applied_p = _applied_versions(pconn)
    for version, fn in _MIGRATIONS_PROJECTS:
        if version not in applied_p:
            _apply(pconn, version, fn)

    applied_c = _applied_versions(cconn)
    for version, fn in _MIGRATIONS_CACHE:
        if version not in applied_c:
            _apply(cconn, version, fn)
