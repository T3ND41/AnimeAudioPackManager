"""Audio pack file organization, rescan and repair of missing references."""
from __future__ import annotations

import re
from pathlib import Path

from app.database import Database, utc_now


def sanitize(text: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text).strip().rstrip(".")


class FileOrganizer:
    def __init__(self, db: Database) -> None:
        self.db = db

    def pack_path(self, audio_root: Path, series_title: str, season: int,
                  episode: int, lang: str, ext: str, template: str) -> Path:
        name = template.format(episode=episode, lang2=lang, ext=ext)
        return (audio_root / sanitize(series_title) / f"Season {season:02d}"
                / "Audio" / sanitize(lang) / name)

    def verify_packs(self) -> list[dict]:
        """Mark audio_packs rows whose file vanished as 'missing' (report only,
        never deletes records so users can repair by moving files back)."""
        missing = []
        for row in self.db.query("SELECT id, path FROM audio_packs WHERE status != 'missing'"):
            p = Path(row["path"])
            if not p.exists():
                self.db.execute("UPDATE audio_packs SET status='missing' WHERE id=?",
                                (row["id"],))
                missing.append({"id": row["id"], "path": row["path"]})
        return missing

    def repair_pack(self, pack_id: int, new_path: str) -> bool:
        """Point an audio pack record at a relocated file (moved by the user)."""
        p = Path(new_path)
        if not p.exists():
            return False
        self.db.execute(
            "UPDATE audio_packs SET path=?, status='ok', size_bytes=? WHERE id=?",
            (str(p), p.stat().st_size, pack_id))
        return True

    def mark_incomplete(self, pack_id: int) -> None:
        self.db.execute("UPDATE audio_packs SET status='incomplete' WHERE id=?", (pack_id,))

    def cleanup_part_files(self, audio_root: Path) -> list[str]:
        """Remove leftover .part files from interrupted runs. Only touches files
        the app itself created (its naming convention, inside audio_root)."""
        removed = []
        for p in Path(audio_root).rglob("*.part"):
            try:
                p.unlink()
                removed.append(str(p))
            except OSError:
                pass
        return removed