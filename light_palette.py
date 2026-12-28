"""Recolor Veme's dark stylesheets into the matching light ones.

The dark theme is the single source for layout and rules. An unmapped color
raises KeyError, so a new one can't slip into the light theme unnoticed.
"""
import re

INK, WHITE = "#10292a", "#ffffff"

# GNOME's stock dark grays. Hover steps come from st-lighten, flipped below.
STOCK = {
    "#000000": "#e9f1f1", "#222226": "#e9f1f1", "#2e2e33": "#f3f9f9", "#333333": "#e6efef",
    "#36363a": "#f5fafa", "#38383b": "#f8fcfc", "#39393d": WHITE, "#3a3a3e": WHITE,
    "#3d3d42": "#dfe9e9", "#404045": WHITE, "#414144": WHITE, "#414146": WHITE,
    "#424247": WHITE, "#44444c": "#d3e0e0", "#45454a": "#e3ecec", "#46464e": "#dbe6e6",
    "#47474c": WHITE, "#48484c": WHITE, "#4a4a4f": WHITE, "#4a4a50": WHITE,
    "#4b4b51": WHITE, "#4d4d4d": WHITE, "#4f4f54": "#dfe9e9", "#525256": "#eef5f5",
    "#54545a": "#eef5f5", "#56565c": "#e3eeee", "#5b5b62": "#d3e0e0", "#606067": "#c9d9d9",
    "#727275": "#8a9c9d", "#868689": "#6b7f80", "#9b9b9d": "#506a6b", "#a8a8aa": "#506a6b",
    "#a5a5b7": "#506a6b", "#afafb1": "#506a6b", "#b2b2b4": "#3f595a", "#b3b3b3": "#3f595a",
    "#c1c1ce": "#3f595a", "#cccccc": "#35504f", "#d7d7d8": WHITE, "#dedee4": "#1d3a3b",
    "#e8e8e8": "#1c7378", "#f2f2f2": "#1d3a3b", "#fafafb": INK, "#ffffff": INK,
}
STOCK_RGB = {
    (255, 255, 255): (13, 66, 69), (250, 250, 251): (13, 66, 69), (242, 242, 244): (13, 66, 69),
    (34, 34, 38): (233, 241, 241), (46, 46, 51): (243, 249, 249), (54, 54, 58): (245, 250, 250),
    (56, 56, 59): (248, 252, 252), (63, 63, 70): (245, 250, 250), (80, 80, 89): (230, 239, 239),
    (94, 94, 105): (219, 230, 230), (155, 155, 157): (80, 106, 107),
}
# Stock rules that stay dark (tooltips, screenshot shades) or sit on a status color.
STOCK_SKIP = re.compile(r"dash-label|pad-osd|screenshot-ui-(?:area|screen|window)-")
STATUS = re.compile(r"#(?:c01c28|d61f2d|e02a37|e13340|a11722|ff7800|ff861a|ff902e|ff9638)", re.I)

# Veme's own tones, from shell_overrides.css and the GTK templates.
VEME = {
    # Surfaces
    "#0b0f0f": "#e4eeee", "#0e1414": "#eef5f5", "#131a1a": "#f8fcfc", "#161e1e": "#dfeaea",
    "#171e1e": WHITE, "#192223": "#f3f9f9", "#1b2525": "#eaf2f2", "#1d2727": "#f5fafa",
    "#212d2d": WHITE, "#21383a": "#dcebeb", "#232e2e": WHITE, "#232f30": "#f8fcfc",
    "#263131": "#e6f0f0", "#263232": WHITE, "#273536": WHITE, "#2b3636": "#edf5f5",
    "#2b4447": "#cfdfe0", "#2c3839": "#f0f7f7", "#303e3f": "#dfeaea", "#354445": "#e1ecec",
    "#3e4f50": "#d2e1e1",
    # Tonal containers
    "#1d5054": "#d3ecec", "#234a4d": "#cfe9ea", "#2e5c60": "#bfe0e1", "#396d71": "#afd6d8",
    # Text
    "#e7f2f2": INK, "#e6f1f1": INK, "#e6f1f2": INK, "#eff6f7": INK, "#ffffff": INK,
    "#cfdfe0": "#2c4546", "#c3d4d5": "#3a5354", "#bbcecf": "#3f595a", "#a4bbbc": "#506a6b",
    "#87999a": "#7b8f90", "#d7f2f3": "#0d4245", "#e0f4f5": "#0d4245",
    # Accent, dark enough for white text and for use on light surfaces
    "#85ced1": "#1c7378", "#a3dfe2": "#165f63", "#0b3739": WHITE, "#3b858c": WHITE, "#072d2f": WHITE,
    "#0e3d40": WHITE, "#d3f0f1": "#1c7378", "#c5e8ea": "#1c7378", "#bfe5e7": "#1c7378",
    # Errors
    "#ffb4ab": "#ba1a1a", "#68000b": WHITE, "#3b1b20": "#ffedea",
    # Status indicators keep their colors
    **{c: c for c in ("#fafafb", "#c01c28", "#d61f2d", "#e02a37", "#ff7800", "#ff861a", "#ff902e")},
}
VEME_RGB = {
    (210, 238, 240): (13, 66, 69), (133, 206, 209): (28, 115, 120), (255, 180, 171): (186, 26, 26),
    (32, 44, 45): (248, 252, 252), (43, 59, 59): (236, 245, 245), (50, 69, 70): (222, 236, 236),
    (29, 39, 39): (248, 252, 252), (0, 0, 0): (10, 45, 48),
}
SHADOW = .38

HEX = re.compile(r"#[0-9a-f]{6}\b", re.I)
RGBA = re.compile(r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)")


def _rgba(rgb, alpha):
    return f"rgba({', '.join(map(str, rgb))}, {round(alpha, 3):g})"


def veme(css):
    """Recolor one of Veme's own templates."""
    def tone(match):
        rgb, alpha = tuple(map(int, match.groups()[:3])), float(match[4])
        return _rgba(VEME_RGB[rgb], alpha * SHADOW if rgb == (0, 0, 0) else alpha)
    return RGBA.sub(tone, HEX.sub(lambda m: VEME[m[0].lower()], css))


def stock(css):
    """Recolor GNOME's dark Shell stylesheet."""
    def tone(match):
        rgb, alpha = tuple(map(int, match.groups()[:3])), float(match[4])
        return _rgba(STOCK_RGB.get(rgb, rgb), alpha)

    def rule(match):
        selector, body = match.groups()
        if STOCK_SKIP.search(selector):
            return match[0]
        # GNOME has a dark dot for days with events. Today's sits on the accent color.
        if "calendar-day-with-events" in selector and "calendar-today" not in selector:
            body = body.replace("calendar-today.svg", "calendar-today-light.svg")
        if "candidate-box" in selector:
            body = body.replace("color: white", f"color: {INK}")
        if not STATUS.search(body):
            body = HEX.sub(lambda m: STOCK.get(m[0].lower(), m[0]), body)
        body = RGBA.sub(tone, body)
        body = re.sub(r"st-(lighten|darken)",
                      lambda m: "st-darken" if m[1] == "lighten" else "st-lighten", body)
        body = re.sub(r"(box-shadow:[^;]*rgba\(0, 0, 0, )([\d.]+)",
                      lambda m: f"{m[1]}{float(m[2]) * SHADOW:.3g}", body)
        return f"{selector}{{{body}}}"
    return re.sub(r"([^{}]+)\{([^{}]*)\}", rule, css)
