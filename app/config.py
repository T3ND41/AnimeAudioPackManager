from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "AnimeAudioPackManager"

DEFAULT_SETTINGS: dict[str, Any] = {
    "library_root": "",                 # set on first run / Settings screen
    "audio_output_root": "",
    "ffmpeg_path": "ffmpeg",             # "ffmpeg" = resolve from PATH
    "ffprobe_path": "ffprobe",
    "ytdlp_path": "yt-dlp",
    "default_languages": ["eng", "jpn"],
    "preferred_formats": ["mka", "m4a", "flac"],
    "max_concurrent_jobs": 2,
    "media_player_path": "",             # e.g. path to vlc.exe
    "filename_template": "Episode {episode:03d}.{lang2}.{ext}",
    "auto_duplicate_skip": True,
    "auto_season_scan": False,
}

SUPPORTED_VIDEO_EXTENSIONS = {
    ".mkv", ".mp4", ".avi", ".mov", ".webm", ".m4v", ".ts",
}


def app_data_dir() -> Path:
    """Per-user writable app data directory (Windows-aware, portable fallback)."""
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) / APP_NAME if appdata else Path.home() / f".{APP_NAME.lower()}"
    base.mkdir(parents=True, exist_ok=True)
    return base


def logs_dir() -> Path:
    d = app_data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def database_path() -> Path:
    return app_data_dir() / "library.db"


class Config:
    """JSON-backed settings store. Never stores secrets; safe to inspect by user."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or app_data_dir() / "settings.json"
        self.values: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                self.values.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
            except (json.JSONDecodeError, OSError):
                # Corrupt settings must not crash the app; defaults are used and
                # the broken file is preserved as settings.json.bak for review.
                backup = self.path.with_suffix(".json.bak")
                if self.path.exists() and not backup.exists():
                    backup.write_bytes(self.path.read_bytes())
        else:
            self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.values, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def get(self, key: str) -> Any:
        return self.values.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULT_SETTINGS:
            raise KeyError(f"Unknown setting: {key}")
        self.values[key] = value
        self.save()
