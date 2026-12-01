"""SQLite storage with versioned migrations.

Design rules:
- All library data lives in one database file next to the app data dir.
- PRAGMA user_version tracks the schema version; migrations run once, in order.
- Foreign keys are enforced. All timestamps are UTC ISO-8601 strings.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS: dict[int, str] = {
    1: """
    CREATE TABLE series (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT NOT NULL UNIQUE,
        artwork_path TEXT,
        created_at  TEXT NOT NULL
    );
    CREATE TABLE seasons (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        series_id   INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
        number      INTEGER NOT NULL,
        title       TEXT,
        UNIQUE (series_id, number)
    );
    CREATE TABLE episodes (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        season_id       INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
        number          INTEGER NOT NULL,
        absolute_number INTEGER,
        title           TEXT,
        UNIQUE (season_id, number)
    );
    CREATE TABLE video_files (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        episode_id        INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        path              TEXT NOT NULL UNIQUE,
        size_bytes        INTEGER,
        duration_seconds REAL,
        container         TEXT,
        added_at          TEXT NOT NULL
    );
    CREATE TABLE audio_streams (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        video_file_id  INTEGER NOT NULL REFERENCES video_files(id) ON DELETE CASCADE,
        stream_index   INTEGER NOT NULL,
        language_code  TEXT,                -- ISO-639 as reported by ffprobe; NULL = unknown
        language_name  TEXT,
        track_title    TEXT,
        codec          TEXT NOT NULL,
        channels       INTEGER,
        sample_rate    INTEGER,
        bit_rate       INTEGER,
        is_default     INTEGER NOT NULL DEFAULT 0,
        is_commentary  INTEGER NOT NULL DEFAULT 0,
        language_confirmed INTEGER NOT NULL DEFAULT 0,  -- 1 = user confirmed (never guessed)
        inspected_at   TEXT NOT NULL,
        UNIQUE (video_file_id, stream_index)
    );
    CREATE TABLE audio_packs (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        episode_id    INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        video_file_id INTEGER NOT NULL REFERENCES video_files(id),
        language_code TEXT NOT NULL,
        container     TEXT NOT NULL,
        path          TEXT NOT NULL UNIQUE,
        size_bytes    INTEGER,
        source        TEXT NOT NULL CHECK (source IN ('local_extract', 'online')),
        status        TEXT NOT NULL CHECK (status IN ('ok', 'incomplete', 'missing')),
        created_at    TEXT NOT NULL
    );
    CREATE TABLE download_jobs (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        episode_id    INTEGER REFERENCES episodes(id) ON DELETE SET NULL,
        language_code TEXT,
        source        TEXT NOT NULL CHECK (source IN ('local_extract', 'online')),
        url_or_path   TEXT,
        status        TEXT NOT NULL DEFAULT 'queued'
                      CHECK (status IN ('queued','running','paused','done','failed','cancelled')),
        progress      REAL NOT NULL DEFAULT 0.0,
        error         TEXT,
        created_at    TEXT NOT NULL,
        updated_at    TEXT NOT NULL
    );
    CREATE TABLE language_metadata (
        code      TEXT PRIMARY KEY,
        name      TEXT NOT NULL,
        is_custom INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT
    );
    CREATE INDEX idx_audio_streams_video ON audio_streams(video_file_id);
    CREATE INDEX idx_audio_packs_episode ON audio_packs(episode_id);
    """,
}

CURRENT_VERSION = max(MIGRATIONS)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path | None = None) -> None:
        from .config import database_path
        self.path = path or database_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.migrate()

    def migrate(self) -> None:
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        for target in sorted(MIGRATIONS):
            if version < target:
                self.conn.executescript(MIGRATIONS[target])
                self.conn.execute(f"PRAGMA user_version = {target}")
                self.conn.commit()

    # --- generic helpers ---
    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def query(self, sql: str, params: tuple = () ) -> list[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def close(self) -> None:
        self.conn.close()