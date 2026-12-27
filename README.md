# Veme

A Material 3–inspired dark theme and extension for GNOME Shell 51. Veme pairs Aqua Splash (`#85CED1`) accents, dark aqua-tinted surfaces and Cantarell with a floating dock, compact notifications and optional GTK window controls.

## Features

- The dock reveals at the bottom of the primary display. Show Apps comes first and Trash is optional.
- Icons magnify continuously with pointer distance and rise above window previews. No hover tiles or tooltip bubbles.
- Clicking the focused app minimizes it. Windows pour into their dock icons with a macOS-style lamp effect and rise back out when restored.
- Banners fade down at the top right with adjustable spacing, duration and title visibility.
- App icons, Shell buttons and buttons in GTK 3 and GTK 4 apps use hand cursors.
- The GTK theme adds red, orange and green controls on the right. Hovering lightens a control and shows its ×, − or □ symbol. With `--gtk`, Veme also builds a Qt 6 Wayland decoration plugin so Qt apps such as Stacer match. Apps that draw their own controls may look different.

## Install

Use GNOME Shell 51 with Python 3, PyGObject, GLib tools, Cantarell and libadwaita. The test notification uses `notify-send`. Run as your desktop user.

```sh
git clone https://github.com/v4sj4n/Veme.git
cd Veme
python3 install.py --gtk
```

Log out and back in. Open **Extensions → Veme → Settings** to customize the dock, notifications and cursor.

The installer builds the Shell theme from your installed GNOME resources, selects Cantarell 11 and enables Veme. The `--gtk` option also selects dark mode, sets the right-side controls and links GTK 4 styles under your configuration directory. It stops if those links would replace existing styles. It also needs a C/C++ compiler and `pkg-config` to build `pointer.c` (a small GIO module that sets the hand cursor in GTK apps, since GTK CSS has no cursor property) and `qt_decoration.cpp` (a Qt 6 Wayland decoration plugin that brings traffic lights to Qt apps). They install under `~/.local/lib/veme` and `~/.config/environment.d/60-veme.conf` loads them at login. Apps that draw their own interface, such as Chromium, Electron and Flatpak apps, keep their own cursors. Omit `--gtk` to keep your app theme. Use `--stage-only` to install files without changing desktop settings.

Re-run the installer after pulling changes or upgrading GNOME Shell. Veme uses Shell internals and targets version 51. Disable conflicting Shell theme and dock extensions if needed.

## Disable

```sh
gnome-extensions disable veme@v4sj4n
```

If you enabled GTK styling, delete `~/.config/environment.d/60-veme.conf` and remove only the `gtk.css` and `gtk-dark.css` symlinks pointing to Veme in `~/.config/gtk-4.0`. Restore your preferred app theme, font and button layout in GNOME Tweaks, then reopen your apps.
