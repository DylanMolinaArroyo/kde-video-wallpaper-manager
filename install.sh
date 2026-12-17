#!/usr/bin/env bash
# Install (or remove with --uninstall) KDE Video Wallpaper for the current user.
# The commands are symlinked, so a `git pull` in this folder updates them.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DESKTOP="$APPS/video-wallpaper.desktop"

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "$BIN/set-video-wallpaper" "$BIN/video-wallpaper-gui" "$DESKTOP"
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
ln -sfn "$REPO/bin/video-wallpaper-gui" "$BIN/video-wallpaper-gui"
sed "s|^Exec=.*|Exec=$BIN/video-wallpaper-gui|" "$REPO/video-wallpaper.desktop" > "$DESKTOP"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true

echo "Installed. Run 'video-wallpaper-gui' or find \"Video Wallpaper\" in the app launcher."
