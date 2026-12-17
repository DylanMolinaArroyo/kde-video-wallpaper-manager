"""Section 4: summary of what will change, the Apply button and its output."""

import os

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QPushButton

from ..config import SCRIPT
from ..media import fmt_time
from .widgets import Card, bold_font, dot, hint_html

APPLY_TEXT = "Apply wallpaper"


class ApplyPanel(Card):
    requested = Signal()        # Apply clicked
    finished = Signal(bool)     # script finished: ok?

    def __init__(self, parent=None):
        super().__init__("Apply", parent=parent)
        self.proc: QProcess | None = None

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)

        self.button = QPushButton(APPLY_TEXT)
        self.button.setEnabled(False)
        self.button.setMinimumSize(210, 44)
        self.button.setFont(bold_font(self.button))
        self.button.setStyleSheet(
            "QPushButton:enabled { background: palette(highlight); color: palette(highlighted-text);"
            " border: none; border-radius: 8px; padding: 0 18px; }"
            "QPushButton:enabled:hover { background: palette(link); }")
        self.button.clicked.connect(self.requested)

        self.log_btn = QPushButton(QIcon.fromTheme("view-list-text"), "Show details")
        self.log_btn.setCheckable(True)
        self.log_btn.setFlat(True)
        self.log_btn.toggled.connect(self._toggle_log)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.setMaximumBlockCount(500)
        self.log.setPlaceholderText("Messages from the last apply appear here.")
        self.log.setMaximumHeight(140)
        self.log.hide()

        row = QHBoxLayout()
        row.addWidget(self.log_btn)
        row.addStretch(1)
        row.addWidget(self.button)
        self.body.addWidget(self.summary)
        self.body.addLayout(row)
        self.body.addWidget(self.log)
        self.set_summary(None)

    # ---------- summary
    def set_summary(self, video_name: str | None, login_time: float | None = None,
                    accent: str | None = None):
        """login_time / accent of None mean that part will not be changed."""
        self.button.setEnabled(video_name is not None and not self.running())
        if video_name is None:
            self.summary.setText(hint_html("Select a video to see what will change."))
            return
        rows = [("✔", f"<b>Desktop</b> and <b>lock screen</b>: play “{video_name}”")]
        rows.append(("✔", f"<b>Login screen</b>: still frame at {fmt_time(login_time)}")
                    if login_time is not None else ("✘", "<b>Login screen</b>: not changed"))
        rows.append(("✔", f"<b>Accent color</b>: {dot(accent)} {accent}")
                    if accent else ("✘", "<b>Accent color</b>: not changed"))
        self.summary.setText("When you click Apply:<br>" + "<br>".join(
            f"&nbsp;&nbsp;{mark}&nbsp; {text}" for mark, text in rows))

    # ---------- running the script
    def running(self) -> bool:
        return self.proc is not None and self.proc.state() != QProcess.ProcessState.NotRunning

    def run(self, args: list[str]) -> bool:
        """Start set-video-wallpaper with these arguments. False if it can't start."""
        if self.running():
            return False
        if not os.access(SCRIPT, os.X_OK):
            self.add_log(f"Script not found or not executable: {SCRIPT}")
            self.log_btn.setChecked(True)
            return False
        self.log.clear()
        self.button.setEnabled(False)
        self.button.setText("Applying…")
        self.proc = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("SUDO", "pkexec")  # graphical password prompt for the login screen step
        self.proc.setProcessEnvironment(env)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(
            self._read_output)
        self.proc.finished.connect(self._on_finished)
        self.proc.start(SCRIPT, args)
        return True

    def _read_output(self):
        if self.proc is not None:
            self.add_log(bytes(self.proc.readAllStandardOutput().data()).decode(errors="replace"))

    def add_log(self, text: str):
        self.log.appendPlainText(text.rstrip())

    def _on_finished(self, code, _status):
        self.button.setEnabled(True)
        self.button.setText(APPLY_TEXT)
        if code != 0:
            self.log_btn.setChecked(True)
        self.finished.emit(code == 0)

    def _toggle_log(self, on: bool):
        self.log.setVisible(on)
        self.log_btn.setText("Hide details" if on else "Show details")
