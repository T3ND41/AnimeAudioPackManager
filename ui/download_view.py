"""Download Manager: season-wide audio extraction queue with progress."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
    QProgressBar, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import QTimer

from core.audio_extractor import choose_extension
from core.download_manager import JobRequest
from core.file_organizer import sanitize
from ui.services import Services


class DownloadScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Download Manager")
        title.setObjectName("h1")
        v.addWidget(title)

        row = QHBoxLayout()
        row.addWidget(QLabel("Series:"))
        self.cb_series = QComboBox()
        self.cb_series.currentIndexChanged.connect(self._load_seasons)
        row.addWidget(self.cb_series)
        row.addWidget(QLabel("Season:"))
        self.cb_season = QComboBox()
        self.cb_season.currentIndexChanged.connect(self._load_episodes)
        row.addWidget(self.cb_season)
        v.addLayout(row)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Languages to download (pick up to 2):"))
        self.cb_lang1 = QComboBox()
        self.cb_lang2 = QComboBox()
        self.cb_lang2.addItem("(none)", "")
        for cb in (self.cb_lang1, self.cb_lang2):
            row2.addWidget(cb)
        self.btn_reload_langs = QPushButton("Refresh languages")
        self.btn_reload_langs.clicked.connect(self._fill_languages)
        row2.addWidget(self.btn_reload_langs)
        v.addLayout(row2)

        self.chk_whole_season = QCheckBox("Select entire season")
        self.chk_whole_season.toggled.connect(self._whole_season_toggled)
        v.addWidget(self.chk_whole_season)

        self.ep_table = QTableWidget()
        self.ep_table.setColumnCount(4)
        self.ep_table.setHorizontalHeaderLabels(["", "Ep", "Available languages", "Downloaded"])
        self.ep_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.ep_table, stretch=1)

        row3 = QHBoxLayout()
        self.btn_start = QPushButton("Start extraction")
        self.btn_start.setObjectName("primary")
        self.btn_start.clicked.connect(self._start)
        row3.addWidget(self.btn_start)
        self.btn_retry = QPushButton("Retry failed")
        self.btn_retry.clicked.connect(self._retry_failed)
        row3.addWidget(self.btn_retry)
        row3.addStretch(1)
        v.addLayout(row3)

        v.addWidget(QLabel("Queue:"))
        self.queue_table = QTableWidget()
        self.queue_table.setColumnCount(5)
        self.queue_table.setHorizontalHeaderLabels(
            ["Episode", "Language", "Status", "Progress", "Message"])
        self.queue_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.queue_table, stretch=1)

        # Progress callback is called from worker threads -> marshal via timer.
        self._updates: list[tuple] = []
        self.services.downloads.progress_callback = self._on_progress
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._drain_updates)
        self._timer.start(400)

    # ---------- data loading ----------
    def refresh(self) -> None:
        self.cb_series.blockSignals(True)
        self.cb_series.clear()
        for s in self.services.db.query("SELECT id, title FROM series ORDER BY title"):
            self.cb_series.addItem(s["title"], s["id"])
        self.cb_series.blockSignals(False)
        self._load_seasons()
        self._fill_languages()
        self._refresh_queue()

    def _fill_languages(self) -> None:
        langs = self.services.db.query(
            "SELECT DISTINCT language_code, language_name FROM audio_streams "
            "WHERE language_code IS NOT NULL ORDER BY language_code")
        for cb in (self.cb_lang1, self.cb_lang2):
            keep = cb.currentData()
            cb.clear()
            if cb is self.cb_lang2:
                cb.addItem("(none)", "")
            for l in langs:
                cb.addItem(f"{l['language_name']} ({l['language_code']})", l["language_code"])
            if keep:
                idx = cb.findData(keep)
                if idx >= 0:
                    cb.setCurrentIndex(idx)
        defaults = self.services.config.get("default_languages")
        if defaults:
            idx = self.cb_lang1.findData(defaults[0])
            if idx >= 0:
                self.cb_lang1.setCurrentIndex(idx)

    def _load_seasons(self) -> None:
        self.cb_season.blockSignals(True)
        self.cb_season.clear()
        sid = self.cb_series.currentData()
        if sid:
            for s in self.services.db.query(
                    "SELECT id, number FROM seasons WHERE series_id=? ORDER BY number",
                    (sid,)):
                self.cb_season.addItem(f"Season {s['number']:02d}", s["id"])
        self.cb_season.blockSignals(False)
        self._load_episodes()

    def _load_episodes(self) -> None:
        season_id = self.cb_season.currentData()
        self.ep_table.setRowCount(0)
        if not season_id:
            return
        eps = self.services.db.query(
            "SELECT id, number FROM episodes WHERE season_id=? ORDER BY number",
            (season_id,))
        self.ep_table.setRowCount(len(eps))
        from PySide6.QtWidgets import QHeaderView  # noqa: F401 (already imported)
        for i, ep in enumerate(eps):
            from PySide6.QtWidgets import QCheckBox as CB
            cb = CB()
            self.ep_table.setCellWidget(i, 0, cb)
            self.ep_table.setItem(i, 1, QTableWidgetItem(f"{ep['number']:03d}"))
            langs = self.services.seasons.episode_languages(ep["id"])
            self.ep_table.setItem(i, 2,
                QTableWidgetItem(", ".join(langs["available"]) or "Not inspected"))
            self.ep_table.setItem(i, 3,
                QTableWidgetItem(", ".join(langs["downloaded"]) or "-"))
            # remember episode id on the Ep column item
            self.ep_table.item(i, 1).setData(256, ep["id"])

    def _whole_season_toggled(self, on: bool) -> None:
        for i in range(self.ep_table.rowCount()):
            cb = self.ep_table.cellWidget(i, 0)
            if cb:
                cb.setChecked(on)

    # ---------- actions ----------
    def _start(self) -> None:
        season_id = self.cb_season.currentData()
        if not season_id:
            QMessageBox.information(self, "Nothing selected",
                                    "Choose a series and season first.")
            return
        langs = [self.cb_lang1.currentData()]
        l2 = self.cb_lang2.currentData()
        if l2 and l2 != langs[0]:
            langs.append(l2)
        if not langs or not langs[0]:
            QMessageBox.warning(self, "Language needed", "Select at least one language.")
            return

        selected: list[int] = []
        for i in range(self.ep_table.rowCount()):
            cb = self.ep_table.cellWidget(i, 0)
            if cb and cb.isChecked():
                selected.append(self.ep_table.item(i, 1).data(256))
        if not selected:
            QMessageBox.warning(self, "No episodes selected",
                                 "Tick episode checkboxes or 'Select entire season'.")
            return

        cfg = self.services.config
        audio_root = Path(cfg.get("audio_output_root") or "")
        if not str(audio_root):
            QMessageBox.warning(self, "No output folder",
                                "Set the audio output location in Settings first.")
            return
        template = cfg.get("filename_template")
        series_title = self.services.db.query(
            "SELECT s.title, se.number FROM series s JOIN seasons se "
            "ON se.series_id=s.id WHERE se.id=?", (season_id,))[0]

        skipped = 0
        missing = []
        for ep_id in selected:
            for lang in langs:
                stream = self.services.db.query(
                    "SELECT a.stream_index, a.codec, vf.id AS video_file_id, vf.path "
                    "FROM audio_streams a JOIN video_files vf ON vf.id=a.video_file_id "
                    "WHERE vf.episode_id=? AND a.language_code=? ORDER BY a.stream_index "
                    "LIMIT 1", (ep_id, lang))
                if not stream:
                    missing.append((ep_id, lang))
                    continue
                ep_num = self.services.db.query(
                    "SELECT number FROM episodes WHERE id=?", (ep_id,))[0]["number"]
                ext = choose_extension(stream[0]["codec"])
                dest = self.services.organizer.pack_path(
                    audio_root, series_title["title"], series_title["number"],
                    ep_num, lang, ext, template)
                req = JobRequest(ep_id, stream[0]["video_file_id"],
                                 stream[0]["stream_index"], lang, dest)
                if self.services.downloads.enqueue(req) is None:
                    skipped += 1     # duplicate prevention
        self.services.downloads.start()
        msg = f"Queued {len(selected) * len(langs) - skipped - len(missing)} job(s)."
        if skipped:
            msg += f" Skipped {skipped} duplicate(s)."
        if missing:
            msg += (f" {len(missing)} requested track(s) were NOT found in the "
                    "source files — nothing was downloaded for them.")
        QMessageBox.information(self, "Extraction started", msg)
        self._refresh_queue()

    def _retry_failed(self) -> None:
        failed = self.services.db.query(
            "SELECT id FROM download_jobs WHERE status='failed'")
        for r in failed:
            self.services.downloads.retry(r["id"])
        if failed:
            self.services.downloads.start()

    # ---------- live progress ----------
    def _on_progress(self, job_id, progress, status, msg) -> None:
        self._updates.append((job_id, progress, status, msg))

    def _drain_updates(self) -> None:
        if not self._updates:
            return
        updates = self._updates
        self._updates = []
        self._refresh_queue()

    def _refresh_queue(self) -> None:
        rows = self.services.db.query(
            "SELECT j.id, e.number, j.language_code, j.status, j.progress, j.error "
            "FROM download_jobs j LEFT JOIN episodes e ON e.id=j.episode_id "
            "ORDER BY j.id DESC LIMIT 100")
        self.queue_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.queue_table.setItem(i, 0, QTableWidgetItem(
                f"{r['number']:03d}" if r["number"] is not None else "-"))
            self.queue_table.setItem(i, 1, QTableWidgetItem(r["language_code"] or "-"))
            self.queue_table.setItem(i, 2, QTableWidgetItem(r["status"]))
            bar_item = QTableWidgetItem()
            self.queue_table.setItem(i, 3, QTableWidgetItem(f"{r['progress'] * 100:.0f}%"))
            self.queue_table.setItem(i, 4, QTableWidgetItem(r["error"] or ""))