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

    def test_styles_coexist(self):
        app = Mock(spec=icons.Gio.AppInfo)
        app.get_icon.return_value = icons.Gio.ThemedIcon.new("gvim")
        app.should_show.return_value = True
        with TemporaryDirectory() as tmp, \
                patch.object(icons.GLib, "get_user_data_dir", return_value=tmp), \
                patch.object(icons.Gio.AppInfo, "get_all", return_value=[app]):
            for name in (icons.NAME, icons.DARK):
                icons.build(name)
            for name in (icons.NAME, icons.DARK):
                folder = Path(tmp) / "icons" / name
                self.assertIn("Inherits=Adwaita,hicolor", (folder / "index.theme").read_text())
                for control in ("veme-show-apps", "user-trash", "user-trash-full"):
                    with Image.open(folder / f"256x256/apps/{control}.png") as tile:
                        self.assertEqual(tile.size, (256, 256))
                        self.assertEqual(tile.getpixel((0, 0))[3], 0)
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
