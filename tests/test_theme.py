import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image, ImageChops

import build_icons as icons
import build_veme
import install


class ThemeTests(unittest.TestCase):
    def test_dark_tile_has_no_rim(self):
        tile = icons.tile(True)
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
            for name in (icons.NAME, icons.DARK):
                icons.build(name)
            with patch.object(icons, "glyph", side_effect=AssertionError("rebuilt existing icon")):
                icons.build(icons.DARK, missing_only=True)
            for name in (icons.NAME, icons.DARK):
                folder = Path(tmp) / "icons" / name
                self.assertIn("Inherits=Adwaita,hicolor", (folder / "index.theme").read_text())
                for control in ("veme-show-apps", "user-trash", "user-trash-full"):
                    with Image.open(folder / f"256x256/apps/{control}.png") as icon:
                        self.assertEqual(icon.size, (256, 256))
                        self.assertEqual(icon.getpixel((128, 16))[3], 0)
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
