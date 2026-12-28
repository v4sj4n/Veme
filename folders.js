import Meta from 'gi://Meta';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {AppFolderDialog} from 'resource:///org/gnome/shell/ui/appDisplay.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {findMonitorConstraint, getPointerMonitor} from './display.js';

export class ActiveFolders {
    constructor(settings) {
        this._settings = settings;
        this._enabled = false;
        this._injections = new InjectionManager();
        this.update('all-displays');
    }

    update(key) {
        if (key !== 'all-displays')
            return;
        const enabled = this._settings.get_boolean(key);
        if (enabled === this._enabled)
            return;
        if (!enabled) {
            this.destroy();
            return;
        }

        this._enabled = true;
        // Shell caches dialogs separately from the grid, with a primary-only constraint.
        this._injections.overrideMethod(AppFolderDialog.prototype, 'popup', original =>
            function () {
                const constraint = findMonitorConstraint(this);
                const monitor = getPointerMonitor();
                if (!this._isOpen && constraint && monitor)
                    constraint.index = monitor.index;
                return original.call(this);
            });

        global.window_manager.connectObject('map', (_, actor) => {
            const window = actor.meta_window;
            if (window.get_window_type() !== Meta.WindowType.NORMAL || window.get_transient_for())
                return;
            const appId = window.get_gtk_application_id() || window.get_wm_class();
            if (appId !== 'org.gnome.Nautilus' && appId !== 'Nautilus')
                return;
            const monitor = getPointerMonitor();
            if (monitor && window.get_monitor() !== monitor.index)
                window.move_to_monitor(monitor.index);
        }, this);
    }

    destroy() {
        if (!this._enabled)
            return;
        this._enabled = false;
        this._injections.clear();
        global.window_manager.disconnectObject(this);
        for (const child of Main.layoutManager.overviewGroup.get_children()) {
            if (child instanceof AppFolderDialog) {
                const constraint = findMonitorConstraint(child);
                if (constraint)
                    constraint.primary = true;
            }
        }
    }
}
