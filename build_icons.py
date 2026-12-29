"""Generate Veme's app tiles from installed desktop launchers, and folders from Adwaita's."""
import argparse
import os
import re
from pathlib import Path
from io import BytesIO

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

NAME = "Veme-Aqua"
DARK = "Veme-Dark"
LIGHT = "Veme-Light"
SIZE = 512
AQUA_INK = [(0, "#d7f2f3"), (307, "#85ced1"), (SIZE, "#65b6bc")]
DEEP_INK = [(0, "#234a4d"), (SIZE, "#0b2022")]
TEAL_INK = [(0, "#1c7378"), (SIZE, "#0b3739")]
# Each style: the colors and slant of its tiles, the color of its glyphs, then of its dock controls.
# Dark and Light follow GNOME's Dark Style; Aqua stays the same.
STYLES = {
    NAME: ([(0, "#d7f2f3"), (297, "#85ced1"), (SIZE, "#478e95")], .32, DEEP_INK, AQUA_INK),
    DARK: ([(0, "#34494a"), (256, "#1b292a"), (SIZE, "#111c1e")], .21, AQUA_INK, AQUA_INK),
    LIGHT: ([(0, "#e4f3f3"), (256, "#cbe5e6"), (SIZE, "#b1d5d7")], .21, TEAL_INK, TEAL_INK),
}
# Adwaita's folder blues in Aqua, the same in every style: the back with its emblem, then the front.
# The rest shade the front's glossy lower edge. They match the front here, so it stays flat.
FOLDER_COLORS = {
    "#438de6": "#3b858c",
    "#a4caee": "#a5dcdf", "#62a0ea": "#a5dcdf", "#afd4ff": "#a5dcdf", "#c0d5ea": "#a5dcdf",
}
# Dock controls are bare glyphs, so they stand apart from the app tiles.
# The -light ones have dark ink in every style, for the light dock.
CONTROLS = {name + suffix for name in ("veme-show-apps", "user-trash", "user-trash-full")
            for suffix in ("", "-light")}
CONTROL_SCALE = 1.25
# Some launchers have no usable artwork or share the same full-color logo.
ALTERNATES = {
    "hwloc": "network-wired-symbolic",
    "qvidcap": "camera-video-symbolic",
    "qv4l2": "camera-photo-symbolic",
    "org.gnome.Decibels": "audio-headphones-symbolic",
}

