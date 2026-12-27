import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import GObject from 'gi://GObject';
import Gtk from 'gi://Gtk';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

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
        const dock = group('Dock');
        toggle(dock, 'desktop-dock', 'Show on desktop', 'The overview always includes the dock');
        toggle(dock, 'autohide', 'Hide automatically', 'Move the pointer to the bottom edge to reveal the dock');
        const delay = spin(dock, 'hide-delay', 'Hide delay (ms)', 20);
        settings.bind('autohide', delay, 'sensitive', Gio.SettingsBindFlags.GET);
        spin(dock, 'magnification', 'Magnification (%)', 2, 'Icons grow gradually as the pointer approaches. Set to zero to disable.');
        toggle(dock, 'show-trash', 'Show Trash at the end');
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

        const topBar = group('Top bar');
        spin(topBar, 'status-area-spacing', 'Status icon spacing (px)', 1,
            'Horizontal padding around each indicator in the top-right pills');

        const controls = group('Pointer');
        toggle(controls, 'hand-cursor', 'Use a hand cursor', 'Applies to the dock, GNOME Shell and buttons in GTK apps. Reopen apps to update them');
    }
}
