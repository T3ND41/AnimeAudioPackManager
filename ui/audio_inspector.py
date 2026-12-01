"""Audio Inspector: runs FFprobe on library episodes and shows every stream,
with manual language assignment for untagged tracks."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from core.ffprobe_engine import FFprobeError
from ui.services import Services


class InspectorScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Audio Inspector")
        title.setObjectName("h1")
        v.addWidget(title)
        hint = QLabel("Select episodes in the Anime Library, then inspect them here. "
                      "Languages come from real stream metadata — nothing is guessed.")
        hint.setObjectName("muted")
        v.addWidget(hint)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["Episode", "Language", "Codec", "Channels", "Sample rate",
             "Default", "Confirmed"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.table, stretch=1)

        row = QHBoxLayout()
        self.btn_scan = QPushButton("Inspect all uninspected episodes")
        self.btn_scan.clicked.connect(self._scan_all)
        row.addWidget(self.btn_scan)
        row.addStretch(1)
        v.addLayout(row)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Set selected stream's language (manual assignment):"))
        self.cb_lang = QComboBox()
        self._fill_languages()
        row2.addWidget(self.cb_lang)
        self.btn_set = QPushButton("Apply to selected stream")
        self.btn_set.clicked.connect(self._apply_language)
        row2.addWidget(self.btn_set)
        v.addLayout(row2)
        v.addStretch(1)

    def _fill_languages(self) -> None:
        from core.language_detector import ISO_LANGUAGE_MAP
        self.cb_lang.clear()
        for code, name in ISO_LANGUAGE_MAP.items():
            self.cb_lang.addItem(f"{name} ({code})", code)

    def refresh(self) -> None:
        self.table.setRowCount(0)
        rows = self.services.db.query(
            "SELECT as2.id, e.number, as2.language_name, as2.codec, as2.channels, "
            "as2.sample_rate, as2.is_default, as2.language_confirmed "
            "FROM audio_streams as2 "
            "JOIN video_files vf ON vf.id = as2.video_file_id "
            "JOIN episodes e ON e.id = vf.episode_id "
            "ORDER BY e.number, as2.stream_index LIMIT 500")
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            vals = [f"{r['number']:03d}", r["language_name"] or "Unknown", r["codec"],
                    str(r["channels"] or "-"), str(r["sample_rate"] or "-"),
                    "Yes" if r["is_default"] else "No",
                    "Yes" if r["language_confirmed"] else "No"]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(val)
                item.setData(256, r["id"])   # stream id on first column
                self.table.setItem(i, c, item)

    def _scan_all(self) -> None:
        db = self.services.db
        uninspected = db.query(
            "SELECT vf.id FROM video_files vf WHERE NOT EXISTS "
            "(SELECT 1 FROM audio_streams a WHERE a.video_file_id = vf.id)")
        errors = 0
        for row in uninspected:
            try:
                self.services.seasons.inspect_and_store(row["id"])
            except FFprobeError as e:
                errors += 1
        self.refresh()
        msg = f"Inspected {len(uninspected) - errors} file(s)."
        if errors:
            msg += f" {errors} file(s) could not be read (see the log for reasons)."
        QMessageBox.information(self, "Inspection complete", msg)

    def _apply_language(self) -> None:
        sel = self.table.selectedItems()
        if not sel:
            QMessageBox.information(self, "No selection",
                                    "Select a stream row in the table first.")
            return
        stream_id = sel[0].data(256)
        code = self.cb_lang.currentData()
        self.services.seasons.set_stream_language(stream_id, code, confirmed=True)
        self.refresh()