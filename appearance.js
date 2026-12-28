import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const SHELL_DIR = GLib.build_filenamev([
    GLib.get_home_dir(), '.local', 'share', 'themes', 'Veme', 'gnome-shell',
]);
// GTK 3 apps and icons only follow a theme name, not the color scheme.
const THEMES = {
    'gtk-theme': {folder: 'themes', dark: 'Veme', light: 'Veme-Light'},
    'icon-theme': {folder: 'icons', dark: 'Veme-Dark', light: 'Veme-Light'},
};

/** Whether GNOME's Dark Style is off, which is when apps turn light too. */
export function isLight() {
    return St.Settings.get().color_scheme !== St.SystemColorScheme.PREFER_DARK;
}

/** Loads the dark or light stylesheet and follows GNOME's Dark Style switch. */
export class Appearance {
    constructor(onChanged) {
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._sync();
        St.Settings.get().connectObject('notify::color-scheme', () => {
            this._sync();
            onChanged();
        }, this);
    }

    _sync() {
        const light = isLight();
        const path = GLib.build_filenamev([SHELL_DIR, light ? 'gnome-shell-light.css' : 'gnome-shell.css']);
        if (!Gio.File.new_for_path(path).query_exists(null))
            throw new Error(`Missing Veme stylesheet: ${path}`);
        if (Main.getThemeStylesheet()?.get_path() !== path) {
            Main.setThemeStylesheet(path);
            Main.loadTheme();
        }
        for (const [key, {folder, dark: darkName, light: lightName}] of Object.entries(THEMES)) {
            const [wanted, other] = light ? [lightName, darkName] : [darkName, lightName];
            // Leave any other theme alone, and never select one that isn't installed.
            if (this._interface.get_string(key) === other && GLib.file_test(
                GLib.build_filenamev([GLib.get_user_data_dir(), folder, wanted, 'index.theme']),
                GLib.FileTest.EXISTS))
                this._interface.set_string(key, wanted);
        }
    }

    destroy() {
        St.Settings.get().disconnectObject(this);
        this._interface = null;
        Main.setThemeStylesheet(null);
        Main.loadTheme();
    }
}
