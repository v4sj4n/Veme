import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {HandCursor} from './cursor.js';
import {FloatingDock} from './dock.js';
import {ExtraPanels} from './extraPanels.js';
import {ActiveFolders} from './folders.js';
import {Lamp} from './lamp.js';
import {ActiveNotifications, CompactNotifications} from './notifications.js';
import {ActiveOverview} from './overview.js';
import {PrimaryPanel} from './panel.js';
import {ActiveSwitcher} from './switcher.js';

const THEME_PATH = GLib.build_filenamev([
    GLib.get_home_dir(), '.local', 'share', 'themes', 'Veme', 'gnome-shell', 'gnome-shell.css',
]);

export default class VemeExtension extends Extension {
    enable() {
        if (!Gio.File.new_for_path(THEME_PATH).query_exists(null))
            throw new Error('Missing Veme stylesheet');
        Main.setThemeStylesheet(THEME_PATH);
        Main.loadTheme();

        const settings = this._settings = this.getSettings();
        const cursor = new HandCursor(settings);
        const overview = new ActiveOverview(settings);
        const onOverviewAction = (index, fn) => overview.showOn(index, fn);
        const primaryPanel = new PrimaryPanel(settings);
        const dock = new FloatingDock(settings, onOverviewAction);

        this._modules = [
            cursor,
            new CompactNotifications(settings, actor => cursor.apply(actor)),
            primaryPanel,
            overview,
            new ActiveFolders(settings),
            new ActiveSwitcher(settings),
            new ActiveNotifications(settings),
            dock,
            new Lamp(settings, dock),
            new ExtraPanels(settings, onOverviewAction, primaryPanel.appsPill),
        ];

        this._changedId = settings.connect('changed', (_, key) => {
            for (const mod of this._modules)
                mod.update?.(key);
        });
    }

    disable() {
        this._settings.disconnect(this._changedId);
        for (const mod of [...this._modules].reverse())
            mod.destroy();
        this._modules = null;
        this._settings = null;
        Main.setThemeStylesheet(null);
        Main.loadTheme();
    }
}
