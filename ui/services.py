"""Application services object: one place holding db, config, and managers,
passed to all UI screens."""
from __future__ import annotations

from app.config import Config
from app.database import Database
from core.download_manager import DownloadManager
from core.file_organizer import FileOrganizer
from core.online_downloader import OnlineDownloader
from core.player_manager import PlayerManager
from core.season_manager import SeasonManager


class Services:
    def __init__(self) -> None:
        self.config = Config()
        self.db = Database()
        self.seasons = SeasonManager(self.db, self.config.get("ffprobe_path"))
        self.downloads = DownloadManager(
            self.db, self.seasons,
            ffmpeg_bin=self.config.get("ffmpeg_path"),
            ffprobe_bin=self.config.get("ffprobe_path"),
            max_workers=self.config.get("max_concurrent_jobs"),
        )
        self.organizer = FileOrganizer(self.db)
        self.online = OnlineDownloader(self.config.get("ytdlp_path"))
        self.player = PlayerManager(self.config.get("media_player_path"))

    def refresh_from_config(self) -> None:
        """Re-read executable paths after the user changes Settings."""
        self.downloads.ffmpeg_bin = self.config.get("ffmpeg_path")
        self.downloads.ffprobe_bin = self.config.get("ffprobe_path")
        self.seasons.ffprobe_bin = self.config.get("ffprobe_path")
        self.online.ytdlp_bin = self.config.get("ytdlp_path")
        self.player.player_path = self.config.get("media_player_path")

    def close(self) -> None:
        self.downloads.stop()
        self.db.close()