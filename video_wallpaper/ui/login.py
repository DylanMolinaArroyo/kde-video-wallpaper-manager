"""Section 2: the login screen frame, picked with a slider."""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QSlider

from ..config import PREVIEW_W
from ..jobs import JobRunner
from ..media import duration_of, extract_frame, fmt_time
from .widgets import Card

DEFAULT_TIME = 2.0  # seconds; first frames are often black or a fade-in


class LoginPanel(Card):
    changed = Signal()                # frame moment or checkbox changed
    duration_known = Signal(float)    # seconds
    frame_ready = Signal(Path)        # the frame now shown in the preview

    def __init__(self, parent=None):
        super().__init__("Login screen",
                         "The login screen can't play videos, so it shows a still image. "
                         "<b>The frame shown below is exactly the one that will be used.</b> "
                         "Drag the slider to choose a different moment of the video.",
                         parent=parent)
        self.video: Path | None = None
        self.generation = 0  # ignore results of frames that are no longer wanted
        self.pixmap: QPixmap | None = None
        self.jobs = JobRunner(self)

        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumWidth(320)
        self.preview.setFixedHeight(180)  # replaced by width * 9 / 16 once laid out
        self.preview.setStyleSheet("background: palette(dark); border-radius: 8px;"
                                   "color: palette(bright-text);")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.valueChanged.connect(self._on_slider)
        self.time_label = QLabel(fmt_time(0))
        self.time_label.setMinimumWidth(52)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.debounce = QTimer(self, singleShot=True, interval=180)
        self.debounce.timeout.connect(self._load_frame)

        self.enabled_box = QCheckBox("Apply this frame to the login screen (asks for your admin password)")
        self.enabled_box.setChecked(True)
        self.enabled_box.toggled.connect(self.changed)

        row = QHBoxLayout()
        row.addWidget(QLabel("Moment:"))
        row.addWidget(self.slider, 1)
        row.addWidget(self.time_label)
        self.body.addWidget(self.preview)
        self.body.addLayout(row)
        self.body.addWidget(self.enabled_box)

    # ---------- public
    def set_video(self, video: Path):
        self.video = video
        self.pixmap = None
        self.preview.setText("Loading…")
        self.slider.setRange(0, 0)
        self.jobs.run(duration_of, video, on_done=lambda secs, v=video: self._on_duration(v, secs))

    def frame_time(self) -> float:
        return self.slider.value() / 10

    def apply_enabled(self) -> bool:
        return self.enabled_box.isChecked()

    # ---------- internals
    def _on_duration(self, video: Path, secs: float | None):
        if video != self.video:
            return
        secs = secs or 0.0
        self.slider.blockSignals(True)
        self.slider.setRange(0, max(0, int(secs * 10) - 1))
        self.slider.setValue(min(int(DEFAULT_TIME * 10), self.slider.maximum()))
        self.slider.blockSignals(False)
        self._update_time()
        self.duration_known.emit(secs)
        self._load_frame()

    def _on_slider(self, _):
        self._update_time()
        self.debounce.start()

    def _update_time(self):
        self.time_label.setText(fmt_time(self.frame_time()))
        self.changed.emit()

    def _load_frame(self):
        if not self.video:
            return
        self.generation += 1
        gen = self.generation
        self.jobs.run(extract_frame, self.video, self.frame_time(), PREVIEW_W,
                      on_done=lambda frame: self._on_frame(gen, frame))

    def _on_frame(self, gen: int, frame: Path | None):
        if gen != self.generation:
            return
        if not frame:
            self.preview.setText("Could not read this frame")
            return
        self.pixmap = QPixmap(str(frame))
        self._scale()
        self.frame_ready.emit(frame)

    def _scale(self):
        """Fill the card's width with a 16:9 preview; other shapes are cropped to fit."""
        w = self.preview.width()
        h = w * 9 // 16
        if self.preview.height() != h:
            self.preview.setFixedHeight(h)
        if not self.pixmap or self.pixmap.isNull():
            return
        pix = self.pixmap.scaled(
            w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        self.preview.setPixmap(pix.copy((pix.width() - w) // 2, (pix.height() - h) // 2, w, h))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._scale()
