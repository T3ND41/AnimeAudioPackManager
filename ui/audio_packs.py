"""Audio Packs screen: all downloaded audio files with verify/repair."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ui.services import Services


class AudioPacksScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Audio Packs")
        title.setObjectName("h1")
        v.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["Series", "Season", "Episode", "Language", "File", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.table, stretch=1)

        row = QHBoxLayout()
        self.btn_verify = QPushButton("Verify all packs (find missing files)")
        self.btn_verify.clicked.connect(self._verify)
        row.addWidget(self.btn_verify)
        self.btn_repair = QPushButton("Repair selected pack (relocate file...)")
        self.btn_repair.clicked.connect(self._repair)
        row.addWidget(self.btn_repair)
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(1)

    def refresh(self) -> None:
        rows = self.services.db.query(
            "SELECT ap.id, se.title AS series, s.number AS season, e.number AS ep, "
            "ap.language_code, ap.path, ap.status "
            "FROM audio_packs ap "
            "JOIN episodes e ON e.id=ap.episode_id "
            "JOIN seasons s ON s.id=e.season_id "
            "JOIN series se ON se.id=s.series_id "
            "ORDER BY se.title, s.number, e.number, ap.language_code")
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            vals = [r["series"], f"{r['season']:02d}", f"{r['ep']:03d}",
                    r["language_code"], r["path"], r["status"]]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(val)
                item.setData(256, r["id"])
                self.table.setItem(i, c, item)

    def _verify(self) -> None:
        missing = self.services.organizer.verify_packs()
        self.refresh()
        if missing:
            QMessageBox.information(
                self, "Verification done",
                f"{len(missing)} pack file(s) are missing on disk. Records are kept; "
                "select a pack and use 'Repair' to point it at the moved file.")
        else:
            QMessageBox.information(self, "Verification done",
                                    "All audio pack files are present.")

    def _repair(self) -> None:
        sel = self.table.selectedItems()
        if not sel:
            QMessageBox.information(self, "No selection",
                                    "Select a pack row first.")
            return
        pack_id = sel[0].data(256)
        path, _ = QFileDialog.getOpenFileName(self, "Locate the moved audio file")
        if not path:
            return
        if self.services.organizer.repair_pack(pack_id, path):
            self.refresh()
            QMessageBox.information(self, "Repaired", "The pack now points to the new file.")
        else:
            QMessageBox.warning(self, "Not found", "That file does not exist.")