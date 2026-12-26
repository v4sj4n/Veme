#!/usr/bin/env python3
"""Install Veme per user. No root privileges required."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import build_veme
from gi.repository import Gio

ROOT = Path(__file__).resolve().parent
UUID = json.loads((ROOT / "metadata.json").read_text())["uuid"]
EXTENSION = Path.home() / ".local/share/gnome-shell/extensions" / UUID
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
GTK_DIR = CONFIG / "gtk-4.0"
MODULES = Path.home() / ".local/lib/veme/gio-modules"
ENVIRONMENT = CONFIG / "environment.d/60-veme.conf"


def install_pointer():
    """Build the GIO module that gives GTK buttons a hand cursor."""
    if not shutil.which("cc") or not shutil.which("pkg-config"):
        print("Skipped hand cursors in GTK apps: install a C compiler and pkg-config.")
        return
    flags = subprocess.run(["pkg-config", "--cflags", "--libs", "gio-2.0"],
                           check=True, capture_output=True, text=True).stdout.split()
    MODULES.mkdir(parents=True, exist_ok=True)
    # Replace the file in one step because running apps have the old one mapped.
    built = MODULES / "libvemepointer.so.new"
    subprocess.run(["cc", "-O2", "-shared", "-fPIC", str(ROOT / "pointer.c"), "-o", str(built), *flags],
                   check=True)
    built.replace(MODULES / "libvemepointer.so")
    ENVIRONMENT.parent.mkdir(parents=True, exist_ok=True)
    ENVIRONMENT.write_text(f"GIO_EXTRA_MODULES={MODULES}${{GIO_EXTRA_MODULES:+:$GIO_EXTRA_MODULES}}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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

    build_veme.main()
    schemas = EXTENSION / "schemas"
    schemas.mkdir(parents=True, exist_ok=True)
    for schema in (ROOT / "schemas").glob("*.gschema.xml"):
        shutil.copyfile(schema, schemas / schema.name)
    subprocess.run(["glib-compile-schemas", "--strict", str(schemas)], check=True)
    for name in ("metadata.json", "extension.js", "dock.js", "lamp.js", "prefs.js"):
        shutil.copyfile(ROOT / name, EXTENSION / name)
    print(f"Installed {UUID} in {EXTENSION}")
    if args.stage_only:
        return

    interface = Gio.Settings.new("org.gnome.desktop.interface")
    interface.set_string("font-name", "Cantarell 11")
    if args.gtk:
        install_pointer()
        GTK_DIR.mkdir(parents=True, exist_ok=True)
        for path, target in links.items():
            if not path.is_symlink():
                path.symlink_to(target)
        interface.set_string("gtk-theme", "Veme")
        interface.set_string("color-scheme", "prefer-dark")
        wm = Gio.Settings.new("org.gnome.desktop.wm.preferences")
        wm.set_string("button-layout", "appmenu:close,minimize,maximize")
        wm.set_string("titlebar-font", "Cantarell Bold 11")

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
