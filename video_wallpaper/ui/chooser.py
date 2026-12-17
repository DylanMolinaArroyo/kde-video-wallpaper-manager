"""Section 1: the grid of videos to choose from."""

from pathlib import Path

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyle,
)

from ..config import DEFAULT_DIR, MIN_THUMB_W, THUMB_TIME, THUMB_W, VIDEO_EXT
from ..jobs import JobRunner
from ..media import display_name, extract_frame
from ..plasma import current_video
from .widgets import Card, icon_label

CURRENT_MARK = "\n(current)"
CELL_TEXT_H = 52   # room under each thumbnail for up to two lines of name
THUMB_PAD = 8      # px of empty space baked around each thumbnail (at THUMB_W size)
GRID_SLACK = 2     # px; measured minimum that keeps the last column from wrapping


class VideoChooser(Card):
    selected = Signal(Path, str)  # video, display name
    activated = Signal()          # double-click: apply right away
    empty = Signal(Path)          # folder has no videos

    def __init__(self, parent=None):
        super().__init__("Choose a video", parent=parent)
        self.folder = DEFAULT_DIR
        self.items: dict[str, QListWidgetItem] = {}
        self.jobs = JobRunner(self)

        self.folder_label = QLabel()
        self.folder_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.folder_label.setStyleSheet("color: palette(placeholder-text);")
        rescan = QPushButton(QIcon.fromTheme("view-refresh"), "Rescan")
        rescan.setToolTip("Look for new videos in the folder")
        rescan.clicked.connect(self.load_folder)
        change = QPushButton(QIcon.fromTheme("folder-open"), "Change folder…")
        change.clicked.connect(self.pick_folder)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        bar.addWidget(icon_label("folder-videos"))
        bar.addWidget(self.folder_label, 1)
        bar.addWidget(rescan)
        bar.addWidget(change)

        self.grid = QListWidget()
        self.grid.setViewMode(QListView.ViewMode.IconMode)
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)
        self.grid.setMovement(QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.grid.setFrameShape(QFrame.Shape.NoFrame)
        self.grid.setToolTip("Double-click a video to apply it right away")
        # _fit_grid decides whether the scrollbar is shown (from the list's outer
        # size and the number of videos) and sizes the cells to fill the rest.
        # Letting Qt toggle it instead would resize the cells, which toggles it
        # again: a flicker loop.
        self.grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid.installEventFilter(self)
        self.grid.currentItemChanged.connect(self._on_current_changed)
        self.grid.itemDoubleClicked.connect(lambda _: self.activated.emit())
        # Thumbnails arrive one by one; lay the grid out again once they settle
        self.relayout = QTimer(self, singleShot=True, interval=120)
        self.relayout.timeout.connect(self.grid.doItemsLayout)

        self.body.addLayout(bar)
        self.body.addWidget(self.grid, 1)

    # ---------- folder
    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Wallpaper folder", str(self.folder))
        if d:
            self.folder = Path(d)
            self.load_folder()

    def load_folder(self):
        self.folder_label.setText(str(self.folder))
        self.grid.clear()
        self.items = {}
        try:
            videos = sorted(p for p in self.folder.iterdir()
                            if p.is_file() and p.suffix.lower() in VIDEO_EXT)
        except OSError:
            videos = []
        placeholder = QIcon.fromTheme("video-x-generic")
        now = current_video()
        for v in videos:
            name = display_name(v)
            item = QListWidgetItem(placeholder, name)
            self._mark(item, str(v) == now)
            item.setData(Qt.ItemDataRole.UserRole, str(v))
            item.setToolTip(v.name)
            self.grid.addItem(item)
            self.items[str(v)] = item
            self.jobs.run(extract_frame, v, THUMB_TIME, THUMB_W,
                          on_done=lambda res, key=str(v): self._set_thumb(key, res))
        self._fit_grid()  # the number of videos decides whether to scroll
        if not videos:
            self.empty.emit(self.folder)
        elif now in self.items:
            self.grid.setCurrentItem(self.items[now])

    def _mark(self, item: QListWidgetItem, current: bool):
        """Highlight the video the desktop is playing now (and label it)."""
        base = item.text().split("\n")[0]
        item.setText(base + (CURRENT_MARK if current else ""))
        if current:
            color = self.palette().color(QPalette.ColorRole.Highlight)
            color.setAlpha(90)
            item.setBackground(color)
        else:
            item.setData(Qt.ItemDataRole.BackgroundRole, None)

    def refresh_marks(self):
        """Move the "(current)" mark to the video the desktop is playing now."""
        now = current_video()
        for path, item in self.items.items():
            self._mark(item, path == now)

    @staticmethod
    def _boxed(pix: QPixmap) -> QPixmap:
        """Fit a frame of any aspect ratio inside a 16:9 box, with bars around it.

        The grid cells are 16:9, so a taller or wider frame would overflow them.
        """
        w, h = THUMB_W, THUMB_W * 9 // 16
        pad = THUMB_PAD
        box = QPixmap(w + 2 * pad, h + 2 * pad)
        box.fill(Qt.GlobalColor.transparent)
        p = QPainter(box)
        p.fillRect(pad, pad, w, h, QColor(0, 0, 0))
        if not pix.isNull():
            pix = pix.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(pad + (w - pix.width()) // 2, pad + (h - pix.height()) // 2, pix)
        p.end()
        return box

    def _set_thumb(self, key: str, frame: Path | None):
        item = self.items.get(key)
        if item is not None and frame:
            item.setIcon(QIcon(self._boxed(QPixmap(str(frame)))))
            self.relayout.start()

    def _on_current_changed(self, item, _prev):
        if item is not None:
            self.selected.emit(Path(item.data(Qt.ItemDataRole.UserRole)), item.text().split("\n")[0])

    # ---------- sizing
    def eventFilter(self, obj, ev):
        if obj is self.grid and ev.type() == QEvent.Type.Resize:
            self._fit_grid()
        return super().eventFilter(obj, ev)

    def _cells(self, width: int) -> tuple[int, int, int]:
        """(columns, cell width, thumbnail width) filling `width` pixels."""
        width -= GRID_SLACK  # a row exactly as wide as the viewport wraps early
        cols = max(1, width // (MIN_THUMB_W + 20))
        cell = width // cols
        return cols, cell, min(cell - 20, THUMB_W)

    @staticmethod
    def _icon_h(thumb: int) -> int:
        """Icon height for a thumbnail `thumb` wide (16:9 image plus its padding)."""
        return thumb * (THUMB_W * 9 // 16 + 2 * THUMB_PAD) // (THUMB_W + 2 * THUMB_PAD)

    def _fit_grid(self):
        """Fill the list's width with as many columns as fit, scrolling only if needed."""
        frame = 2 * self.grid.frameWidth()
        full_w, full_h = self.grid.width() - frame, self.grid.height() - frame
        n = self.grid.count()

        cols, cell, thumb = self._cells(full_w)
        rows = -(-n // cols)  # ceiling division
        needs_scroll = rows * (self._icon_h(thumb) + CELL_TEXT_H) > full_h
        if needs_scroll:
            bar = self.grid.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent, None, self.grid)
            cols, cell, thumb = self._cells(full_w - bar)

        policy = Qt.ScrollBarPolicy.ScrollBarAlwaysOn if needs_scroll else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        if self.grid.verticalScrollBarPolicy() != policy:
            self.grid.setVerticalScrollBarPolicy(policy)
        size = QSize(cell, self._icon_h(thumb) + CELL_TEXT_H)
        if size != self.grid.gridSize():
            self.grid.setIconSize(QSize(thumb, self._icon_h(thumb)))
            self.grid.setGridSize(size)
            self.relayout.start()
