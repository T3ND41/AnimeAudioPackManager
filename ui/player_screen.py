"""Player screen: open episode in configured player, launch with matching
external audio, and remux video + downloaded audio into a new MKV."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from core.ffmpeg_engine import FFmpegError
from core.player_manager import remux_with_audio
from ui.services import Services


class PlayerScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Player")
        title.setObjectName("h1")
        v.addWidget(title)

        note = QLabel(
            "Note: not every media player auto-loads external audio files. VLC and MPV "
            "support it (MPV via 'Play with external audio' below, VLC also accepts "
            "drag-and-drop). For guaranteed track selection use Remux.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        v.addWidget(note)

        row = QHBoxLayout()
        row.addWidget(QLabel("Episode's video:"))
        self.cb_pack = QComboBox()
        self.cb_pack.setMinimumWidth(420)
        row.addWidget(self.cb_pack)
        v.addLayout(row)

        row2 = QHBoxLayout()
        self.btn_play_video = QPushButton("Open episode in player")
        self.btn_play_video.clicked.connect(self._play_video)
        row2.addWidget(self.btn_play_video)
        self.btn_play_audio = QPushButton("Open its audio file")
        self.btn_play_audio.clicked.connect(self._play_audio)
        row2.addWidget(self.btn_play_audio)
        self.btn_play_both = QPushButton("Play video with external audio (MPV)")
        self.btn_play_both.clicked.connect(self._play_both)
        row2.addWidget(self.btn_play_both)
        v.addLayout(row2)

        v.addSpacing(10)
        remux_label = QLabel("Remux: combine the original video and a downloaded audio "
                             "track into a NEW MKV. The original file is never modified.")
        remux_label.setObjectName("h2")
        v.addWidget(remux_label)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Audio pack:"))
        self.cb_audio = QComboBox()
        self.cb_audio.setMinimumWidth(420)
        row3.addWidget(self.cb_audio)
        self.chk_default = QCheckBox("Make this language the default track")
        row3.addWidget(self.chk_default)
        v.addLayout(row3)

        row4 = QHBoxLayout()
        self.btn_remux = QPushButton("Remux into new MKV")
        self.btn_remux.setObjectName("primary")
        self.btn_remux.clicked.connect(self._remux)
        row4.addWidget(self.btn_remux)
        row4.addStretch(1)
        v.addLayout(row4)
        v.addStretch(1)

    def refresh(self) -> None:
        self.cb_pack.clear()
        self.cb_audio.clear()
        # Videos that have at least one downloaded audio pack
        rows = self.services.db.query(
            "SELECT vf.id, vf.path, se.title, s.number AS season, e.number AS ep "
            "FROM video_files vf "
            "JOIN episodes e ON e.id=vf.episode_id "
            "JOIN seasons s ON s.id=e.season_id "
            "JOIN series se ON se.id=s.series_id "
            "WHERE EXISTS (SELECT 1 FROM audio_packs ap WHERE ap.episode_id=e.id) "
            "ORDER BY se.title, e.number")
        for r in rows:
            label = f"{r['title']} S{r['season']:02d}E{r['ep']:03d}"
            self.cb_pack.addItem(label, (r["path"], r["title"], r["season"], r["ep"]))
        self._reload_audio()

    def _reload_audio(self) -> None:
        self.cb_audio.clear()
        data = self.cb_pack.currentData()
        if not data:
            return
        path, series_t, season, ep = data
        packs = self.services.db.query(
            "SELECT ap.language_code, ap.path FROM audio_packs ap "
            "JOIN episodes e ON e.id=ap.episode_id "
            "JOIN seasons s ON s.id=e.season_id "
            "WHERE ap.status='ok' AND s.number=? AND e.number=? "
            "AND e.id IN (SELECT id FROM episodes WHERE season_id IN "
            "(SELECT id FROM seasons WHERE series_id IN (SELECT id FROM series WHERE title=?)))",
            (season, ep, series_t))
        for p in packs:
            self.cb_audio.addItem(f"{p['language_code']} — {Path(p['path']).name}",
                                  p["path"])

    def _current_video(self) -> tuple[str, str, int, int] | None:
        data = self.cb_pack.currentData()
        return data if data else None

    def _play_video(self) -> None:
        cur = self._current_video()
        if not cur:
            QMessageBox.information(self, "Nothing selected", "Choose an episode first.")
            return
        try:
            self.services.player.open_in_player(cur[0])
        except Exception as e:
            QMessageBox.warning(self, "Player error", str(e))

    def _play_audio(self) -> None:
        path = self.cb_audio.currentData()
        if not path:
            QMessageBox.information(self, "No audio selected", "Select an audio pack first.")
            return
        try:
            self.services.player.open_in_player(path)
        except Exception as e:
            QMessageBox.warning(self, "Player error", str(e))

    def _play_both(self) -> None:
        cur = self._current_video()
        audio = self.cb_audio.currentData()
        if not cur or not audio:
            QMessageBox.information(self, "Incomplete selection",
                                    "Choose both an episode and an audio pack.")
            return
        from core.player_manager import PlayerManager
        try:
            PlayerManager.play_with_external_audio(
                self.services.config.get("media_player_path"), cur[0], audio)
        except Exception as e:
            QMessageBox.warning(self, "Player error", str(e))

    def _remux(self) -> None:
        cur = self._current_video()
        audio = self.cb_audio.currentData()
        if not cur or not audio:
            QMessageBox.information(self, "Incomplete selection",
                                    "Choose both an episode and an audio pack.")
            return
        video, series_t, season, ep = cur
        from core.file_organizer import sanitize
        base = Path(video).parent
        lang = self.cb_audio.currentText().split(" — ")[0]
        dest = base / f"{sanitize(Path(video).stem)} [{lang}].mkv"
        if dest.exists():
            QMessageBox.warning(self, "Exists",
                                f"Remux output already exists:\n{dest}\n"
                                "Nothing was overwritten.")
            return
        try:
            out = remux_with_audio(video, audio, dest, lang,
                                   self.chk_default.isChecked(),
                                   self.services.config.get("ffmpeg_path"))
            QMessageBox.information(self, "Remux complete",
                                    f"Created:\n{out}\n\nThe original video was not modified.")
        except (FFmpegError, Exception) as e:
            QMessageBox.warning(self, "Remux failed", str(e))