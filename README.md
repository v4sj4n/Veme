# Veme

A Material 3–inspired theme and extension for GNOME Shell 51, in dark and light. Veme pairs Aqua Splash (`#85CED1`) accents, aqua-tinted surfaces and Adwaita Sans with a floating dock, compact notifications and optional GTK window controls.

![Veme desktop with a pill-shaped top bar, a compact notification, Veme preferences, Calculator and the floating dock](docs/desktop.png)

| App grid | Quick Settings |
| --- | --- |
| [![GNOME app grid with dark Veme tiles and workspace previews](docs/apps.png)](docs/apps.png) | [![Quick Settings open above the Veme desktop](docs/quick.png)](docs/quick.png) |

| Light style | Light app grid |
| --- | --- |
| [![Veme's light style with a pale top bar, dock and windows](docs/light.png)](docs/light.png) | [![App grid with light tiles and dark teal glyphs](docs/light-apps.png)](docs/light-apps.png) |

The [Waves wallpaper](docs/waves.svg) is optional. Installing Veme keeps your current background.

## Features

- Light and dark styles follow GNOME's **Dark Style** switch in Quick Settings, or **Style** in Veme's settings. The top bar, dock, overview, menus and GTK apps change together. Open GTK 3 apps follow as well.
- The dock reveals at the bottom of your displays (Show on all displays is on by default for both the top bar and dock). Show Apps comes first and Trash last, both as plain glyphs without a tile. Trash changes between empty and filled as you move or restore files. Right-click it to open or empty it.
- With Show on all displays enabled, app folders and new Files windows open on the display under the pointer, and so do the calendar (Super+M) and quick settings (Super+S). Esc closes the app grid directly when no search or dialog is active.
- Icons magnify continuously with pointer distance and rise above window previews. No hover tiles or tooltip bubbles.
- Clicking the focused app minimizes it. Windows pour into their dock icons with a macOS-style lamp effect and rise back out when restored.
- Banners fade down at the top right with adjustable spacing, duration and title visibility.
- The media controls beside the calendar are a compact card with a rounded album cover and a highlighted play button.
- Optional icon styles add matching app tiles and flat aqua folders. See [App icons](#app-icons).
- App icons, Shell buttons and buttons in GTK 3 and GTK 4 apps use hand cursors.
- The GTK theme adds red, orange and green controls on the right. Hovering lightens a control and shows its ×, − or □ symbol. With `--gtk`, Veme also builds a Qt 6 Wayland decoration plugin so Qt apps such as Stacer match. Apps that draw their own controls may look different.

## Install

Use GNOME Shell 51 with Python 3, PyGObject, GLib tools, Adwaita Sans and libadwaita. The test notification uses `notify-send`. Run as your desktop user.

```sh
git clone https://github.com/v4sj4n/Veme.git
cd Veme
python3 install.py --gtk
```

Log out and back in. Open **Extensions → Veme → Settings** to customize the dock, notifications and cursor.

The installer builds the Shell theme from your installed GNOME resources, selects Adwaita Sans 11 and enables Veme. The `--gtk` option also selects the dark style on the first install, sets the right-side controls and links GTK 4 styles under your configuration directory. It stops if those links would replace existing styles. It also needs a C/C++ compiler and `pkg-config` to build `pointer.c` (a small GIO module that sets the hand cursor in GTK apps, since GTK CSS has no cursor property) and `qt_decoration.cpp` (a Qt 6 Wayland decoration plugin that brings traffic lights to Qt apps). They install under `~/.local/lib/veme` and `~/.config/environment.d/60-veme.conf` loads them at login. Apps that draw their own interface, such as Chromium, Electron and Flatpak apps, keep their own cursors. Omit `--gtk` to keep your app theme. Use `--stage-only` to install files without changing desktop settings.

Re-run the installer after pulling changes or upgrading GNOME Shell. Veme uses Shell internals and targets version 51. Disable conflicting Shell theme and dock extensions if needed.

## App icons

![Veme dock preview with Dark tiles above Aqua tiles, including Show Apps and Trash](docs/dock-styles.png)

Run `python3 install.py --icons` in your GNOME session to install the icon styles.
This requires Pillow and GTK 4 Python bindings. In **Extensions → Veme → Settings → Appearance**,
choose **Match the style** (dark tiles in the dark style, light tiles in the light one), **Aqua tiles**, or **Adwaita**. Changes apply across GNOME immediately.

DBeaver, Zen, Console, Maps, Music, Weather, OpenCode, Vim, Stacer, Tweaks, Tour, OpenJDK and Qt's tools have glyphs drawn for Veme in
`build_icons.py`. The DBeaver mark comes from [Simple Icons](https://simpleicons.org) (CC0).

The generator uses installed symbolic icons where available and adapts full-color
artwork for other apps. Folders in Files and other apps are Adwaita's, recolored
in flat aqua. It leaves original assets untouched. Adwaita supplies
unthemed icons. Launchers with absolute icon paths and apps that draw their own
icons can bypass the theme. With `--icons`, a systemd user path unit watches common desktop launcher directories,
including Flatpak exports. It generates missing tiles on changes and at login.
Run `python3 build_icons.py --sync` to check manually, or
`systemctl --user disable --now veme-icons.path veme-icons.service` to stop automatic updates. To switch back, run `gsettings set org.gnome.desktop.interface icon-theme Adwaita`.

## Disable

```sh
gnome-extensions disable veme@v4sj4n
```

If you enabled GTK styling, delete `~/.config/environment.d/60-veme.conf` and remove only the `gtk.css` and `gtk-dark.css` symlinks pointing to Veme in `~/.config/gtk-4.0`. The app themes are named `Veme` and `Veme-Light`. Restore your preferred app theme, font and button layout in GNOME Tweaks, then reopen your apps.

## Tests

Run `python3 -m unittest discover -s tests -v` in a graphical session with Pillow
and GTK 4 installed. Run `bash tests/shell.sh` on GNOME Shell 51 with Nautilus
or GNOME Settings installed to check dock texture sizes, monitor toggling and
extension teardown in a temporary two-monitor session.
