"""Application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from .config import APP_NAME
from .ui.window import Window


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName("kde-video-wallpaper-manager")
    window = Window()
    window.show()
    sys.exit(app.exec())
