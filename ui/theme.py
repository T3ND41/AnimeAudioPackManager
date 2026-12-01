"""Shared dark-theme stylesheet and small reusable widgets."""
from __future__ import annotations

DARK_STYLESHEET = """
QWidget { background-color: #14161c; color: #e8eaf0; font-family: 'Segoe UI'; font-size: 13px; }
QMainWindow, QDialog { background-color: #14161c; }
QLabel#h1 { font-size: 22px; font-weight: 600; color: #ffffff; }
QLabel#h2 { font-size: 15px; font-weight: 600; color: #dfe3ee; }
QLabel#muted { color: #8b90a0; }
QPushButton { background-color: #2a2e3a; border: 1px solid #3a3f4e; border-radius: 6px;
              padding: 7px 14px; }
QPushButton:hover { background-color: #343947; }
QPushButton:pressed { background-color: #232733; }
QPushButton:disabled { color: #5b606e; background-color: #1d2029; }
QPushButton#primary { background-color: #4f7cff; border: none; color: white; font-weight: 600; }
QPushButton#primary:hover { background-color: #6390ff; }
QPushButton#danger { background-color: #7c3a3a; border: none; }
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit { background-color: #1d2029; border: 1px solid #3a3f4e;
              border-radius: 6px; padding: 6px 8px; selection-background-color: #4f7cff; }
QTableWidget, QTreeView { background-color: #181b23; alternate-background-color: #1d2029;
              gridline-color: #2a2e3a; border: 1px solid #2a2e3a; border-radius: 6px; }
QHeaderView::section { background-color: #232733; color: #c9cddb; padding: 6px;
              border: none; border-right: 1px solid #2a2e3a; }
QProgressBar { background-color: #1d2029; border: 1px solid #3a3f4e; border-radius: 6px;
              text-align: center; height: 18px; }
QProgressBar::chunk { background-color: #4f7cff; border-radius: 5px; }
QTabWidget::pane { border: 1px solid #2a2e3a; border-radius: 6px; }
QTabBar::tab { background-color: #1d2029; padding: 8px 16px; color: #8b90a0; }
QTabBar::tab:selected { background-color: #2a2e3a; color: #ffffff; }
QStatusBar { background-color: #181b23; color: #8b90a0; }
QListWidget { background-color: #181b23; border: 1px solid #2a2e3a; border-radius: 6px; }
QListWidget::item:selected { background-color: #2a2e3a; color: #ffffff; }
QScrollBar:vertical { background: #14161c; width: 10px; }
QScrollBar::handle:vertical { background: #2a2e3a; border-radius: 5px; }
QCheckBox::indicator { width: 16px; height: 16px; }
QMessageBox { background-color: #181b23; }
QGroupBox { border: 1px solid #2a2e3a; border-radius: 6px; margin-top: 12px;
            padding-top: 8px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #c9cddb; }
"""