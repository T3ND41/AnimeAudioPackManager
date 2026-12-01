"""Add Anime screen: series creation, folder import with episode review,
online source URLs."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMessageBox, QProgressDialog, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from app.config import SUPPORTED_VIDEO_EXTENSIONS
from ui.services import Services


class AddAnimeScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Add Anime")
        title.setObjectName("h1")
        v.addWidget(title)

        row = QHBoxLayout()
        row.addWidget(QLabel("Series title:"))
        self.ed_title = QLineEdit()
        self.ed_title.setPlaceholderText("e.g. Naruto Shippuden")
        row.addWidget(self.ed_title, stretch=1)
        v.addLayout(row)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Season number:"))
        self.sp_season = QSpinBox()
        self.sp_season.setRange(1, 99)
        row2.addWidget(self.sp_season)
        row2.addSpacing(20)
        self.btn_folder = QPushButton("Import a local folder...")
        self.btn_folder.clicked.connect(self._pick_folder)
        row2.addWidget(self.btn_folder)
        v.addLayout(row2)

        self.chk_rescan = QCheckBox("Re-scan (update) this series' episodes if the folder changed")
        self.chk_rescan.setChecked(True)
        v.addWidget(self.chk_rescan)

        v.addWidget(QLabel("Import review (files needing your confirmation are listed, "
                           "nothing is merged automatically):"))
        self.review_list = QListWidget()
        v.addWidget(self.review_list)

        v.addWidget(QLabel("Online sources (yt-dlp URLs are inspected in the "
                           "Audio Inspector / Download screens):"))
        self.ed_url = QLineEdit()
        self.ed_url.setPlaceholderText("Paste a supported media or playlist URL")
        row3 = QHBoxLayout()
        row3.addWidget(self.ed_url, stretch=1)
        self.btn_url = QPushButton("Save URL for inspection")
        self.btn_url.clicked.connect(self._save_url)
        row3.addWidget(self.btn_url)
        v.addLayout(row3)

        v.addStretch(1)

    def refresh(self) -> None:
        pass

    def _pick_folder(self) -> None:
        series_title = self.ed_title.text().strip()
        if not series_title:
            QMessageBox.warning(self, "Title needed",
                                "Enter a series title first.")
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose anime folder")
        if not folder:
            return
        series_id = self.services.seasons.add_series(series_title)
        result = self.services.seasons.scan_folder(folder, series_id, self.sp_season.value())
        self.review_list.clear()
        for r in result["review"]:
            self.review_list.addItem(
                f"Needs review: {Path(r.path).name}  (parsed as ep {r.episode})")
        added = len(result["added"])
        msg = (f"Imported {added} episode(s) into Season {self.sp_season.value():02d} "
               f"of '{series_title}'.")
        if result["review"]:
            msg += f" {len(result['review'])} file(s) need your confirmation below."
        QMessageBox.information(self, "Import complete", msg)

    def _save_url(self) -> None:
        url = self.ed_url.text().strip()
        if not url:
            return
        self.ed_url.clear()
        self.review_list.addItem(f"URL saved for inspection: {url}")
        QMessageBox.information(
            self, "Saved",
            "The URL is stored. Inspect available audio formats from the "
            "Audio Inspector screen before downloading.")