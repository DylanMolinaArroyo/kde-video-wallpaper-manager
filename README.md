# KDE Video Wallpaper

Set one video as your wallpaper everywhere on KDE Plasma 6, in one click:

- **Desktop** and **lock screen**: the video itself, through the
  [Smart Video Wallpaper Reborn](https://github.com/luisbocanegra/plasma-smart-video-wallpaper-reborn) plugin.
- **Login screen (SDDM)**: a still frame of the video, at a moment you choose.
- **Accent color** (optional): picked from the main colors of that same frame.

Comes as a graphical app (`video-wallpaper-gui`) and a command-line script
(`set-video-wallpaper`) that the app uses underneath.

## Requirements

- KDE Plasma 6 with SDDM
- [Smart Video Wallpaper Reborn](https://github.com/luisbocanegra/plasma-smart-video-wallpaper-reborn)
- `ffmpeg`, `python3`, PySide6 and Pillow

On Arch-based systems:

```bash
sudo pacman -S ffmpeg pyside6 python-pillow
```

## Install

```bash
git clone git@github.com:DylanMolinaArroyo/kde-video-wallpaper.git
cd kde-video-wallpaper
./install.sh
```

This symlinks both commands into `~/.local/bin` and adds **Video Wallpaper** to the
app launcher. Because they are symlinks, `git pull` updates the installed version.
Remove it with `./install.sh --uninstall`.

## The app

Run `video-wallpaper-gui` or open **Video Wallpaper** from the launcher.

1. Pick a video from the thumbnail grid (`~/Videos/Wallpapers` by default,
   or **Change folder…**).
2. Move the slider to choose the frame shown on the login screen.
3. Click one of the frame's main colors to use as the accent color. The ★ marks
   the best suggestion; **Make vivid** brightens colors taken from dark videos.
4. Click **Apply wallpaper**. Setting the login screen asks for your password once.

**Set accent now** changes only the accent color.

## The script

```text
set-video-wallpaper [-t SECONDS] [-a COLOR] [--no-login] [VIDEO]

  VIDEO       a path, or a file name inside the wallpaper folder.
              Omit it to choose from a numbered list.
  -t SECONDS  moment of the video used for the login screen (default 2)
  -a COLOR    also set the system accent color, e.g. '#c75d28'
  --no-login  skip the login screen (no admin password needed)
```

Environment variables:

| Variable         | Default                                  |
| ---------------- | ---------------------------------------- |
| `WALLPAPER_DIR`  | your Videos folder + `/Wallpapers`       |
| `SDDM_THEME_DIR` | folder of the active SDDM theme          |
| `SUDO`           | `sudo` (the app uses `pkexec`)           |

## What it changes

- `~/.config/plasma-org.kde.plasma.desktop-appletsrc`: desktop wallpaper, through Plasma's scripting API
- `~/.config/kscreenlockerrc`: lock screen wallpaper
- `/usr/share/wallpapers/sddm-login-background.jpg`: the extracted frame
- `theme.conf.user` of the active SDDM theme: only the `type` and `background` keys
- `~/.config/kdeglobals`: accent color, through `plasma-apply-colorscheme`

Whichever video you apply becomes the only one in the desktop and lock screen
playlists.

The login screen step works with themes that read `background` from
`theme.conf.user`, like Breeze. Themes that use other settings may ignore it.

## License

MIT, see [LICENSE](LICENSE).
