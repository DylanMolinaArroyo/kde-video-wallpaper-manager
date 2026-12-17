"""Application entry point."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .config import APP_NAME
from .ui.window import Window

ICON_NAME = "video-wallpaper-manager"  # also the .desktop and icon file name


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(ICON_NAME)
    # The file itself, not QIcon.fromTheme: KDE would resolve the name to an icon
    # theme's "kde" icon (it shortens names at each dash), see install.sh
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent.parent / "icons" / f"{ICON_NAME}.svg")))
    window = Window()
    window.show()
    sys.exit(app.exec())