# DBeaver's one-color beaver, from Simple Icons (CC0). Its launcher artwork has a white tile and a badge.
DBEAVER = (
    "M17.1113 0a3.283 3.283 0 0 0-1.746.5508 8.4362 8.4362 0 0 0-2.7481 2.543 6.7216 6.7216 0 0 1-1.3438 "
    "0c-.3202 0-.7887.209-.5742.9628.2146.7538.798 1.4973.75 1.9239a3.6987 3.6987 0 0 0-.0683.8047c-.2979"
    ".4714-1.6906 2.743-2.1133 4.5488 0 0 .7957-7.967-1.6446-9.33C5.1828.6406 3.219 1.7271 2.5625 3.5233c"
    "-1.4027 3.833.6752 9.8253 3.6055 14.6621 2.9302 4.837 5.7128 5.7083 7.6855 5.795 3.2985.1443 2.3385-"
    ".57 3.5235-.6407 1.1848-.0705 1.0116.6411 2.9843.3653 1.438-.2085 1.685-1.1705 1.1407-1.6035-.5445-."
    "433-.3626-1.4832.1562-3.7188.5188-2.2356-.224-6.17-.746-7.1836-.522-1.0136-.4643-1.5298.0897-2.5273a"
    "6.2125 6.2125 0 0 0 .8497-2.5059 3.858 3.858 0 0 0 0-1.043.0703.0703 0 0 0 0-.0214v-.0508s-.3439 1.3"
    "752-1.0196 1.8691a9.8362 9.8362 0 0 0-.3203.2442c.0673-.2566.3209-1.34-.041-1.9239 0 0-.1508 2.4876-"
    "1.4766 2.6192-1.3258.1315-3.202-1.2243-3.7304-1.7696.0385.21.0682.268.1093.4297.044.1514.0957.2998.1"
    "563.4453.1857.5999.3837 1.5177.086 2.0918-.4644.911-1.4756 2.313-1.3731 4.3145a8.4896 8.4896 0 0 0 ."
    "8027 3.5273c.3907.988.4929 1.8995.416 2.0567-.0768.1571.027.9613-1.8144-.418-1.8414-1.3792-2.338-2.8"
    "066-2.338-2.8066a5.9008 5.9008 0 0 0-.3358 2.496 15.5107 15.5107 0 0 0 .7773 3.5606s-2.4149-1.9574-2"
    ".543-5.877c-.1217-3.602 1.986-7.7686 2.3223-8.4101.0652.1444.1618.2733.2832.375.1214.1016.2645.1743."
    "418.2129 0 0-.9392-.5175-.254-2.5254.6854-2.0079 2.0667-3.7942 3.463-4.58a3.9939 3.9939 0 0 1 3.871-"
    ".1973A3.2807 3.2807 0 0 0 17.377.0059 3.2584 3.2584 0 0 0 17.1113 0Zm-1.3906 1.8652a1.1517 1.1517 0 "
    "0 0-.2207.0254c-.3523.077-.5402.49-.2969 1a.8232.8232 0 0 1 .0664.3614.8266.8266 0 0 1-.0957.3554 4."
    "9858 4.9858 0 0 1 .9102-.7168 4.3949 4.3949 0 0 1 1.2168-.4394 1.4291 1.4291 0 0 1-.7246-.2207 1.140"
    "2 1.1402 0 0 0-.4922-.3125 1.1424 1.1424 0 0 0-.3633-.0528Zm4.8711.1739c-.5036 0-1.1723.1135-1.6875."
    "3164a1.3396 1.3396 0 0 0-.7617.5625c-.2786.6415 1.4175 1.7047 2.0996 1.5058.3202-.093.7957-.7883 1.0"
    "039-1.3945.141-.433.1598-.8185-.0996-.918-.1311-.049-.3258-.0722-.5547-.0722zm.2246 5.33s-.3464 1.18"
    "11-.5898 1.7168c-.2114.4747-.2786.4357-.4356.4903a4.3875 4.3875 0 0 0 .1758-.664c.0929-.3914 0-.4942"
    " 0-.4942a4.1717 4.1717 0 0 1-.4629 1.2832 1.0077 1.0077 0 0 1-.6406.039c-.2594-.1058-.3047-1.3259-.3"
    "047-1.3964a2.5126 2.5126 0 0 0 1.2559-.1915 2.5196 2.5196 0 0 0 1.002-.7832Z"
)

# The classic Vim logo's outlined V and diamond, without the small "im" that blurs in the dock.
VIM_V = ("M5.59 20.83H3.88L3.62 20.68V3.09H2.38L2.28 2.99V1.82L2.42 1.66H9.79L10 1.88V2.98L9.86 3.16H8.79"
         "V11.84L17.59 3.16H15.51L15.33 2.97V1.81L15.45 1.69H22.94L23.07 1.83V2.9z")
VIM = f"""
    <mask id="v" maskUnits="userSpaceOnUse" x="-2" y="-2" width="28" height="28">
      <rect x="-2" y="-2" width="28" height="28" fill="#fff"/>
      <path d="{VIM_V}"/>
    </mask>
    <g mask="url(#v)">
      <path d="M12 0L24 12L12 24L0 12z"/>
      <path d="{VIM_V}" stroke="#000" stroke-width="1.8" stroke-linejoin="round"/>
    </g>"""

