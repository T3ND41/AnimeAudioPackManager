"""Dashboard: library statistics and quick actions."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ui.services import Services


def _stat_card(title: str) -> tuple[QFrame, QLabel, QLabel]:
    card = QFrame()
    card.setStyleSheet(
        "QFrame { background-color: #181b23; border: 1px solid #2a2e3a; "
        "border-radius: 8px; }")
    v = QVBoxLayout(card)
    v.setContentsMargins(16, 14, 16, 14)
    t = QLabel(title)
    t.setObjectName("muted")
    val = QLabel("0")
    val.setObjectName("h1")
    v.addWidget(t)
    v.addWidget(val)
    return card, t, val


class DashboardScreen(QWidget):
    QUICK_ACTIONS = [
        ("Add anime", "Add Anime"),
        ("Import local videos", "Add Anime"),
        ("Add online source", "Add Anime"),
        ("Inspect audio tracks", "Audio Inspector"),
        ("Download audio", "Download Manager"),
        ("Manage audio library", "Audio Packs"),
        ("Settings", "Settings"),
    ]

    def __init__(self, services: Services) -> None:
        super().__init__()
        self.services = services
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(16)

        title = QLabel("Dashboard")
        title.setObjectName("h1")
        v.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(12)
        self.cards: list[tuple[str, QLabel]] = []
        labels = ["Series", "Seasons", "Episodes", "Audio packs",
                  "Languages", "Active downloads", "Failed downloads", "Storage used"]
        for i, lab in enumerate(labels):
            card, _, val = _stat_card(lab)
            grid.addWidget(card, i // 4, i % 4)
            self.cards.append((lab, val))
        v.addLayout(grid)

        actions = QLabel("Quick actions")
        actions.setObjectName("h2")
        v.addWidget(actions)
        row = QHBoxLayout()
        row.setSpacing(10)
        for text, target in self.QUICK_ACTIONS:
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, t=target: self._go(t))
            row.addWidget(b)
        v.addRow = None
        v.addLayout(row)
        v.addStretch(1)

    def _go(self, target: str) -> None:
        win = self.window()
        if hasattr(win, "go_to"):
            win.go_to(target)

    def refresh(self) -> None:
        db = self.services.db
        stats = {
            "Series": db.query("SELECT COUNT(*) c FROM series")[0]["c"],
            "Seasons": db.query("SELECT COUNT(*) c FROM seasons")[0]["c"],
            "Episodes": db.query("SELECT COUNT(*) c FROM episodes")[0]["c"],
            "Audio packs": db.query(
                "SELECT COUNT(*) c FROM audio_packs WHERE status='ok'")[0]["c"],
            "Languages": db.query(
                "SELECT COUNT(DISTINCT language_code) c FROM audio_packs "
                "WHERE status='ok' AND language_code IS NOT NULL")[0]["c"],
            "Active downloads": db.query(
                "SELECT COUNT(*) c FROM download_jobs WHERE status IN "
                "('queued','running')")[0]["c"],
            "Failed downloads": db.query(
                "SELECT COUNT(*) c FROM download_jobs WHERE status='failed'")[0]["c"],
            "Storage used": db.query(
                "SELECT COALESCE(SUM(size_bytes),0) s FROM audio_packs "
                "WHERE status='ok'")[0]["s"],
        }
        for lab, val in self.cards:
            n = stats.get(lab, 0)
            if lab == "Storage used":
                val.setText(f"{n / (1024 ** 3):.2f} GB" if n else "0 GB")
            else:
                val.setText(str(n))