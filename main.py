"""Anime Audio Pack Manager — application entry point.

Usage:
    python main.py          # launch the desktop GUI
"""
import sys

from PySide6.QtWidgets import QApplication

from app import __version__
from app.logging_setup import setup_logging
from ui.main_window import MainWindow
from ui.services import Services


def main() -> int:
    logger = setup_logging()
    logger.info("Starting Anime Audio Pack Manager v%s", __version__)

    app = QApplication(sys.argv)
    app.setApplicationName("Anime Audio Pack Manager")
    app.setOrganizationName("AnimeAudioPackManager")

    services = Services()
    win = MainWindow(services)
    win.show()

    code = app.exec()

    services.close()
    logger.info("Closed cleanly.")
    return code


if __name__ == "__main__":
    sys.exit(main())