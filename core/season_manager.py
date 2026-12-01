"""Season management: library CRUD, folder scanning, season-wide audio jobs."""
from __future__ import annotations

from pathlib import Path

from app.config import SUPPORTED_VIDEO_EXTENSIONS
from app.database import Database, utc_now
from core import episode_matcher
from core.ffprobe_engine import FFprobeError, inspect_video


class SeasonManager:
    def __init__(self, db: Database, ffprobe_bin: str = "ffprobe") -> None:
        self.db = db
        self.ffprobe_bin = ffprobe_bin

    # ---------- library CRUD ----------
    def add_series(self, title: str, artwork_path: str | None = None) -> int:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO series (title, artwork_path, created_at) VALUES (?, ?, ?)",
            (title.strip(), artwork_path, utc_now()),
        )
        if cur.lastrowid == 0 or cur.rowcount == 0:
            row = self.db.query("SELECT id FROM series WHERE title = ?", (title.strip(),))
            return row[0]["id"]
        return int(cur.lastrowid)

    def add_season(self, series_id: int, number: int, title: str | None = None) -> int:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO seasons (series_id, number, title) VALUES (?, ?, ?)",
            (series_id, number, title),
        )
        if cur.rowcount == 0:
            row = self.db.query(
                "SELECT id FROM seasons WHERE series_id = ? AND number = ?", (series_id, number))
            return row[0]["id"]
        return int(cur.lastrowid)

    def add_episode(self, season_id: int, number: int, title: str | None = None,
                    absolute_number: int | None = None) -> int:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO episodes (season_id, number, title, absolute_number) "
            "VALUES (?, ?, ?, ?)",
            (season_id, number, title, absolute_number),
        )
        if cur.rowcount == 0:
            row = self.db.query(
                "SELECT id FROM episodes WHERE season_id = ? AND number = ?",
                (season_id, number))
            return row[0]["id"]
        return int(cur.lastrowid)

    def attach_video(self, episode_id: int, path: str) -> int:
        p = Path(path)
        cur = self.db.execute(
            "INSERT OR IGNORE INTO video_files (episode_id, path, size_bytes, container, added_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (episode_id, str(p), p.stat().st_size if p.exists() else None,
             p.suffix.lstrip(".").lower(), utc_now()),
        )
        if cur.rowcount == 0:
            row = self.db.query("SELECT id FROM video_files WHERE path = ?", (str(p),))
            return row[0]["id"]
        return int(cur.lastrowid)

    # ---------- folder scanning ----------
    def scan_folder(self, folder: str, series_id: int, season_number: int) -> dict:
        """Scan a folder for videos, parse episode numbers, attach them to a
        season. Files with uncertain numbering are returned for user review —
        they are NOT added automatically."""
        refs = [episode_matcher.parse_filename(p)
                for p in sorted(Path(folder).rglob("*"))
                if p.suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS and p.is_file()]
        added, review = [], []
        season_id = self.add_season(series_id, season_number)
        seen: set[int] = set()
        for r in refs:
            if r.episode is None or r.needs_review:
                review.append(r)
                continue
            ep_id = self.add_episode(season_id, r.episode)
            if ep_id in seen:
                review.append(r)          # duplicate episode number -> user decides
                continue
            seen.add(ep_id)
            self.attach_video(ep_id, r.path)
            added.append(r)
        return {"added": added, "review": review, "season_id": season_id}

    # ---------- inspection + persistence ----------
    def inspect_and_store(self, video_file_id: int) -> int:
        """Run ffprobe on a stored video file and persist its audio streams.
        Returns the number of audio streams found. Never guesses languages."""
        row = self.db.query("SELECT path FROM video_files WHERE id = ?", (video_file_id,))
        if not row:
            raise FFprobeError(f"Video file id {video_file_id} not found in library.")
        info = inspect_video(row[0]["path"], self.ffprobe_bin)
        if info.duration is not None:
            self.db.execute("UPDATE video_files SET duration_seconds = ? WHERE id = ?",
                            (info.duration, video_file_id))
        from core import language_detector
        from app.database import utc_now
        for s in info.audio_streams:
            self.db.execute(
                "INSERT OR REPLACE INTO audio_streams "
                "(video_file_id, stream_index, language_code, language_name, track_title, "
                " codec, channels, sample_rate, bit_rate, is_default, is_commentary, "
                " language_confirmed, inspected_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (video_file_id, s.stream_index,
                 language_detector.normalize_code(s.language_code),
                 language_detector.display_name(s.language_code),
                 s.track_title, s.codec, s.channels, s.sample_rate, s.bit_rate,
                 int(s.is_default), int(s.is_commentary),
                 1 if s.language_code else 0, utc_now()),
            )
        return len(info.audio_streams)

    def set_stream_language(self, stream_id: int, code: str | None, confirmed: bool = True) -> None:
        """Manual language assignment by the user (used when metadata is missing)."""
        from core import language_detector
        norm = language_detector.normalize_code(code)
        self.db.execute(
            "UPDATE audio_streams SET language_code = ?, language_name = ?, "
            "language_confirmed = ? WHERE id = ?",
            (norm, language_detector.display_name(code), int(confirmed), stream_id),
        )

    # ---------- queries ----------
    def season_episodes(self, season_id: int) -> list:
        return self.db.query(
            "SELECT e.id, e.number, e.title, "
            " (SELECT COUNT(*) FROM audio_packs ap WHERE ap.episode_id = e.id) AS pack_count "
            "FROM episodes e WHERE e.season_id = ? ORDER BY e.number", (season_id,))

    def episode_languages(self, episode_id: int) -> dict:
        """Return {'available': [...codes], 'downloaded': [...codes]} for an episode."""
        avail = self.db.query(
            "SELECT DISTINCT as2.language_code FROM audio_streams as2 "
            "JOIN video_files vf ON vf.id = as2.video_file_id "
            "WHERE vf.episode_id = ?", (episode_id,))
        dl = self.db.query(
            "SELECT DISTINCT language_code FROM audio_packs WHERE episode_id = ? AND status='ok'",
            (episode_id,))
        return {"available": [r["language_code"] for r in avail if r["language_code"]],
                "downloaded": [r["language_code"] for r in dl]}