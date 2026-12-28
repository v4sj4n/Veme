import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Gtk from 'gi://Gtk';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

// Veme follows GNOME's own setting, like the Dark Style switch in Quick Settings.
function addStyleChooser(section, desktop) {
    const row = new Adw.ComboRow({
        title: 'Style',
        subtitle: 'Applies to Veme, GNOME and apps',
        model: Gtk.StringList.new(['Light', 'Dark']),
    });
    const sync = () => {
        row.selected = desktop.get_string('color-scheme') === 'prefer-dark' ? 1 : 0;
    };
    sync();
    row.connect('notify::selected', () => {
        const dark = row.selected === 1;
        if (dark !== (desktop.get_string('color-scheme') === 'prefer-dark'))
            desktop.set_string('color-scheme', dark ? 'prefer-dark' : 'default');
    });
    desktop.connect('changed::color-scheme', sync);
    section.add(row);
}

function addIconChooser(section, desktop) {
    // Veme swaps these two along with the style, so they are one choice here.
    const pair = () => desktop.get_string('color-scheme') === 'prefer-dark' ? 'Veme-Dark' : 'Veme-Light';
    const themes = [
        ['Veme-Dark', 'Match the style'],
        ['Veme-Aqua', 'Aqua tiles'],
        ['Adwaita', 'Adwaita'],
    ].filter(([id]) => id === 'Adwaita' || GLib.file_test(
        GLib.build_filenamev([GLib.get_user_data_dir(), 'icons', id, 'index.theme']),
        GLib.FileTest.IS_REGULAR));
    const model = Gtk.StringList.new(themes.map(([, label]) => label));
    const row = new Adw.ComboRow({
        title: 'App icon theme',
        subtitle: themes.length === 3 ? 'Applies across GNOME' :
            'Run python3 install.py --icons to install Veme’s icons',
        model,
    });
    function sync() {
        const theme = desktop.get_string('icon-theme');
        const current = theme === 'Veme-Light' ? 'Veme-Dark' : theme;
        let index = themes.findIndex(([id]) => id === current);
        if (index < 0) {
            index = themes.length;
            themes.push([current, current]);
            model.append(current);
        }
        row.selected = index;
    }
    sync();
    row.connect('notify::selected', () => {
        const choice = themes[row.selected]?.[0];
        const id = choice === 'Veme-Dark' ? pair() : choice;
        if (id && id !== desktop.get_string('icon-theme'))
            desktop.set_string('icon-theme', id);
    });
    desktop.connect('changed::icon-theme', sync);
    desktop.bind_writable('icon-theme', row, 'sensitive', false);
    section.add(row);
}

export default class VemePreferences extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();
        const page = new Adw.PreferencesPage({title: 'Veme', icon_name: 'preferences-desktop-symbolic'});
        window.add(page);
        function group(title) {
            const section = new Adw.PreferencesGroup({title});
            page.add(section);
            return section;
        }
        function toggle(section, key, title, subtitle = '') {
            const row = new Adw.SwitchRow({title, subtitle});
            settings.bind(key, row, 'active', Gio.SettingsBindFlags.DEFAULT);
            section.add(row);
            return row;
        }
        function spin(section, key, title, step, subtitle = '') {
            const [,limits] = settings.settings_schema.get_key(key).get_range().deepUnpack();
            const [lower, upper] = limits.deepUnpack();
            const row = new Adw.SpinRow({title, subtitle, numeric: true,
                adjustment: new Gtk.Adjustment({lower, upper, step_increment: step, page_increment: step * 5})});
            settings.bind(key, row, 'value', Gio.SettingsBindFlags.DEFAULT);
            section.add(row);
            return row;
        }
        const desktop = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        const appearance = group('Appearance');
        addStyleChooser(appearance, desktop);
        addIconChooser(appearance, desktop);
        const dock = group('Dock');
        toggle(dock, 'desktop-dock', 'Show on desktop', 'The overview always includes the dock');
        toggle(dock, 'autohide', 'Hide automatically', 'Move the pointer to the bottom edge to reveal the dock');
        const delay = spin(dock, 'hide-delay', 'Hide delay (ms)', 20);
        settings.bind('autohide', delay, 'sensitive', Gio.SettingsBindFlags.GET);
        spin(dock, 'magnification', 'Magnification (%)', 2, 'Icons grow gradually as the pointer approaches. Set to zero to disable.');
        toggle(dock, 'click-minimize', 'Click the focused app to minimize');
        const animate = toggle(dock, 'minimize-animation', 'Animate windows toward their icons');
        const lamp = toggle(dock, 'lamp-effect', 'Lamp effect',
            'Pour windows into the dock. Turn off for the plain GNOME animation');
        const duration = spin(dock, 'lamp-duration', 'Lamp duration (ms)', 10);
        animate.bind_property('active', lamp, 'sensitive', GObject.BindingFlags.SYNC_CREATE);
        settings.bind('lamp-effect', duration, 'sensitive', Gio.SettingsBindFlags.GET);

        const notifications = group('Notifications');
        spin(notifications, 'banner-top', 'Gap below the top bar (px)', 1);
        spin(notifications, 'banner-right', 'Gap from the right edge (px)', 1);
        spin(notifications, 'banner-duration', 'Fade and slide duration (ms)', 10, 'Set to zero for instant banners');
        toggle(notifications, 'show-title', 'Keep the title above the message');
        const preview = new Adw.ActionRow({title: 'Show a test notification', activatable: true});
        preview.add_suffix(new Gtk.Image({icon_name: 'preferences-system-notifications-symbolic'}));
        preview.connect('activated', () => Gio.Subprocess.new(['notify-send', '-a', 'Veme',
            '-i', 'dialog-information-symbolic', '-e', 'Veme', 'Your notification preview is ready.'],
        Gio.SubprocessFlags.NONE));
        notifications.add(preview);

        const displays = group('Displays');
        toggle(displays, 'all-displays', 'Show on all displays',
            'Show the top bar and dock on extra displays. Open folders on the pointer display.');

        const topBar = group('Top bar');
        spin(topBar, 'status-area-spacing', 'Status icon spacing (px)', 1,
            'Horizontal padding around each indicator in the top-right pills');

        const controls = group('Pointer');
        toggle(controls, 'hand-cursor', 'Use a hand cursor', 'Applies to the dock, GNOME Shell and buttons in GTK apps. Reopen apps to update them');
    }
}
