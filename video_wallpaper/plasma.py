"""Reading and changing KDE Plasma settings."""

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

CONFIG = Path.home() / ".config"


def current_video() -> str | None:
    """The video the desktop is playing now."""
    try:
        text = (CONFIG / "plasma-org.kde.plasma.desktop-appletsrc").read_text()
    except OSError:
        return None
    m = re.search(r"^LastVideo=file://(.+)$", text, re.MULTILINE)
    return unquote(m.group(1)) if m else None


def current_accent() -> str | None:
    """The system accent color as #rrggbb.

    Read from the accent setting (General/AccentColor); if there is none (the
    color scheme's own accent is in use), from the colors the scheme applies.
    """
    try:
        text = (CONFIG / "kdeglobals").read_text()
    except OSError:
        return None
    m = re.search(r"^AccentColor=(\d+),(\d+),(\d+)", text, re.MULTILINE)
    if not m:
        window = re.search(r"^\[Colors:Window\]$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
        m = window and re.search(r"^DecorationFocus=(\d+),(\d+),(\d+)", window.group(1), re.MULTILINE)
    return "#{:02x}{:02x}{:02x}".format(*(int(x) for x in m.groups())) if m else None


def set_accent(color: str) -> tuple[bool, str]:
    """Set the system accent color (#rrggbb). Returns (ok, command output).

    plasma-apply-colorscheme --accent-color only recolors the current scheme;
    it doesn't save the accent setting, so System Settings keeps the old one
    and Plasma reverts to it when the scheme is applied again. Save the
    setting first, the way System Settings does, then apply.
    """
    rgb = ",".join(str(int(color[i:i + 2], 16)) for i in (1, 3, 5))
    for key in ("AccentColor", "LastUsedCustomAccentColor"):
        subprocess.run(["kwriteconfig6", "--file", "kdeglobals", "--group", "General",
                        "--key", key, rgb], capture_output=True, check=False)
    r = subprocess.run(["plasma-apply-colorscheme", "--accent-color", color],
                       capture_output=True, check=False, text=True)
    notify_palette_changed()
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def notify_palette_changed():
    """Tell running apps to reload their colors.

    plasma-apply-colorscheme (Plasma 6.8) sends this signal ~7 ms *before* it
    saves the new colors, so apps reload the old ones and the change only shows
    up after a second apply. Sending it again once the file is saved fixes that.
    """
    subprocess.run(["dbus-send", "--session", "--type=signal", "/KGlobalSettings",
                    "org.kde.KGlobalSettings.notifyChange", "int32:0", "int32:0"],
                   capture_output=True, check=False)
