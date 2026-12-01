"""Anime Library screen: series list -> seasons -> episodes with language info."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QWidget,
)

from ui.services import Services


class LibraryScreen(QWidget):
    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        title = QLabel("Anime Library")
        title.setObjectName("h1")
        v.addWidget(title)

        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search series...")
        self.search.textChanged.connect(self.refresh)
        search_row.addWidget(self.search, stretch=1)
        v.addLayout(search_row)

        body = QHBoxLayout()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Series / Season / Episode", "Info"])
        self.tree.setColumnWidth(0, 420)
        self.tree.itemSelectionChanged.connect(self._episode_selected)
        body.addWidget(self.tree, stretch=2)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["Ep", "Title", "Available languages", "Downloaded", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        body.addWidget(self.table, stretch=3)
        v.addLayout(body, stretch=1)

        btn_row = QHBoxLayout()
        self.btn_open = QPushButton("Open episode folder")
        self.btn_open.clicked.connect(self._open_folder)
        btn_row.addWidget(self.btn_open)
        btn_row.addStretch(1)
        self.btn_remove = QPushButton("Remove entry from library")
        self.btn_remove.setObjectName("danger")
        self.btn_remove.clicked.connect(self._remove_episode)
        btn_row.addWidget(self.btn_remove)
        v.addLayout(btn_row)

        self._selected_episode: int | None = None

    def refresh(self) -> None:
        q = self.search.text().strip().lower()
        db = self.services.db
        self.tree.clear()
        series_rows = db.query(
            "SELECT id, title FROM series ORDER BY title")
        for s in series_rows:
            if q and q not in s["title"].lower():
                continue
            snode = QTreeWidgetItem([s["title"], ""])
            snode.setData(0, 256, ("series", s["id"]))
            for season in db.query(
                    "SELECT id, number FROM seasons WHERE series_id=? ORDER BY number",
                    (s["id"],)):
                node = QTreeWidgetItem(
                    [f"Season {season['number']:02d}",
                     f"{db.query('SELECT COUNT(*) c FROM episodes WHERE season_id=?', (season['id'],))[0]['c']} episodes"])
                node.setData(0, 256, ("season", season["id"]))
                for ep in db.query(
                        "SELECT id, number, title FROM episodes WHERE season_id=? "
                        "ORDER BY number", (season["id"],)):
                    langs = self.services.seasons.episode_languages(ep["id"])
                    e = QTreeWidgetItem([f"Episode {ep['number']:03d}",
                                         ", ".join(langs["downloaded"]) or "-"])
                    e.setData(0, 256, ("episode", ep["id"]))
                    node.addChild(e)
                snode.addChild(node)
            self.tree.addTopLevelItem(snode)
        self.tree.expandToDepth(1)

    def _episode_selected(self) -> None:
        items = self.tree.selectedItems()
        self.table.setRowCount(0)
        self._selected_episode = None
        if not items:
            return
        kind, oid = items[0].data(0, 256)
        if kind != "episode":
            return
        self._selected_episode = oid
        langs = self.services.seasons.episode_languages(oid)
        self.table.setRowCount(1)
        self.table.setItem(0, 0, QTableWidgetItem("-"))
        vf = self.services.db.query(
            "SELECT number, title FROM episodes WHERE id=?", (oid,))
        if vf:
            self.table.setItem(0, 0, QTableWidgetItem(f"{vf[0]['number']:03d}"))
            self.table.setItem(0, 1, QTableWidgetItem(vf[0]["title"] or ""))
        self.table.setItem(0, 2, QTableWidgetItem(", ".join(langs["available"]) or "Unknown"))
        self.table.setItem(0, 3, QTableWidgetItem(", ".join(langs["downloaded"]) or "-"))
        self.table.setItem(0, 4, QTableWidgetItem("Inspected" if langs["available"] else "Not inspected"))

    def _open_folder(self) -> None:
        if self._selected_episode is None:
            QMessageBox.information(self, "No selection",
                                    "Select an episode in the tree first.")
            return
        row = self.services.db.query(
            "SELECT path FROM video_files WHERE episode_id=? LIMIT 1",
            (self._selected_episode,))
        if not row:
            QMessageBox.information(self, "No video", "This episode has no video file attached.")
            return
        import subprocess
        subprocess.run(["explorer", "/select,", row[0]["path"]])

    def _remove_episode(self) -> None:
        if self._selected_episode is None:
            QMessageBox.information(self, "No selection",
                                    "Select an episode in the tree first.")
            return
        answer = QMessageBox.question(
            self, "Remove episode?",
            "Remove this episode from the library? Your video and audio files on "
            "disk are NOT deleted.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.services.db.execute("DELETE FROM episodes WHERE id=?", (self._selected_episode,))
        self._selected_episode = None
        self.refresh()