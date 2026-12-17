#!/usr/bin/env bash
# Install (or remove with --uninstall) KDE Video Wallpaper Manager for the current user.
# The commands are symlinked, so a `git pull` in this folder updates them.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
NAME=kde-video-wallpaper-manager
DESKTOP="$APPS/$NAME.desktop"
# Names used before the app was renamed; removed so no stale launcher is left behind
OLD=("$BIN/video-wallpaper-gui" "$APPS/video-wallpaper.desktop")

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "$BIN/set-video-wallpaper" "$BIN/$NAME" "$DESKTOP" "${OLD[@]}"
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

mkdir -p "$BIN" "$APPS"
ln -sfn "$REPO/bin/set-video-wallpaper" "$BIN/set-video-wallpaper"
rm -f "${OLD[@]}"
ln -sfn "$REPO/bin/$NAME" "$BIN/$NAME"
sed "s|^Exec=.*|Exec=$BIN/$NAME|" "$REPO/$NAME.desktop" > "$DESKTOP"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true

echo "Installed. Run '$NAME' or find \"KDE Video Wallpaper Manager\" in the app launcher."
