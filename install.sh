#!/usr/bin/env bash
# Install (or remove with --uninstall) Video Wallpaper Manager for the current user.
# The commands are symlinked, so a `git pull` in this folder updates them.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
NAME=video-wallpaper-manager
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
DESKTOP="$APPS/$NAME.desktop"
# Names used before the app was renamed; removed so no stale launcher is left behind
OLD=("$BIN/video-wallpaper-gui" "$APPS/video-wallpaper.desktop"
     "$BIN/kde-video-wallpaper-manager" "$APPS/kde-video-wallpaper-manager.desktop"
     "$ICONS/kde-video-wallpaper-manager.svg")

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "$BIN/set-video-wallpaper" "$BIN/$NAME" "$DESKTOP" "$ICONS/$NAME.svg" "${OLD[@]}"
  echo "Uninstalled."
  exit 0
fi

missing=()
for cmd in ffmpeg ffprobe python3 kwriteconfig6 qdbus6 plasma-apply-colorscheme pkexec; do
  command -v "$cmd" >/dev/null || missing+=("$cmd")
done
python3 -c 'import PySide6, PIL' 2>/dev/null || missing+=("PySide6/Pillow (python modules)")
[[ -d "$HOME/.local/share/plasma/wallpapers/luisbocanegra.smart.video.wallpaper.reborn" ||
   -d /usr/share/plasma/wallpapers/luisbocanegra.smart.video.wallpaper.reborn ]] ||
  missing+=("Smart Video Wallpaper Reborn (Plasma wallpaper plugin)")
if [[ ${#missing[@]} -gt 0 ]]; then
  echo "Warning, missing dependencies:"; printf '  - %s\n' "${missing[@]}"
fi

mkdir -p "$BIN" "$APPS" "$ICONS"
ln -sfn "$REPO/bin/set-video-wallpaper" "$BIN/set-video-wallpaper"
rm -f "${OLD[@]}"
ln -sfn "$REPO/bin/$NAME" "$BIN/$NAME"
ln -sfn "$REPO/icons/$NAME.svg" "$ICONS/$NAME.svg"
# Icon by full path: looked up by name, KDE shortens it at each dash inside the
# current icon theme first, so themes with a "kde" icon (Papirus) show that instead
sed -e "s|^Exec=.*|Exec=$BIN/$NAME|" -e "s|^Icon=.*|Icon=$ICONS/$NAME.svg|" \
  "$REPO/$NAME.desktop" > "$DESKTOP"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
# Make Plasma notice the new launcher entry and icon without logging out
touch "${ICONS%/scalable/apps}"
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true

echo "Installed. Run '$NAME' or find \"Video Wallpaper Manager\" in the app launcher."