# Rounded replacements for thin, fussy or grainy artwork, on a 100 unit canvas.
DRAWINGS = {
    # A pin standing in a ring.
    "org.gnome.Maps": """
        <path fill-rule="evenodd" d="M50 81C43 71 19 54 19 32a31 31 0 0 1 62 0C81 54 57 71 50 81z
                                     M50 20a12 12 0 1 0 0 24a12 12 0 1 0 0-24z"/>
        <path d="M23 69C-1 77 9 95 50 95S101 77 77 69" fill="none" stroke="#000" stroke-width="9"
              stroke-linecap="round"/>""",
    # Two beamed notes.
    "org.gnome.Music": """
        <path d="M35 76V25L87 14V66" fill="none" stroke="#000" stroke-width="10"
              stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M35 25L87 14V27L35 38z" stroke="#000" stroke-width="10" stroke-linejoin="round"/>
        <ellipse cx="24" cy="77" rx="16" ry="13.5"/>
        <ellipse cx="76" cy="67" rx="16" ry="13.5"/>""",
    # A sun with round rays, and a gap between it and the cloud in front.
    "org.gnome.Weather": """
        <defs>
          <path id="cloud" d="M30 91a16 16 0 0 1-1-32a23 23 0 0 1 43-7a19.5 19.5 0 0 1 7 39z"/>
          <mask id="gap" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">
            <rect x="-10" y="-10" width="120" height="120" fill="#fff"/>
            <use href="#cloud" stroke="#000" stroke-width="13"/>
          </mask>
        </defs>
        <g mask="url(#gap)">
          <circle cx="38" cy="37" r="22"/>
          <path d="M38 5V0M15 14L12 11M6 37H1M61 14L64 11" stroke="#000"
                stroke-width="9" stroke-linecap="round"/>
        </g>
        <use href="#cloud"/>""",
    # OpenCode's block letter, with the dimmer block inside it.
    "opencode": """
        <rect x="18" y="8" width="64" height="84" rx="15" fill="none" stroke="#000" stroke-width="16"/>
        <path d="M22 46H78V88H22z" opacity=".45"/>""",
    # Two switches that fill their panel, with little space around them.
    "org.gnome.tweaks": """
        <mask id="switches" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">
          <rect x="-10" y="-10" width="120" height="120" fill="#fff"/>
          <rect x="12" y="12" width="76" height="34.5" rx="17.25"/>
          <rect x="12" y="53.5" width="76" height="34.5" rx="17.25"/>
          <circle cx="70.75" cy="29.25" r="10.5" fill="#fff"/>
          <circle cx="29.25" cy="70.75" r="10.5" fill="#fff"/>
        </mask>
        <rect width="100" height="100" rx="19" mask="url(#switches)"/>""",
    # A hot-air balloon with panels, ropes and a basket, so it doesn't read as a light bulb.
    "org.gnome.Tour": """
        <mask id="seams" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">
          <rect x="-10" y="-10" width="120" height="120" fill="#fff"/>
          <path d="M50 -4C26 12 30 46 43 72M50 -4C74 12 70 46 57 72" fill="none" stroke="#000"
                stroke-width="5"/>
        </mask>
        <path d="M50 0A37 37 0 0 1 87 37C87 51 74 60 66 70H34C26 60 13 51 13 37A37 37 0 0 1 50 0z"
              mask="url(#seams)"/>
        <path d="M35.6 67L41 84M64.4 67L59 84" stroke="#000" stroke-width="4.5"/>
        <path d="M37 82H63V94A6 6 0 0 1 57 100H43A6 6 0 0 1 37 94z"/>""",
    # A steaming coffee cup, in place of OpenJDK's mascot.
    "java": """
        <path d="M10 42H74V64A20 20 0 0 1 54 84H30A20 20 0 0 1 10 64z"/>
        <path d="M72 49H79A11 11 0 0 1 79 71H70" fill="none" stroke="#000" stroke-width="8"/>
        <path d="M8 95H76" stroke="#000" stroke-width="8" stroke-linecap="round"/>
        <path d="M31 32C23 23 39 17 31 7M53 32C45 23 61 17 53 7" fill="none" stroke="#000"
              stroke-width="8" stroke-linecap="round"/>""",
    # Stacer's gauge, with the needle cutting into an unbroken scale.
    "stacer": """
        <mask id="notch" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">
          <rect x="-10" y="-10" width="120" height="120" fill="#fff"/>
          <path d="M43.6 45.6L79.0 23.0L56.4 58.4A9 9 0 0 1 43.6 45.6z" stroke="#000" stroke-width="9"
                stroke-linejoin="round"/>
        </mask>
        <path d="M19.9 82.1A42.5 42.5 0 1 1 80.1 82.1" fill="none" stroke="#000" stroke-width="15"
              mask="url(#notch)"/>
        <path d="M43.6 45.6L79.0 23.0L56.4 58.4A9 9 0 0 1 43.6 45.6z"/>""",
}

