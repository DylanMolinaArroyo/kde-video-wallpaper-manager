"""Section 3: picking the accent color from the login frame's main colors."""

from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import QButtonGroup, QCheckBox, QHBoxLayout, QLabel, QPushButton

from ..colors import extract_colors, vivid
from ..jobs import JobRunner
from ..plasma import current_accent, set_accent
from .widgets import Card, dot, hint, hint_html

SWATCH_STYLE = (
    "QPushButton {{ background: {bg}; color: {fg}; border: 1px solid rgba(127,127,127,.5);"
    " border-radius: 6px; font-size: 16px; }}"
    "QPushButton:checked {{ border: 3px solid palette(highlight); }}")


class AccentPanel(Card):
    changed = Signal()
    message = Signal(str, bool)  # text, ok

    def __init__(self, parent=None):
        super().__init__("Accent color", parent=parent)
        self.colors: list[dict[str, Any]] = []
        self.frame: Path | None = None
        self.jobs = JobRunner(self)

        self.swatch_row = QHBoxLayout()
        self.swatch_row.setSpacing(8)
        self.swatch_group = QButtonGroup(self, exclusive=True)
        self.swatch_group.idClicked.connect(lambda _: self._update_selected())
        self.status = hint("Colors appear once a frame is loaded.")

        self.swatch = QLabel()
        self.swatch.setFixedSize(32, 32)
        self.label = QLabel()
        self.set_now_btn = QPushButton(QIcon.fromTheme("color-management"), "Set accent only")
        self.set_now_btn.setToolTip("Change only the accent color now, without touching the wallpaper")
        self.set_now_btn.setEnabled(False)
        self.set_now_btn.clicked.connect(self._set_now)

        self.vivid_box = QCheckBox("Make vivid")
        self.vivid_box.setToolTip("Keeps the hue but makes the color brighter and more saturated.\n"
                                  "Useful for dark videos, whose colors are often too dull for an accent.")
        self.vivid_box.setChecked(True)
        self.vivid_box.toggled.connect(self._update_selected)
        self.with_wallpaper_box = QCheckBox("Apply this accent color together with the wallpaper")
        self.with_wallpaper_box.setChecked(True)
        self.with_wallpaper_box.toggled.connect(self.changed)

        selected_row = QHBoxLayout()
        selected_row.setSpacing(10)
        selected_row.addWidget(self.swatch)
        selected_row.addWidget(self.label, 1)
        selected_row.addWidget(self.set_now_btn)

        self.body.addLayout(self.swatch_row)
        self.body.addWidget(self.status)
        self.body.addLayout(selected_row)
        self.body.addWidget(self.vivid_box)
        self.body.addWidget(self.with_wallpaper_box)

    # ---------- public
    def set_frame(self, frame: Path):
        """Show the main colors of this frame."""
        self.frame = frame
        self.jobs.run(extract_colors, frame, on_done=lambda colors: self._on_colors(frame, colors))

    def accent_color(self) -> str | None:
        """The color that would be applied (after "Make vivid", if on)."""
        c = self._picked()
        return vivid(c) if c and self.vivid_box.isChecked() else c

    def apply_with_wallpaper(self) -> bool:
        return self.with_wallpaper_box.isChecked() and bool(self.accent_color())

    def refresh(self):
        """Re-read the current system accent (e.g. after applying)."""
        self._update_selected()

    # ---------- internals
    def _picked(self) -> str | None:
        i = self.swatch_group.checkedId()
        return self.colors[i]["hex"] if 0 <= i < len(self.colors) else None

    def _on_colors(self, frame: Path, colors: list[dict[str, Any]] | None):
        if frame != self.frame:
            return
        previous = self._picked()
        for b in self.swatch_group.buttons():
            self.swatch_group.removeButton(b)
            b.deleteLater()
        while self.swatch_row.count():
            self.swatch_row.takeAt(0)

        self.colors = colors or []
        if not self.colors:
            self.status.setText("Could not read colors from this frame.")
            self.status.show()
            self._update_selected()
            return
        self.status.hide()

        best = max(range(len(self.colors)), key=lambda i: self.colors[i]["score"])
        for i, c in enumerate(self.colors):
            b = QPushButton("★" if i == best else "")
            b.setCheckable(True)
            b.setFixedSize(40, 40)
            light = QColor(c["hex"]).lightness() > 150
            b.setStyleSheet(SWATCH_STYLE.format(bg=c["hex"], fg="#000" if light else "#fff"))
            tip = f"{c['hex']}  ·  {c['share'] * 100:.0f}% of the frame"
            b.setToolTip(tip + ("\n★ Best suggestion for an accent color" if i == best else ""))
            self.swatch_group.addButton(b, i)
            self.swatch_row.addWidget(b)
        self.swatch_row.addStretch(1)

        # Keep the user's pick if the same color is still there, else suggest the best
        keep = next((i for i, c in enumerate(self.colors) if c["hex"] == previous), best)
        self.swatch_group.button(keep).setChecked(True)
        self._update_selected()

    def _update_selected(self, *_):
        c = self.accent_color()
        self.set_now_btn.setEnabled(bool(c))
        if c:
            self.swatch.setStyleSheet(
                f"background: {c}; border-radius: 16px; border: 1px solid rgba(127,127,127,.5);")
            text = f"<b>Selected accent:</b> {c}"
            cur = current_accent()
            if cur:
                text += "<br>" + hint_html(f"Current: {dot(cur)} {cur}")
            self.label.setText(text)
        else:
            self.swatch.setStyleSheet("")
            self.label.setText("")
        self.changed.emit()

    def _set_now(self):
        c = self.accent_color()
        if not c:
            return
        ok, output = set_accent(c)
        self._update_selected()
        self.message.emit(f"Accent color set to {c}" if ok else
                          f"Could not set the accent color: {output}", ok)
