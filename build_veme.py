#!/usr/bin/env python3
"""Build Veme, a Material 3 theme in dark and light for GNOME Shell and GTK."""
import base64
import os
from pathlib import Path
import re

from gi.repository import Gio

import light_palette

TEMPLATE_DIR = Path(__file__).resolve().parent / "theme"
GRESOURCE_PATH = "/usr/share/gnome-shell/gnome-shell-theme.gresource"
RESOURCE_PREFIX = "/org/gnome/shell/theme"
THEME_NAME = "Veme"
THEME_DIR = os.path.expanduser(f"~/.local/share/themes/{THEME_NAME}")
# GTK 3 can't tell light from dark, so light needs a theme name of its own.
LIGHT_NAME = f"{THEME_NAME}-Light"
LIGHT_DIR = os.path.expanduser(f"~/.local/share/themes/{LIGHT_NAME}")
SHELL_DIR = os.path.join(THEME_DIR, "gnome-shell")
GTK4_DIR = os.path.join(THEME_DIR, "gtk-4.0")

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


def template(name: str) -> str:
    return (TEMPLATE_DIR / name).read_text(encoding="utf-8")


def both_schemes(dark: str) -> str:
    """Add the light counterpart after a stylesheet's dark media block."""
    return dark + light_palette.veme(dark).replace("(prefers-color-scheme: dark)", "(prefers-color-scheme: light)")


def split_dark(css: str) -> tuple[str, str]:
    """Separate the dark media block from the rules shared by both schemes."""
    end = css.index("\n}\n") + 3
    return css[:end], css[end:]


_scheme, _shared = split_dark(template("gtk4.css"))
GTK4_CSS = both_schemes(_scheme) + _shared.replace("{{WINDOW_CONTROLS}}", window_controls(gtk4=True))
_imports, _base = template("gtk4_base.css").split("\n\n", 1)
GTK4_BASE_CSS = _imports + "\n\n" + both_schemes(
    "@media (prefers-color-scheme: dark) {\n" + _base.rstrip() + "\n}\n")
_gtk3 = template("gtk3.css")
GTK3_CSS = _gtk3.replace("{{WINDOW_CONTROLS}}", window_controls(gtk4=False))
GTK3_LIGHT_CSS = light_palette.veme(_gtk3).replace("gtk-contained-dark.css", "gtk-contained.css").replace(
    "{{WINDOW_CONTROLS}}", window_controls(gtk4=False))


def shell_css(raw_css: str) -> str:
    pattern = re.compile("|".join(re.escape(k) for k in HEX_MAP), re.IGNORECASE)
    css = pattern.sub(lambda m: HEX_MAP[m.group(0).lower()], raw_css)
    for pat, repl in RGBA_MAP:
        css = re.sub(pat, repl, css)
    return css.rstrip() + "\n" + SHELL_OVERRIDES


def shell_light_css(raw_css: str) -> str:
    return light_palette.stock(raw_css).rstrip() + "\n" + light_palette.veme(SHELL_OVERRIDES)


def write(directory: str, name: str, text: str) -> None:
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, name), "w", encoding="utf-8") as f:
        f.write(text)


def link(directory: str, name: str, target: str) -> None:
    path = os.path.join(directory, name)
    if os.path.lexists(path):
        os.unlink(path)
    os.symlink(target, path)


def write_gtk(theme_dir: str, name: str, gtk3_css: str) -> None:
    """Write the GTK parts and index of one selectable theme."""
    gtk4 = os.path.join(theme_dir, "gtk-4.0")
    write(gtk4, "gtk.css", GTK4_CSS)
    link(gtk4, "gtk-dark.css", "gtk.css")

    # Apps can ask GTK 3 for the dark variant of a light theme.
    gtk3 = os.path.join(theme_dir, "gtk-3.0")
    write(gtk3, "gtk.css", gtk3_css)
    if os.path.lexists(os.path.join(gtk3, "gtk-dark.css")):
        os.unlink(os.path.join(gtk3, "gtk-dark.css"))
    write(gtk3, "gtk-dark.css", GTK3_CSS)
    for action, _, _, path in CONTROLS:
        write(gtk3, f"{action}.svg", control_svg(path))

    # Apps without libadwaita load the selected theme instead of GTK's default,
    # so it must import the default. GTK prefers this folder over gtk-4.0, which
    # is also linked as the user stylesheet and must not reset libadwaita.
    base = os.path.join(theme_dir, "gtk-4.2")
    for file in ("gtk.css", "gtk-dark.css"):
        write(base, file, GTK4_BASE_CSS)

    write(theme_dir, "index.theme", f"""[Desktop Entry]
Type=X-GNOME-Metatheme
Name={name}
Comment=Material 3 inspired theme with Aqua Splash accents and traffic-light window controls.
Encoding=UTF-8

[X-GNOME-Metatheme]
Name={name}
GtkTheme={name}
MetacityTheme={name}
IconTheme=Adwaita
CursorTheme=Adwaita
""")

    # Link the theme into ~/.themes for legacy tools and Tweaks
    themes_root = os.path.expanduser("~/.themes")
    os.makedirs(themes_root, exist_ok=True)
    link(themes_root, name, theme_dir)


def main() -> None:
    res = Gio.Resource.load(GRESOURCE_PATH)
    raw_css = res.lookup_data(f"{RESOURCE_PREFIX}/gnome-shell-dark.css", 0).get_data().decode("utf-8")
    for name, css in (("gnome-shell.css", shell_css(raw_css)),
                      ("gnome-shell-light.css", shell_light_css(raw_css))):
        if css.count("{") != css.count("}"):
            raise ValueError(f"Unbalanced braces in {name}")
        write(SHELL_DIR, name, css)
    link(SHELL_DIR, "gnome-shell-dark.css", "gnome-shell.css")

    for asset in ("calendar-today.svg", "calendar-today-light.svg", "gnome-shell-start.svg", "workspace-placeholder.svg"):
        try:
            data = res.lookup_data(f"{RESOURCE_PREFIX}/{asset}", 0).get_data()
            with open(os.path.join(SHELL_DIR, asset), "wb") as f:
                f.write(data)
        except Exception as e:
            print(f"Warning: skipped {asset}: {e}")

    write_gtk(THEME_DIR, THEME_NAME, GTK3_CSS)
    write_gtk(LIGHT_DIR, LIGHT_NAME, GTK3_LIGHT_CSS)
    print(f"Built {THEME_NAME} in dark and light (Shell, GTK 4 and GTK 3) at {THEME_DIR}")


if __name__ == "__main__":
    main()
