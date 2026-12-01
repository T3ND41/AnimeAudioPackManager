"""Settings screen: paths, formats, languages, concurrency + dependency checker."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from app import logging_setup
from app.config import DEFAULT_SETTINGS
from ui.services import Services


class SettingsScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Settings")
        title.setObjectName("h1")
        v.addWidget(title)

        form = QFormLayout()
        self.ed_library = QLineEdit()
        self.btn_library = QPushButton("Browse...")
        self.btn_library.clicked.connect(lambda: self._pick_dir(self.ed_library))
        form.addRow("Anime library folder", self._row(self.ed_library, self.btn_library))

        self.ed_audio_out = QLineEdit()
        self.btn_audio_out = QPushButton("Browse...")
        self.btn_audio_out.clicked.connect(lambda: self._pick_dir(self.ed_audio_out))
        form.addRow("Audio output folder", self._row(self.ed_audio_out, self.btn_audio_out))

        self.ed_ffmpeg = QLineEdit()
        self.ed_ffprobe = QLineEdit()
        self.ed_ytdlp = QLineEdit()
        form.addRow("FFmpeg path", self.ed_ffmpeg)
        form.addRow("FFprobe path", self.ed_ffprobe)
        form.addRow("yt-dlp path", self.ed_ytdlp)

        self.ed_player = QLineEdit()
        self.btn_player = QPushButton("Browse...")
        self.btn_player.clicked.connect(self._pick_player)
        form.addRow("Media player (VLC/MPV)", self._row(self.ed_player, self.btn_player))

        self.sp_jobs = QSpinBox()
        self.sp_jobs.setRange(1, 8)
        form.addRow("Maximum concurrent jobs", self.sp_jobs)

        self.cb_default_lang = QComboBox()
        form.addRow("Default first language", self.cb_default_lang)

        self.chk_dup = QCheckBox("Skip duplicate audio automatically")
        form.addRow("", self.chk_dup)

        v.addLayout(form)

        self.btn_save = QPushButton("Save settings")
        self.btn_save.setObjectName("primary")
        self.btn_save.clicked.connect(self._save)
        v.addWidget(self.btn_save)

        v.addSpacing(10)
        dep_label = QLabel("Dependency check")
        dep_label.setObjectName("h2")
        v.addWidget(dep_label)
        self.dep_text = QLabel("Click 'Check dependencies' to verify FFmpeg, FFprobe "
                               "and yt-dlp are installed and reachable.")
        self.dep_text.setWordWrap(True)
        v.addWidget(self.dep_text)
        self.btn_check = QPushButton("Check dependencies")
        self.btn_check.clicked.connect(self._check_deps)
        v.addWidget(self.btn_check)
        v.addStretch(1)

    def _row(self, edit: QLineEdit, btn: QPushButton) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(edit, stretch=1)
        h.addWidget(btn)
        return w

    def _pick_dir(self, edit: QLineEdit) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose folder")
        if d:
            edit.setText(d)

    def _pick_player(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Choose player executable")
        if p:
            self.ed_player.setText(p)

    def refresh(self) -> None:
        cfg = self.services.config
        self.ed_library.setText(cfg.get("library_root"))
        self.ed_audio_out.setText(cfg.get("audio_output_root"))
        self.ed_ffmpeg.setText(cfg.get("ffmpeg_path"))
        self.ed_ffprobe.setText(cfg.get("ffprobe_path"))
        self.ed_ytdlp.setText(cfg.get("ytdlp_path"))
        self.ed_player.setText(cfg.get("media_player_path"))
        self.sp_jobs.setValue(cfg.get("max_concurrent_jobs"))
        self.chk_dup.setChecked(cfg.get("auto_duplicate_skip"))

        from core.language_detector import ISO_LANGUAGE_MAP
        self.cb_default_lang.clear()
        for code, name in ISO_LANGUAGE_MAP.items():
            self.cb_default_lang.addItem(f"{name} ({code})", code)
        defaults = cfg.get("default_languages")
        if defaults:
            idx = self.cb_default_lang.findData(defaults[0])
            if idx >= 0:
                self.cb_default_lang.setCurrentIndex(idx)

    def _save(self) -> None:
        cfg = self.services.config
        cfg.set("library_root", self.ed_library.text().strip())
        cfg.set("audio_output_root", self.ed_audio_out.text().strip())
        cfg.set("ffmpeg_path", self.ed_ffmpeg.text().strip() or "ffmpeg")
        cfg.set("ffprobe_path", self.ed_ffprobe.text().strip() or "ffprobe")
        cfg.set("ytdlp_path", self.ed_ytdlp.text().strip() or "yt-dlp")
        cfg.set("media_player_path", self.ed_player.text().strip())
        cfg.set("max_concurrent_jobs", self.sp_jobs.value())
        cfg.set("auto_duplicate_skip", self.chk_dup.isChecked())
        cfg.set("default_languages", [self.cb_default_lang.currentData()])
        self.services.refresh_from_config()
        QMessageBox.information(self, "Saved", "Settings saved.")

    def _check_deps(self) -> None:
        results = logging_setup.check_dependencies(
            self.ed_ffmpeg.text().strip() or "ffmpeg",
            self.ed_ffprobe.text().strip() or "ffprobe",
            self.ed_ytdlp.text().strip() or "yt-dlp",
        )
        lines = []
        for name, r in results.items():
            mark = "OK" if r["available"] else "MISSING"
            lines.append(f"{name}: {mark} — {r['detail']}")
            if not r["available"]:
                lines.append(f"    How to install: {r['hint']}")
        self.dep_text.setText("\n".join(lines))