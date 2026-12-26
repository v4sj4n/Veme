# Veme

A Material 3–inspired dark theme and extension for GNOME Shell 51. Veme pairs violet surfaces and Cantarell with a floating dock, compact notifications and optional GTK window controls.

## Features

- The dock reveals at the bottom of the primary display. Show Apps comes first and Trash is optional.
- Icons magnify continuously with pointer distance and rise above window previews. No hover tiles or tooltip bubbles.
- Clicking the focused app minimizes it. GNOME animates windows toward their dock icons.
- Banners fade down at the top right with adjustable spacing, duration and title visibility.
- App icons and Shell buttons use hand cursors.
- The GTK theme adds red, orange and green controls on the right. Apps that draw their own controls may look different.

## Install

Use GNOME Shell 51 with Python 3, PyGObject, GLib tools, Cantarell and libadwaita. The test notification uses `notify-send`. Run as your desktop user.

```sh
git clone https://github.com/v4sj4n/Veme.git
cd Veme
python3 install.py --gtk
```

Log out and back in. Open **Extensions → Veme → Settings** to customize the dock, notifications and cursor.

The installer builds the Shell theme from your installed GNOME resources, selects Cantarell 11 and enables Veme. The `--gtk` option also selects dark mode, sets the right-side controls and links GTK 4 styles under your configuration directory. It stops if those links would replace existing styles. Omit `--gtk` to keep your app theme. Use `--stage-only` to install files without changing desktop settings.

Re-run the installer after pulling changes or upgrading GNOME Shell. Veme uses Shell internals and targets version 51. Disable conflicting Shell theme and dock extensions if needed.

## Disable

```sh
gnome-extensions disable veme@v4sj4n
```

If you enabled GTK styling, remove only the `gtk.css` and `gtk-dark.css` symlinks pointing to Veme in `~/.config/gtk-4.0`. Restore your preferred app theme, font and button layout in GNOME Tweaks, then reopen your apps.