# The letters on Qt's tools, cut out of its plaque with the two clipped corners.
QT_LETTERS = {
    "assistant": "M32 73L47 33H53L68 73M38 60H62",
    "designer": "M36 33V67H47A17 17 0 0 0 47 33z",
    "linguist": "M39 27V67H67",
    "qdbusviewer": "M19 33V67H26A17 17 0 0 0 26 33zM55 27L67 67H71L83 27",
}
QT_PLAQUE = """
    <mask id="letters" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">
      <rect x="-10" y="-10" width="120" height="120" fill="#fff"/>
      <path d="{}" fill="none" stroke="#000" stroke-width="11"/>
    </mask>
    <path d="M22 14H97V68L78 86H3V32z" stroke="#000" stroke-width="6" stroke-linejoin="round"
          mask="url(#letters)"/>"""


def gradient(stops, slant):
    ramp = Image.new("RGB", (1, SIZE))
    for (start, a), (end, b) in zip(stops, stops[1:]):
        part = ImageOps.colorize(Image.linear_gradient("L"), a, b)
        ramp.paste(part.resize((1, end - start)), (0, start))
    return ramp.resize((SIZE, SIZE)).transform(
        (SIZE, SIZE), Image.Transform.AFFINE,
        (1, 0, 0, slant, 1 - slant, 0), Image.Resampling.BILINEAR)


def tile(style):
    stops, slant, *_ = STYLES[style]
    base = gradient(stops, slant)
    shape = Image.new("L", base.size)
    ImageDraw.Draw(shape).rounded_rectangle((16, 14, 495, 493), radius=120, fill=255)
    if style == NAME:
        rim = ImageChops.subtract(shape, ImageChops.offset(shape, 0, 7))
        base.paste("#edffff", mask=rim.point(lambda x: x * .65))
    base.putalpha(shape)
    return base


def load_image(path):
    data = Path(path).read_bytes()
    if path.endswith(".svg"):
        # Firefox ships a symbolic SVG with CSS context colors.
        data = data.replace(b'="context-fill-opacity"', b'="1"').replace(b'="context-fill"', b'="black"')
    return decode_image(data)


def decode_image(data):
    loader = GdkPixbuf.PixbufLoader.new()
    loader.set_size(SIZE, SIZE)
    loader.write(data)
    loader.close()
    pixbuf = loader.get_pixbuf()
    return Image.open(BytesIO(pixbuf.save_to_bufferv("png", [], [])[1])).convert("RGBA")


def cube(plus):
    mask = Image.new("L", (326, 326))
    draw = ImageDraw.Draw(mask)
    draw.polygon([(163, 0), (304, 75), (163, 150), (22, 75)], fill=255)
    draw.polygon([(12, 93), (153, 169), (153, 326), (12, 250)], fill=255)
    draw.polygon([(314, 93), (173, 169), (173, 326), (314, 250)], fill=255)
    if plus:
        draw.line([(244, 156), (244, 251)], fill=0, width=20)
        draw.line([(203, 226), (285, 182)], fill=0, width=20)
    return mask


def svg_glyph(body, view="-5 -5 110 110"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">{body}</svg>'
    mask = decode_image(svg.encode()).getchannel("A")
    return ImageOps.contain(mask.crop(mask.getbbox()), (326, 326), Image.Resampling.LANCZOS)


def zen_glyph():
    # The launcher artwork has a tile of its own around these rings.
    mask = Image.new("L", (326, 326))
    draw = ImageDraw.Draw(mask)
    for radius, width in [(163, 30), (109, 23), (62, 17)]:
        draw.ellipse((163 - radius, 163 - radius, 162 + radius, 162 + radius), outline=255, width=width)
    return mask


def terminal_glyph():
    # Console's own glyph has square inner corners and a hard-edged cursor.
    mask = Image.new("L", (326, 282))
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, 325, 281), radius=92, outline=255, width=30)
    for line in ([(92, 95), (138, 141), (92, 187)], [(178, 187), (232, 187)]):
        draw.line(line, fill=255, width=31)
        for x, y in line:
            draw.ellipse((x - 15, y - 15, x + 15, y + 15), fill=255)
    return mask


def app_grid():
    mask = Image.new("L", (300, 300))
    draw = ImageDraw.Draw(mask)
    for x, y in [(0, 0), (0, 166), (166, 166)]:
        draw.rounded_rectangle((x, y, x + 133, y + 133), radius=33, fill=255)
    draw.ellipse((166, 0, 299, 133), fill=255)
    return mask


