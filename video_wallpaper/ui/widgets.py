"""Small building blocks shared by the sections."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPalette
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QVBoxLayout


def dot(color: str) -> str:
    """A small colored circle for rich text labels."""
    return f"<span style='color:{color}; font-size: 14pt'>●</span>"


def muted() -> str:
    """The theme's dimmed text color, for rich text (which can't use palette())."""
    return QApplication.palette().color(QPalette.ColorRole.PlaceholderText).name()


def hint_html(text: str) -> str:
    return f"<span style='color: {muted()}'>{text}</span>"


def hint(text: str) -> QLabel:
    """A muted, wrapping explanation line."""
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setStyleSheet("color: palette(placeholder-text);")
    return lab


def icon_label(name: str, size: int = 18) -> QLabel:
    lab = QLabel()
    lab.setPixmap(QIcon.fromTheme(name).pixmap(size, size))
    return lab


def bold_font(widget, scale: float = 1.0):
    f = widget.font()
    f.setPointSizeF(f.pointSizeF() * scale)
    f.setBold(True)
    return f


class Card(QFrame):
    """A rounded section with a heading and an optional explanation.

    Add content to `self.body` (a QVBoxLayout).
    """

    def __init__(self, title: str, text: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setStyleSheet("QFrame#card { background: palette(base);"
                           " border: 1px solid palette(midlight); border-radius: 10px; }")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 16, 16, 16)
        self.body.setSpacing(10)

        name = QLabel(title)
        name.setFont(bold_font(name, 1.1))
        self.body.addWidget(name)
        if text:
            self.body.addWidget(hint(text))
