#!/usr/bin/env python3
"""Build Veme, a Material 3 dark theme for GNOME Shell and GTK."""
import base64
import os
from pathlib import Path
import re
import shutil

from gi.repository import Gio

TEMPLATE_DIR = Path(__file__).resolve().parent / "theme"
GRESOURCE_PATH = "/usr/share/gnome-shell/gnome-shell-theme.gresource"
RESOURCE_PREFIX = "/org/gnome/shell/theme"
THEME_NAME = "Veme"
THEME_DIR = os.path.expanduser(f"~/.local/share/themes/{THEME_NAME}")
SHELL_DIR = os.path.join(THEME_DIR, "gnome-shell")
GTK4_DIR = os.path.join(THEME_DIR, "gtk-4.0")
GTK3_DIR = os.path.join(THEME_DIR, "gtk-3.0")

# Map GNOME's stock surfaces to a low-luminance Aqua Splash tonal palette.
HEX_MAP = {
    "#222226": "#0b0f0f",
    "#2e2e33": "#171e1e",
    "#333333": "#192121",
    "#36363a": "#1d2727",
    "#38383b": "#202a2a",
    "#39393d": "#212b2b",
    "#3a3a3e": "#222c2c",
    "#3d3d42": "#131a1b",
    "#404045": "#232e2e",
    "#414144": "#252f2f",
    "#414146": "#252f2f",
    "#424247": "#263131",
    "#44444c": "#273333",
    "#45454a": "#182121",
    "#46464e": "#293434",
    "#47474c": "#293434",
    "#48484c": "#2b3636",
    "#4a4a4f": "#2d3838",
    "#4a4a50": "#2d3838",
    "#4b4b51": "#2e3939",
    "#4d4d4d": "#2f3b3b",
    "#4f4f54": "#323e3f",
    "#525256": "#364242",
    "#54545a": "#1d2727",
    "#56565c": "#374445",
    "#5b5b62": "#2f3b3b",
    "#606067": "#3b4849",
    "#727275": "#5f7677",
    "#868689": "#87999a",
    "#9b9b9d": "#a8bbbc",
    "#b2b2b4": "#c3d4d5",
    "#fafafb": "#e7f2f2",
}

RGBA_MAP = [
    (r"rgba\(\s*56\s*,\s*56\s*,\s*59\s*,", "rgba(32, 42, 42,"),
    (r"rgba\(\s*54\s*,\s*54\s*,\s*58\s*,", "rgba(29, 39, 39,"),
    (r"rgba\(\s*46\s*,\s*46\s*,\s*51\s*,", "rgba(23, 30, 30,"),
    (r"rgba\(\s*34\s*,\s*34\s*,\s*38\s*,", "rgba(11, 15, 15,"),
    (r"rgba\(\s*63\s*,\s*63\s*,\s*70\s*,", "rgba(29, 39, 39,"),
    (r"rgba\(\s*80\s*,\s*80\s*,\s*89\s*,", "rgba(40, 52, 53,"),
    (r"rgba\(\s*94\s*,\s*94\s*,\s*105\s*,", "rgba(50, 62, 63,"),
    (r"rgba\(\s*155\s*,\s*155\s*,\s*157\s*,", "rgba(168, 187, 188,"),
]

SHELL_OVERRIDES = (TEMPLATE_DIR / "shell_overrides.css").read_text(encoding="utf-8")


CONTROLS = (
    ("close", "#ff5f57", "#ff817b", "M4.5 4.5l5 5m0-5l-5 5"),
    ("minimize", "#ff9f0a", "#ffb642", "M4 7h6"),
    ("maximize", "#28c840", "#53db68", "M4.5 4.5h5v5h-5z"),
)


def control_svg(path: str) -> str:
    """Draw a symbol at twice its display size so it stays sharp on HiDPI."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 14 14">'
            f'<path d="{path}" fill="none" stroke="#271d22" stroke-width="1.4" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def window_controls(gtk4: bool) -> str:
    """Keep the same light and glyph geometry on GTK 3 and GTK 4."""
    rules = []
    for action, normal, hover, path in CONTROLS:
        # GTK 4 reads this file through symlinks, so inline the image there.
        # GTK 3 draws nothing for inline images and needs a file instead.
        icon = f"{action}.svg"
        if gtk4:
            icon = "data:image/svg+xml;base64," + base64.b64encode(control_svg(path).encode()).decode()
            selectors = (f"windowcontrols > button.{action} > image",
                         f"headerbar.default-decoration windowcontrols > button.{action} > image")
            hover_selectors = (f"windowcontrols > button.{action}:hover > image",
                               f"windowcontrols > button.{action}:focus-visible > image",
                               f"headerbar.default-decoration windowcontrols > button.{action}:hover > image",
                               f"headerbar.default-decoration windowcontrols > button.{action}:focus-visible > image")
        else:
            selectors = (f"headerbar button.titlebutton.{action}",
                         f".titlebar button.titlebutton.{action}")
            hover_selectors = (f"headerbar button.titlebutton.{action}:hover",
                               f".titlebar button.titlebutton.{action}:hover")
        rules.append(f"""
{",\n".join(selectors)} {{
  background-image: radial-gradient(circle, {normal} 5.75px, transparent 6.75px);
}}

