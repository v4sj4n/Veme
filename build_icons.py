"""Generate Veme's app tiles from installed desktop launchers."""
import argparse
from pathlib import Path
from io import BytesIO

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

NAME = "Veme-Aqua"
DARK = "Veme-Dark"
SIZE = 512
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


def tile(dark):
    if dark:
        base = gradient([(0, "#34494a"), (256, "#1b292a"), (SIZE, "#111c1e")], .21)
    else:
        base = gradient([(0, "#d7f2f3"), (297, "#85ced1"), (SIZE, "#478e95")], .32)
    shape = Image.new("L", base.size)
    ImageDraw.Draw(shape).rounded_rectangle((16, 14, 495, 493), radius=120, fill=255)
    if not dark:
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
    for x in (0, 112, 224):
        for y in (0, 112, 224):
            draw.ellipse((x, y, x + 75, y + 75), fill=255)
    return mask


def glyph(theme, name):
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
    elif name in {"slack", "brave-desktop"}:
        mask = ImageChops.multiply(alpha, image.convert("HSV").getchannel("S").point(lambda x: x * 2))
    else:
        # Keep interior detail for multicolor artwork without a symbolic variant.
        mask = ImageChops.multiply(alpha, ImageOps.invert(light).point(lambda x: 60 + .76 * x))
    bounds = mask.point(lambda x: 255 if x > 35 else 0).getbbox()
    if not bounds:
        raise ValueError("empty glyph")
    extent = 352 if name == "t3code-nightly" else 326
    return ImageOps.contain(mask.crop(bounds), (extent, extent), Image.Resampling.LANCZOS)


def build(theme_name=NAME):
    dark = theme_name == DARK
    root = Path(GLib.get_user_data_dir()) / "icons" / theme_name
    # Always read original artwork, including when regenerating an active theme.
    theme = Gtk.IconTheme.new()
    theme.set_search_path(Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).get_search_path())
    theme.set_theme_name("Adwaita")
    names = {"veme-show-apps", "user-trash", "user-trash-full"}
    for app in Gio.AppInfo.get_all():
        if not app.should_show():
            continue
        icon = app.get_icon()
        if not isinstance(icon, Gio.ThemedIcon):
            print(f"Skipped {app.get_name()} (no theme icon)")
            continue
        name = icon.get_names()[0]
        if name and "/" not in name and not name.endswith("-symbolic"):
            names.add(name)

    dest = root / "256x256/apps"
    dest.mkdir(parents=True, exist_ok=True)
    base = tile(dark)
    if dark:
        ink = gradient([(0, "#d7f2f3"), (307, "#85ced1"), (SIZE, "#65b6bc")], 0)
    else:
        ink = gradient([(0, "#234a4d"), (SIZE, "#0b2022")], 0)
    count = 0
    for name in sorted(names):
        try:
            mark = glyph(theme, name)
        except (GLib.Error, ValueError, OSError) as error:
            print(f"Skipped {name}: {error}")
            continue
        icon = base.copy()
        x, y = (SIZE - mark.width) // 2, (SIZE - mark.height) // 2
        icon.paste(ink.crop((x, y, x + mark.width, y + mark.height)), (x, y), mark)
        icon.resize((256, 256), Image.Resampling.LANCZOS).save(dest / f"{name}.png")
        count += 1

    (root / "index.theme").write_text(f"""[Icon Theme]
Name={theme_name.replace('-', ' ')}
Comment=Veme application icons
Inherits=Adwaita,hicolor
Directories=256x256/apps

[256x256/apps]
Size=256
Type=Scalable
MinSize=16
MaxSize=512
Context=Applications
""")
    print(f"Generated {count}/{len(names)} icons in {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Select the generated theme in GNOME")
    parser.add_argument("--dark", action="store_true", help="Use dark tiles with aqua glyphs")
    args = parser.parse_args()
    selected = DARK if args.dark else NAME
    build(selected)
    if args.apply:
        Gio.Settings.new("org.gnome.desktop.interface").set_string("icon-theme", selected)
        Gio.Settings.sync()
