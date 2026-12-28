import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image, ImageChops

import build_icons as icons
import build_veme
import install
import light_palette


class ThemeTests(unittest.TestCase):
    def test_dark_tile_has_no_rim(self):
        tile = icons.tile(icons.DARK)
        self.assertEqual(tile.getpixel((0, 0))[3], 0)
        self.assertEqual(tile.getpixel((256, 256))[3], 255)
        gradient = icons.gradient([(0, "#34494a"), (256, "#1b292a"), (512, "#111c1e")], .21)
        diff = ImageChops.difference(tile.convert("RGB"), gradient)
        self.assertIsNone(diff.getbbox())

    def test_trash_states(self):
        empty = icons.trash_glyph(False)
        full = icons.trash_glyph(True)
        for glyph, expected in [(empty, 0), (full, 255)]:
            self.assertEqual(glyph.getpixel((glyph.width // 2, glyph.height // 2)), expected)

    def test_styles_coexist(self):
        app = Mock(spec=icons.Gio.AppInfo)
        app.get_icon.return_value = icons.Gio.ThemedIcon.new("gvim")
        app.should_show.return_value = True
        hidden = [Mock(spec=icons.Gio.AppInfo) for _ in range(2)]
        for item, name in zip(hidden, ("org.gnome.Shell.Extensions", "bluetooth")):
            item.get_icon.return_value = icons.Gio.ThemedIcon.new(name)
            item.should_show.return_value = False
        with TemporaryDirectory() as tmp, \
                patch.object(icons.GLib, "get_user_data_dir", return_value=tmp), \
                patch.object(icons.Gio.AppInfo, "get_all", return_value=[app, *hidden]):
            for name in icons.STYLES:
                icons.build(name)
            with patch.object(icons, "glyph", side_effect=AssertionError("rebuilt existing icon")):
                icons.build(icons.DARK, missing_only=True)
            for name in icons.STYLES:
                folder = Path(tmp) / "icons" / name
                self.assertIn("Inherits=Adwaita,hicolor", (folder / "index.theme").read_text())
                folder_svg = (folder / "scalable/places/folder.svg").read_text().lower()
                self.assertIn(icons.FOLDER_COLORS["#a4caee"], folder_svg)
                for places in (folder / "scalable/places").iterdir():
                    svg = places.read_text().lower()
                    self.assertFalse([c for c in icons.FOLDER_COLORS if c in svg], places.name)
                for control in icons.CONTROLS:
                    with Image.open(folder / f"256x256/apps/{control}.png") as icon:
                        self.assertEqual(icon.size, (256, 256))
                        self.assertEqual(icon.getpixel((128, 16))[3], 0)
                        ink = [p for p in icon.get_flattened_data() if p[3] == 255]
                        dark_ink = control.endswith("-light") or name == icons.LIGHT
                        self.assertEqual(sum(p[1] for p in ink) / len(ink) < 120, dark_ink)
                self.assertTrue((folder / "256x256/apps/org.gnome.Shell.Extensions.png").exists())
                self.assertFalse((folder / "256x256/apps/bluetooth.png").exists())
                with Image.open(folder / "256x256/apps/gvim.png") as image:
                    self.assertEqual(image.size, (256, 256))
                    self.assertEqual(image.getpixel((0, 0))[3], 0)
                    self.assertEqual(image.getpixel((128, 25))[1] < 100, name == icons.DARK)

    def test_install_manifest(self):
        modules = {p.name for p in install.ROOT.glob("*.js")}
        self.assertEqual(set(install.EXTENSION_FILES), modules | {"metadata.json"})

    def test_template_expansion(self):
        for css in (build_veme.GTK3_CSS, build_veme.GTK4_CSS):
            self.assertNotIn("{{WINDOW_CONTROLS}}", css)
            for action in ("close", "maximize", "minimize"):
                self.assertIn("." + action, css)
        self.assertIn("Adwaita Sans", build_veme.SHELL_OVERRIDES)

    def test_light_theme_swaps_text_and_surfaces(self):
        resource = build_veme.Gio.Resource.load(build_veme.GRESOURCE_PATH)
        raw = resource.lookup_data(f"{build_veme.RESOURCE_PREFIX}/gnome-shell-dark.css", 0).get_data().decode()
        dark, light = build_veme.shell_css(raw), build_veme.shell_light_css(raw)
        self.assertEqual(dark.count("{"), light.count("{"))
        for css, ink in ((dark, "#ffffff"), (light, light_palette.INK)):
            stage = re.search(r"\bstage\s*\{[^}]*\}", css)[0]
            self.assertIn(f"color: {ink}", stage)

    def test_unmapped_colors_are_reported(self):
        with self.assertRaises(KeyError):
            light_palette.veme("a { color: #123456; }")

    def test_gtk4_follows_the_color_scheme(self):
        for css in (build_veme.GTK4_CSS, build_veme.GTK4_BASE_CSS):
            for scheme in ("dark", "light"):
                self.assertEqual(css.count(f"(prefers-color-scheme: {scheme})"), 1)
        self.assertIn("gtk-contained.css", build_veme.GTK3_LIGHT_CSS)
