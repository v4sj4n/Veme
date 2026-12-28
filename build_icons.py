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
    loader = GdkPixbuf.PixbufLoader.new()
    loader.set_size(SIZE, SIZE)
    data = Path(path).read_bytes()
    if path.endswith(".svg"):
        # Firefox ships a symbolic SVG with CSS context colors.
        data = data.replace(b'="context-fill-opacity"', b'="1"').replace(b'="context-fill"', b'="black"')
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


def vim_glyph():
    # The 48px launcher artwork loses its lettering at dock size.
    mask = Image.new("L", (326, 326))
    draw = ImageDraw.Draw(mask)
    draw.polygon([(163, 0), (326, 163), (163, 326), (0, 163)], fill=255)
    draw.polygon([(40, 86), (149, 86), (149, 110), (128, 110),
                  (128, 197), (206, 110), (184, 110), (184, 86),
                  (286, 86), (286, 110), (248, 110), (128, 242),
                  (93, 242), (93, 110), (40, 110)], fill=0)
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
    if name == "gvim":
        return vim_glyph()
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
    elif name == "opencode":
        mask = ImageChops.multiply(alpha, light.point(lambda x: (x - 145) * 4))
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