{",\n".join(hover_selectors)} {{
  color: transparent;
  background-color: transparent;
  background-image: url("{icon}"),
                    radial-gradient(circle, {hover} 5.75px, transparent 6.75px);
  background-repeat: no-repeat;
  background-position: center;
  background-size: 14px 14px;
}}
""")
    return "".join(rules)


GTK4_CSS = (TEMPLATE_DIR / "gtk4.css").read_text(encoding="utf-8").replace(
    "{{WINDOW_CONTROLS}}", window_controls(gtk4=True)
)
GTK4_BASE_CSS = (TEMPLATE_DIR / "gtk4_base.css").read_text(encoding="utf-8")
GTK3_CSS = (TEMPLATE_DIR / "gtk3.css").read_text(encoding="utf-8").replace(
    "{{WINDOW_CONTROLS}}", window_controls(gtk4=False)
)


def main() -> None:
    for d in (SHELL_DIR, GTK4_DIR, GTK3_DIR):
        os.makedirs(d, exist_ok=True)

    res = Gio.Resource.load(GRESOURCE_PATH)
    raw_css = res.lookup_data(f"{RESOURCE_PREFIX}/gnome-shell-dark.css", 0).get_data().decode("utf-8")

    hex_pattern = re.compile("|".join(re.escape(k) for k in HEX_MAP), re.IGNORECASE)
    css = hex_pattern.sub(lambda m: HEX_MAP[m.group(0).lower()], raw_css)

    for pat, repl in RGBA_MAP:
        css = re.sub(pat, repl, css)

    css = css.rstrip() + "\n" + SHELL_OVERRIDES

    if css.count("{") != css.count("}"):
        raise ValueError("Unbalanced Shell CSS braces")
    with open(os.path.join(SHELL_DIR, "gnome-shell.css"), "w", encoding="utf-8") as f:
        f.write(css)

    dark_link = os.path.join(SHELL_DIR, "gnome-shell-dark.css")
    if os.path.lexists(dark_link):
        os.unlink(dark_link)
    os.symlink("gnome-shell.css", dark_link)

    for asset in ("calendar-today.svg", "calendar-today-light.svg", "gnome-shell-start.svg", "workspace-placeholder.svg"):
        try:
            data = res.lookup_data(f"{RESOURCE_PREFIX}/{asset}", 0).get_data()
            with open(os.path.join(SHELL_DIR, asset), "wb") as f:
                f.write(data)
        except Exception as e:
            print(f"Warning: skipped {asset}: {e}")

    with open(os.path.join(GTK4_DIR, "gtk.css"), "w", encoding="utf-8") as f:
        f.write(GTK4_CSS)
    gtk4_dark = os.path.join(GTK4_DIR, "gtk-dark.css")
    if os.path.lexists(gtk4_dark):
        os.unlink(gtk4_dark)
    os.symlink("gtk.css", gtk4_dark)

    with open(os.path.join(GTK3_DIR, "gtk.css"), "w", encoding="utf-8") as f:
        f.write(GTK3_CSS)
    gtk3_dark = os.path.join(GTK3_DIR, "gtk-dark.css")
    if os.path.lexists(gtk3_dark):
        os.unlink(gtk3_dark)
    os.symlink("gtk.css", gtk3_dark)

    for action, _, _, path in CONTROLS:
        with open(os.path.join(GTK3_DIR, f"{action}.svg"), "w", encoding="utf-8") as f:
            f.write(control_svg(path))

    # Apps without libadwaita load the selected theme instead of GTK's default,
    # so it must import the default. GTK prefers this folder over gtk-4.0, which
    # is also linked as the user stylesheet and must not reset libadwaita.
    base_dir = os.path.join(THEME_DIR, "gtk-4.2")
    os.makedirs(base_dir, exist_ok=True)
    for name in ("gtk.css", "gtk-dark.css"):
        with open(os.path.join(base_dir, name), "w", encoding="utf-8") as f:
            f.write(GTK4_BASE_CSS)

    index_theme = f"""[Desktop Entry]
Type=X-GNOME-Metatheme
Name={THEME_NAME}
Comment=Veme is a Material 3 inspired dark theme with Aqua Splash accents and traffic-light window controls.
Encoding=UTF-8

[X-GNOME-Metatheme]
Name={THEME_NAME}
GtkTheme={THEME_NAME}
MetacityTheme={THEME_NAME}
IconTheme=Adwaita
CursorTheme=Adwaita
"""
    with open(os.path.join(THEME_DIR, "index.theme"), "w", encoding="utf-8") as f:
        f.write(index_theme)

    # Symlink ~/.themes/Veme -> ~/.local/share/themes/Veme for legacy tools & Tweaks
    themes_root = os.path.expanduser("~/.themes")
    os.makedirs(themes_root, exist_ok=True)
    legacy_link = os.path.join(themes_root, THEME_NAME)
    if os.path.lexists(legacy_link):
        os.unlink(legacy_link)
    os.symlink(THEME_DIR, legacy_link)

    print(f"Built complete {THEME_NAME} theme (Shell + GTK4/libadwaita + GTK3) at {THEME_DIR}")


if __name__ == "__main__":
    main()
