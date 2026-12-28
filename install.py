#!/usr/bin/env python3
"""Install Veme per user. No root privileges required."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import build_veme
from gi.repository import Gio

ROOT = Path(__file__).resolve().parent
UUID = json.loads((ROOT / "metadata.json").read_text())["uuid"]
EXTENSION = Path.home() / ".local/share/gnome-shell/extensions" / UUID
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
GTK_DIR = CONFIG / "gtk-4.0"
MODULES = Path.home() / ".local/lib/veme/gio-modules"
ICON_HELPER = Path.home() / ".local/lib/veme/build_icons.py"
QT_PLUGINS = Path.home() / ".local/lib/veme/qt6-plugins"
ENVIRONMENT = CONFIG / "environment.d/60-veme.conf"


def install_icon_watcher():
    ICON_HELPER.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / ICON_HELPER.name, ICON_HELPER)
    units = CONFIG / "systemd/user"
    units.mkdir(parents=True, exist_ok=True)
    for unit in ("veme-icons.path", "veme-icons.service"):
        shutil.copyfile(ROOT / unit, units / unit)
    if not shutil.which("systemctl"):
        print("Automatic icon updates require a systemd user session.")
        return
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now",
                    "veme-icons.path", "veme-icons.service"], check=True)


def install_pointer():
    """Build the GIO module that gives GTK buttons a hand cursor."""
    if not shutil.which("cc") or not shutil.which("pkg-config"):
        print("Skipped hand cursors in GTK apps: install a C compiler and pkg-config.")
        return False
    flags = subprocess.run(["pkg-config", "--cflags", "--libs", "gio-2.0"],
                           check=True, capture_output=True, text=True).stdout.split()
    MODULES.mkdir(parents=True, exist_ok=True)
    # Replace the file in one step because running apps have the old one mapped.
    built = MODULES / "libvemepointer.so.new"
    subprocess.run(["cc", "-O2", "-shared", "-fPIC", str(ROOT / "pointer.c"), "-o", str(built), *flags],
                   check=True)
    built.replace(MODULES / "libvemepointer.so")
    return True


def install_qt_decoration():
    """Build the Qt 6 Wayland decoration plugin for traffic-light controls."""
    cxx = shutil.which("g++") or shutil.which("c++")
    moc = shutil.which("moc", path="/usr/lib/qt6:/usr/lib64/qt6:/usr/libexec/qt6") or shutil.which("moc")
    if not cxx or not moc or not shutil.which("pkg-config"):
        print("Skipped Qt 6 traffic lights: install g++, moc (qt6-base) and pkg-config.")
        return False
    probe = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6WaylandClient", "Qt6DBus"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        print("Skipped Qt 6 traffic lights: install Qt6WaylandClient and Qt6DBus development files.")
        return False
    ver = subprocess.run(["pkg-config", "--modversion", "Qt6WaylandClient"],
                         check=True, capture_output=True, text=True).stdout.strip()
    core_ver = subprocess.run(["pkg-config", "--modversion", "Qt6Core"],
                              check=True, capture_output=True, text=True).stdout.strip()
    gui_ver = subprocess.run(["pkg-config", "--modversion", "Qt6Gui"],
                             check=True, capture_output=True, text=True).stdout.strip()
    includedir = subprocess.run(["pkg-config", "--variable=includedir", "Qt6WaylandClient"],
                                check=True, capture_output=True, text=True).stdout.strip()
    private_dirs = [
        Path(includedir) / "QtWaylandClient" / ver,
        Path(includedir) / "QtWaylandClient" / ver / "QtWaylandClient",
        Path(includedir) / "QtWaylandGlobal" / ver,
        Path(includedir) / "QtWaylandGlobal" / ver / "QtWaylandGlobal",
        Path(includedir) / "QtGui" / gui_ver,
        Path(includedir) / "QtGui" / gui_ver / "QtGui",
        Path(includedir) / "QtCore" / core_ver,
        Path(includedir) / "QtCore" / core_ver / "QtCore",
    ]
    if not (private_dirs[0] / "QtWaylandClient/private/qwaylandabstractdecoration_p.h").exists():
        print("Skipped Qt 6 traffic lights: QtWaylandClient private headers not found.")
        return False
    flags = probe.stdout.split()
    inc_flags = [f"-I{d}" for d in private_dirs if d.exists()]
    plugin_dir = QT_PLUGINS / "wayland-decoration-client"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        moc_out = Path(tmp) / "qt_decoration.moc"
        subprocess.run([moc, str(ROOT / "qt_decoration.cpp"), "-I", str(ROOT),
                        *inc_flags, "-o", str(moc_out)], check=True)
        # Replace atomically because running Qt apps have the old plugin mapped.
        built = plugin_dir / "libveme.so.new"
        subprocess.run([cxx, "-O2", "-std=c++17", "-shared", "-fPIC",
                        f"-I{tmp}", f"-I{ROOT}", *inc_flags,
                        str(ROOT / "qt_decoration.cpp"), "-o", str(built), *flags],
                       check=True)
        built.replace(plugin_dir / "libveme.so")
    return True


def write_environment(has_pointer, has_qt):
    """Write session environment variables for installed Veme toolkit helpers."""
    lines = []
    if has_pointer:
        lines.append(f"GIO_EXTRA_MODULES={MODULES}${{GIO_EXTRA_MODULES:+:$GIO_EXTRA_MODULES}}")
    if has_qt:
        lines.append(f"QT_PLUGIN_PATH={QT_PLUGINS}${{QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}}")
        lines.append("QT_WAYLAND_DECORATION=veme")
    if lines:
        ENVIRONMENT.parent.mkdir(parents=True, exist_ok=True)
        ENVIRONMENT.write_text("\n".join(lines) + "\n")


EXTENSION_FILES = (
    "metadata.json",
    "extension.js",
    "appearance.js",
    "display.js",
    "cursor.js",
    "panel.js",
    "indicatorMirror.js",
    "workspaceIndicators.js",
    "extraPanels.js",
    "overview.js",
    "folders.js",
    "switcher.js",
    "notifications.js",
    "media.js",
    "dock.js",
    "lamp.js",
    "prefs.js",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--icons", action="store_true", help="Install the icon styles and select Aqua unless one is active")
    parser.add_argument("--gtk", action="store_true", help="Select Veme for GTK 3 and link GTK 4 styles")
    parser.add_argument("--stage-only", action="store_true", help="Install files without changing desktop settings")
    args = parser.parse_args()
    if os.geteuid() == 0:
        sys.exit("Run as your normal desktop user.")
    links = {GTK_DIR / name: Path(build_veme.GTK4_DIR) / name
             for name in ("gtk.css", "gtk-dark.css")}
    if args.gtk and not args.stage_only:
        for path, target in links.items():
            if os.path.lexists(path) and not (path.is_symlink() and path.resolve() == target.resolve()):
                sys.exit(f"Preserving existing stylesheet at {path}. Back it up or omit --gtk.")

    # Keep the icons complete on upgrades too: newer versions add styles and dock controls.
    icons = Path.home() / ".local/share/icons"
    upgrade = not args.stage_only and any((icons / name / "index.theme").exists()
                                          for name in ("Veme-Dark", "Veme-Aqua"))
    if args.icons or upgrade:
        import build_icons
        for style in build_icons.STYLES:
            build_icons.build(style, missing_only=not args.icons)
    build_veme.main()
    schemas = EXTENSION / "schemas"
    schemas.mkdir(parents=True, exist_ok=True)
    for schema in (ROOT / "schemas").glob("*.gschema.xml"):
        shutil.copyfile(schema, schemas / schema.name)
    subprocess.run(["glib-compile-schemas", "--strict", str(schemas)], check=True)
    for name in EXTENSION_FILES:
        shutil.copyfile(ROOT / name, EXTENSION / name)
    print(f"Installed {UUID} in {EXTENSION}")
    if args.stage_only:
        return

    interface = Gio.Settings.new("org.gnome.desktop.interface")
    if args.icons:
        install_icon_watcher()
        if interface.get_string("icon-theme") not in build_icons.STYLES:
            interface.set_string("icon-theme", build_icons.NAME)
    elif upgrade and ICON_HELPER.exists():
        shutil.copyfile(ROOT / "build_icons.py", ICON_HELPER)
    interface.set_string("font-name", "Adwaita Sans 11")
    if args.gtk:
        has_pointer = install_pointer()
        has_qt = install_qt_decoration()
        write_environment(has_pointer, has_qt)
        GTK_DIR.mkdir(parents=True, exist_ok=True)
        for path, target in links.items():
            if not path.is_symlink():
                path.symlink_to(target)
        # Start dark, then keep whichever style is in use on later installs.
        if interface.get_string("gtk-theme") not in (build_veme.THEME_NAME, build_veme.LIGHT_NAME):
            interface.set_string("gtk-theme", build_veme.THEME_NAME)
            interface.set_string("color-scheme", "prefer-dark")
        wm = Gio.Settings.new("org.gnome.desktop.wm.preferences")
        wm.set_string("button-layout", "appmenu:close,minimize,maximize")
        wm.set_string("titlebar-font", "Adwaita Sans Bold 11")

    shell = Gio.Settings.new("org.gnome.shell")
    enabled = shell.get_strv("enabled-extensions")
    disabled = shell.get_strv("disabled-extensions")
    if UUID in disabled:
        shell.set_strv("disabled-extensions", [item for item in disabled if item != UUID])
    if UUID not in enabled:
        shell.set_strv("enabled-extensions", enabled + [UUID])
    Gio.Settings.sync()
    print("Log out of GNOME and back in to load Veme.")


if __name__ == "__main__":
    main()
