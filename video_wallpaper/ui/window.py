"""The main window: lays out the four sections and connects them."""

from pathlib import Path

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMainWindow,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..config import APP_NAME
from ..media import fmt_time
from .accent import AccentPanel
from .apply import ApplyPanel
from .chooser import VideoChooser
from .login import LoginPanel
from .widgets import bold_font, hint


def _padded(widget: QWidget, left=0, right=0) -> QWidget:
    wrap = QWidget()
    lay = QVBoxLayout(wrap)
    lay.setContentsMargins(left, 0, right, 0)
    lay.addWidget(widget)
    return wrap


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper"))
        self.video: Path | None = None
        self.video_name = ""

        self.chooser = VideoChooser()
        self.login = LoginPanel()
        self.accent = AccentPanel()
        self.apply_panel = ApplyPanel()

        self.title = QLabel("No video selected")
        self.title.setWordWrap(True)
        self.title.setFont(bold_font(self.title, 1.2))
        self.subtitle = hint("Pick a video on the left to get started.")

        self._build_layout()
        self._connect()
        self.chooser.load_folder()

    def _build_layout(self):
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(6)
        head = QVBoxLayout()
        head.setSpacing(2)
        head.addWidget(self.title)
        head.addWidget(self.subtitle)
        lay.addLayout(head)
        lay.addWidget(self.login)
        lay.addWidget(self.accent)
        lay.addWidget(self.apply_panel)
        lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidget(body)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # The gap between the panels comes from these margins; the splitter
        # handle itself is invisible (Breeze would draw it as a grey bar)
        left = _padded(self.chooser, right=2)
        right = _padded(scroll, left=2)
        left.setMinimumWidth(300)
        right.setMinimumWidth(470)
        split = QSplitter()
        split.setHandleWidth(4)
        split.setStyleSheet("QSplitter::handle { background: transparent; }")
        split.setChildrenCollapsible(False)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 5)
        split.setStretchFactor(1, 4)

        root = QWidget()
        rl = QVBoxLayout(root)
        rl.setContentsMargins(16, 16, 16, 12)
        rl.addWidget(split)
        self.setCentralWidget(root)
        avail = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1140, avail.width() - 40), min(1000, avail.height() - 40))

    def _connect(self):
        self.chooser.selected.connect(self._on_video_selected)
        self.chooser.activated.connect(self._apply)
        self.chooser.empty.connect(self._on_empty_folder)
        self.login.duration_known.connect(self._on_duration)
        self.login.frame_ready.connect(self.accent.set_frame)
        self.login.changed.connect(self._update_summary)
        self.accent.changed.connect(self._update_summary)
        self.accent.message.connect(self._on_accent_message)
        self.apply_panel.requested.connect(self._apply)
        self.apply_panel.finished.connect(self._on_applied)

    # ---------- system colors changed (accent applied here or in System Settings)
    def changeEvent(self, ev):
        super().changeEvent(ev)
        if ev.type() == QEvent.Type.PaletteChange:
            # Style sheets resolve palette(...) only when set: set them again
            for w in self.findChildren(QWidget):
                sheet = w.styleSheet()
                if sheet:
                    w.setStyleSheet("")
                    w.setStyleSheet(sheet)
            self.accent.refresh()

    # ---------- reacting to the sections
    def _on_video_selected(self, video: Path, name: str):
        self.video, self.video_name = video, name.capitalize()
        self.title.setText(self.video_name)
        self.title.setToolTip(video.name)
        self.subtitle.setText("Duration: …")
        self.login.set_video(video)
        self._update_summary()

    def _on_duration(self, secs: float):
        if self.video:
            self.subtitle.setText(f"Duration: {fmt_time(secs, False)}")

    def _on_empty_folder(self, folder: Path):
        self.video = None
        self.title.setText("No videos found")
        self.title.setToolTip("")
        self.subtitle.setText(f"There are no video files in {folder}. "
                              "Use “Change folder…” to pick another one.")
        self._update_summary()

    def _update_summary(self):
        if not self.video:
            self.apply_panel.set_summary(None)
            return
        self.apply_panel.set_summary(
            self.video_name,
            self.login.frame_time() if self.login.apply_enabled() else None,
            self.accent.accent_color() if self.accent.apply_with_wallpaper() else None)

    def _on_accent_message(self, text: str, ok: bool):
        self.statusBar().showMessage(text, 5000 if ok else 10000)
        if not ok:
            self.apply_panel.add_log(text)

    # ---------- applying
    def _apply(self):
        if not self.video:
            return
        args = ["-t", f"{self.login.frame_time():.1f}"]
        if not self.login.apply_enabled():
            args.append("--no-login")
        accent = self.accent.accent_color()
        if accent and self.accent.apply_with_wallpaper():
            args += ["-a", accent]
        args.append(str(self.video))
        self.apply_panel.run(args)

    def _on_applied(self, ok: bool):
        if ok:
            self.chooser.refresh_marks()
            self.accent.refresh()
            self.statusBar().showMessage("Wallpaper applied", 5000)
        else:
            self.statusBar().showMessage("Something went wrong. See the details in the Apply section.",
                                         10000)
