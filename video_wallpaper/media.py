"""Reading videos: frames (cached), duration and display names."""

import hashlib
import re
import subprocess
from pathlib import Path

from .config import CACHE


def cache_path(video: Path, t: float, width: int) -> Path:
    st = video.stat()
    key = f"{video}|{st.st_mtime_ns}|{t:.2f}|{width}".encode()
    return CACHE / (hashlib.sha1(key).hexdigest() + ".jpg")


def extract_frame(video: Path, t: float, width: int) -> Path | None:
    """The frame at `t` seconds, scaled to `width`, as a cached JPEG."""
    out = cache_path(video, t, width)
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.jpg")
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
         "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "3", str(tmp)],
        capture_output=True, check=False)
    if r.returncode != 0 or not tmp.exists():
        return None
    tmp.replace(out)
    return out


def duration_of(video: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(video)], capture_output=True, check=False, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def display_name(video: Path, max_len: int = 38) -> str:
    """A readable name: no resolution or site suffix, spaces instead of dashes."""
    name = re.sub(r"(-moewalls-com|\.\d+x\d+)$", "", video.stem).replace("-", " ")
    return name if len(name) <= max_len else name[:max_len - 2].rstrip() + "…"


def fmt_time(t: float, tenths: bool = True) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}" if tenths else f"{int(t // 60)}:{int(t % 60):02d}"
