"""Paths and constants shared by the whole app."""

import os
import shutil
import subprocess
from pathlib import Path

APP_NAME = "KDE Video Wallpaper Manager"


def _videos_dir() -> Path:
    try:
        d = subprocess.run(["xdg-user-dir", "VIDEOS"], capture_output=True, check=False, text=True).stdout.strip()
    except OSError:
        d = ""
    return Path(d) if d and Path(d) != Path.home() else Path.home() / "Videos"


DEFAULT_DIR = Path(os.environ.get("WALLPAPER_DIR") or _videos_dir() / "Wallpapers")

# The CLI script that does the actual work: prefer the one in this checkout, then PATH
_repo_script = Path(__file__).resolve().parent.parent / "bin" / "set-video-wallpaper"
SCRIPT = str(_repo_script) if _repo_script.exists() else (
    shutil.which("set-video-wallpaper") or "set-video-wallpaper")

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "kde-video-wallpaper-manager"
VIDEO_EXT = {".mp4", ".webm", ".mkv", ".mov", ".avi"}

THUMB_W = 320       # thumbnail resolution (and largest display size)
MIN_THUMB_W = 180   # smallest display size before the grid drops a column
THUMB_TIME = 2.0    # moment of the video used for thumbnails (seconds)
PREVIEW_W = 960     # resolution of the login frame preview