def trash_glyph(full):
    mask = Image.new("L", (300, 320))
    draw = ImageDraw.Draw(mask)
    if full:
        # Two sheets above the rim, visible even at small dock sizes.
        draw.polygon([(49, 84), (70, 5), (176, 32), (162, 84)], fill=255)
        draw.polygon([(137, 84), (121, 44), (229, 2), (260, 84)], fill=255)
    draw.rounded_rectangle((12, 98, 288, 126), radius=14, fill=255)
    draw.polygon([(35, 118), (265, 118), (244, 295), (56, 295)], fill=255)
    draw.rounded_rectangle((56, 257, 244, 316), radius=23, fill=255)
    if full:
        for x in (112, 166):
            draw.rounded_rectangle((x, 159, x + 22, 272), radius=11, fill=0)
    else:
        draw.polygon([(70, 126), (230, 126), (211, 282), (89, 282)], fill=0)
        return mask.crop((0, 98, 300, 317))
    return mask


def glyph(theme, name):
    if name in CONTROLS:
        name = name.removesuffix("-light")
    if name in {"user-trash", "user-trash-full"}:
        return trash_glyph(name == "user-trash-full")
    if name == "veme-show-apps":
        return app_grid()
    if name in {"dbeaver", "io.dbeaver.DBeaver", "io.dbeaver.DBeaverCommunity"}:
        return svg_glyph(f'<path d="{DBEAVER}"/>', "0 0 24 24")
    if name == "gvim":
        return svg_glyph(VIM, "0 0 24 24")
    if name in DRAWINGS:
        return svg_glyph(DRAWINGS[name])
    if name in QT_LETTERS:
        return svg_glyph(QT_PLAQUE.format(QT_LETTERS[name]))
    if re.fullmatch(r"java\d*-openjdk", name):
        return svg_glyph(DRAWINGS["java"])
    if name in {"zen-browser", "app.zen_browser.zen"}:
        return zen_glyph()
    if name == "org.gnome.Console":
        return terminal_glyph()
    if name in {"vkcube", "vkcubepp"}:
        return cube(name == "vkcubepp")
    symbolic = ALTERNATES.get(name, name + "-symbolic")
    source = symbolic if theme.has_icon(symbolic) else name
    if not theme.has_icon(source):
        raise ValueError("no source icon")
    icon = theme.lookup_icon(source, None, SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.NONE)
    image = load_image(icon.get_file().get_path())
    alpha = image.getchannel("A")
    light = image.convert("L")
    if source == symbolic or name in {"vscode", "CMakeSetup"}:
        mask = alpha
    elif name == "t3code-nightly":
        # Only the lettering is neutral white. Exclude the rim and tiny stars.
        r, g, b, _ = image.split()
        white = ImageChops.darker(ImageChops.darker(r, g), b)
        mask = white.crop((0, SIZE // 4, SIZE, 3 * SIZE // 4))
        mask = mask.point(lambda x: (x - 175) * 6).filter(ImageFilter.MedianFilter(5))
    elif name == "org.ladybird.Ladybird":
        # The translucent shadow and pale tile surround an opaque purple knot.
        opaque = alpha.point(lambda x: 255 if x == 255 else 0)
        mask = ImageChops.multiply(opaque, light.point(lambda x: (195 - x) * 5))
        mask = mask.filter(ImageFilter.MaxFilter(5))
    elif name in {"slack", "brave-desktop", "spotify", "com.spotify.Client"}:
        mask = ImageChops.multiply(alpha, image.convert("HSV").getchannel("S").point(lambda x: x * 2))
    else:
        # Keep interior detail for multicolor artwork without a symbolic variant.
        mask = ImageChops.multiply(alpha, ImageOps.invert(light).point(lambda x: 60 + .76 * x))
    bounds = mask.point(lambda x: 255 if x > 35 else 0).getbbox()
    if not bounds:
        raise ValueError("empty glyph")
    extent = 352 if name == "t3code-nightly" else 326
    return ImageOps.contain(mask.crop(bounds), (extent, extent), Image.Resampling.LANCZOS)


def build_folders(theme, theme_name):
    """Recolor Adwaita's folders, and report whether any file changed."""
    pattern = re.compile("|".join(FOLDER_COLORS), re.IGNORECASE)
    dest = Path(GLib.get_user_data_dir()) / "icons" / theme_name / "scalable/places"
    source = next((path for base in theme.get_search_path()
                   if (path := Path(base) / "Adwaita/scalable").is_dir()), None)
    if not source:
        print("Skipped folders: Adwaita's icons aren't installed")
        return False
    dest.mkdir(parents=True, exist_ok=True)
    changed = False
    for path in (*source.glob("places/*.svg"), source / "mimetypes/inode-directory.svg"):
        svg = path.read_text(encoding="utf-8") if path.exists() else ""
        # Servers and the trash have artwork of their own.
        if "#438de6" not in svg.lower():
            continue
        svg = pattern.sub(lambda match: FOLDER_COLORS[match[0].lower()], svg)
        target = dest / path.name
        if not target.exists() or target.read_text(encoding="utf-8") != svg:
            target.write_text(svg, encoding="utf-8")
            changed = True
    return changed


def build(theme_name=NAME, *, missing_only=False):
    root = Path(GLib.get_user_data_dir()) / "icons" / theme_name
    # Always read original artwork, including when regenerating an active theme.
    theme = Gtk.IconTheme.new()
    theme.set_search_path(Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).get_search_path())
    theme.set_theme_name("Adwaita")
    folders_changed = build_folders(theme, theme_name)
    names = set(CONTROLS)
    for app in Gio.AppInfo.get_all():
        shown = app.should_show()
        icon = app.get_icon()
        if not isinstance(icon, Gio.ThemedIcon):
            if shown:
                print(f"Skipped {app.get_name()} (no theme icon)")
            continue
        name = icon.get_names()[0]
        # Hidden launchers still own windows, such as extension preferences.
        # Leave their generic names alone because other apps use those icons.
        if not shown and "." not in name:
            continue
        if name and "/" not in name and not name.endswith("-symbolic"):
            names.add(name)

    dest = root / "256x256/apps"
    dest.mkdir(parents=True, exist_ok=True)
    if missing_only:
        names = {name for name in names if not (dest / f"{name}.png").exists()}
        if not names and not folders_changed and (root / "index.theme").exists():
            return
    base = tile(theme_name)
    ink, control_ink, light_ink = (gradient(stops, 0) for stops in (*STYLES[theme_name][2:], TEAL_INK))
    count = 0
    for name in sorted(names):
        try:
            mark = glyph(theme, name)
        except (GLib.Error, ValueError, OSError) as error:
            print(f"Skipped {name}: {error}")
            continue
        control = name in CONTROLS
        if control:
            mark = ImageOps.scale(mark, CONTROL_SCALE, Image.Resampling.LANCZOS)
        icon = Image.new("RGBA", base.size) if control else base.copy()
        fill = ink
        if control:
            fill = light_ink if name.endswith("-light") else control_ink
        x, y = (SIZE - mark.width) // 2, (SIZE - mark.height) // 2
        icon.paste(fill.crop((x, y, x + mark.width, y + mark.height)), (x, y), mark)
        icon.resize((256, 256), Image.Resampling.LANCZOS).save(dest / f"{name}.png")
        count += 1

    (root / "index.theme").write_text(f"""[Icon Theme]
Name={theme_name.replace('-', ' ')}
Comment=Veme application and folder icons
Inherits=Adwaita,hicolor
Directories=256x256/apps,scalable/places

[256x256/apps]
Size=256
Type=Scalable
MinSize=16
MaxSize=512
Context=Applications

[scalable/places]
Size=128
Type=Scalable
MinSize=8
MaxSize=512
Context=Places
""")
    os.utime(root, None)
    print(f"Generated {count}/{len(names)} icons in {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Select the generated theme in GNOME")
    parser.add_argument("--dark", dest="style", action="store_const", const=DARK, default=NAME,
                        help="Use dark tiles with aqua glyphs")
    parser.add_argument("--light", dest="style", action="store_const", const=LIGHT,
                        help="Use light tiles with dark teal glyphs")
    parser.add_argument("--sync", action="store_true", help="Fill missing icons in the installed styles")
    args = parser.parse_args()
    if args.sync:
        for style in STYLES:
            if (Path(GLib.get_user_data_dir()) / "icons" / style / "index.theme").exists():
                build(style, missing_only=True)
        raise SystemExit
    build(args.style)
    if args.apply:
        Gio.Settings.new("org.gnome.desktop.interface").set_string("icon-theme", args.style)
        Gio.Settings.sync()
