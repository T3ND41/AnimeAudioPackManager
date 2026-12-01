"""Main window: sidebar navigation across the 8 application screens."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QStackedWidget, QStatusBar, QVBoxLayout, QWidget,
)

from ui import dashboard, library_view, add_anime, audio_inspector
from ui import download_view, audio_packs, player_screen, settings_view
from ui.services import Services
from ui.theme import DARK_STYLESHEET


class MainWindow(QMainWindow):
    NAV = [
        ("Dashboard", dashboard.DashboardScreen),
        ("Anime Library", library_view.LibraryScreen),
        ("Add Anime", add_anime.AddAnimeScreen),
        ("Audio Inspector", audio_inspector.InspectorScreen),
        ("Download Manager", download_view.DownloadScreen),
        ("Audio Packs", audio_packs.AudioPacksScreen),
        ("Player", player_screen.PlayerScreen),
        ("Settings", settings_view.SettingsScreen),
    ]

    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        self.setWindowTitle("Anime Audio Pack Manager")
        self.resize(1200, 760)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        side = QWidget()
        side.setFixedWidth(200)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(10, 14, 10, 10)
        logo = QLabel("AAPM")
        logo.setObjectName("h1")
        logo.setStyleSheet("color: #4f7cff; font-weight: 700; padding-left: 8px;")
        side_layout.addWidget(logo)
        sub = QLabel("Audio Pack Manager")
        sub.setObjectName("muted")
        sub.setStyleSheet("padding-left: 8px;")
        side_layout.addWidget(sub)
        side_layout.addSpacing(14)
        self.nav = QListWidget()
        side_layout.addWidget(self.nav)

        layout.addWidget(side)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, stretch=1)

        self.screens: dict[str, QWidget] = {}
        for title, cls in self.NAV:
            self.nav.addItem(QListWidgetItem(title))
            screen = cls(self.services)
            self.stack.addWidget(screen)
            self.screens[title] = screen

        self.nav.currentRowChanged.connect(self._switch)
        self.nav.setCurrentRow(0)

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready")

        self.setCentralWidget(central)
        self.setStyleSheet(DARK_STYLESHEET)

    def _switch(self, row: int) -> None:
        self.stack.setCurrentIndex(row)
        screen = self.screens[self.NAV[row][0]]
        if hasattr(screen, "refresh"):
            screen.refresh()

    def go_to(self, title: str) -> None:
        for i, (t, _) in enumerate(self.NAV):
            if t == title:
                self.nav.setCurrentRow(i)
                break

    def status(self, msg: str) -> None:
        self.statusBar().showMessage(msg)