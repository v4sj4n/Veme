import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import {Appearance} from './appearance.js';
import {HandCursor} from './cursor.js';
import {FloatingDock} from './dock.js';
import {ExtraPanels} from './extraPanels.js';
import {ActiveFolders} from './folders.js';
import {Lamp} from './lamp.js';
import {RoundedCovers} from './media.js';
import {ActiveNotifications, CompactNotifications} from './notifications.js';
import {ActiveOverview} from './overview.js';
import {PrimaryPanel} from './panel.js';
import {ActiveSwitcher} from './switcher.js';

export default class VemeExtension extends Extension {
    enable() {
        const settings = this._settings = this.getSettings();
        const update = key => {
            for (const mod of this._modules)
                mod.update?.(key);
        };
        const appearance = new Appearance(() => update('color-scheme'));
        const cursor = new HandCursor(settings);
        const overview = new ActiveOverview(settings);
        const onOverviewAction = (index, fn) => overview.showOn(index, fn);
        const primaryPanel = new PrimaryPanel(settings);
        const dock = new FloatingDock(settings, onOverviewAction);

        this._modules = [
            appearance,
            cursor,
            new CompactNotifications(settings, actor => cursor.apply(actor)),
            primaryPanel,
            overview,
            new ActiveFolders(settings),
            new ActiveSwitcher(settings),
            new ActiveNotifications(settings),
            new RoundedCovers(),
            dock,
            new Lamp(settings, dock),
            new ExtraPanels(settings, onOverviewAction, primaryPanel.appsPill),
        ];

        this._changedId = settings.connect('changed', (_, key) => update(key));
    }

    disable() {
        this._settings.disconnect(this._changedId);
        for (const mod of [...this._modules].reverse())
            mod.destroy();
        this._modules = null;
        this._settings = null;
    }
}
