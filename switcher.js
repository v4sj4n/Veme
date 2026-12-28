import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import * as AltTab from 'resource:///org/gnome/shell/ui/altTab.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {getPointerMonitor, withPrimaryMonitor} from './display.js';

const ActiveAppSwitcherPopup = GObject.registerClass(
class VemeAppSwitcherPopup extends AltTab.AppSwitcherPopup {
    _init(monitor) {
        this._vemeMonitor = monitor;
        super._init();
    }

    vfunc_allocate(box) {
        withPrimaryMonitor(this._vemeMonitor, () => super.vfunc_allocate(box));
    }

    show(backward, binding, mask) {
        return withPrimaryMonitor(this._vemeMonitor, () => super.show(backward, binding, mask));
    }
});

const ActiveWindowSwitcherPopup = GObject.registerClass(
class VemeWindowSwitcherPopup extends AltTab.WindowSwitcherPopup {
    _init(monitor) {
        this._vemeMonitor = monitor;
        super._init();
    }

    vfunc_allocate(box) {
        withPrimaryMonitor(this._vemeMonitor, () => super.vfunc_allocate(box));
    }

    show(backward, binding, mask) {
        return withPrimaryMonitor(this._vemeMonitor, () => super.show(backward, binding, mask));
    }
});

const SWITCHER_BINDINGS = new Map([
    ['switch-applications', ActiveAppSwitcherPopup],
    ['switch-applications-backward', ActiveAppSwitcherPopup],
    ['switch-group', ActiveAppSwitcherPopup],
    ['switch-group-backward', ActiveAppSwitcherPopup],
    ['switch-windows', ActiveWindowSwitcherPopup],
    ['switch-windows-backward', ActiveWindowSwitcherPopup],
]);

export class ActiveSwitcher {
    constructor(settings) {
        this._settings = settings;
        const handler = (display, window, event, binding) => {
            if (!this._settings?.get_boolean('all-displays'))
                return Main.wm._startSwitcher(display, window, event, binding);
            const Popup = SWITCHER_BINDINGS.get(binding.get_name());
            if (!Popup)
                return Main.wm._startSwitcher(display, window, event, binding);
            if (Main.wm._workspaceSwitcherPopup != null)
                Main.wm._workspaceSwitcherPopup.destroy();
            const tabPopup = new Popup(getPointerMonitor());
            if (!tabPopup.show(binding.is_reversed(), binding.get_name(), binding.get_mask()))
                tabPopup.destroy();
        };
        for (const name of SWITCHER_BINDINGS.keys())
            Main.wm.setCustomKeybindingHandler(name, Shell.ActionMode.NORMAL, handler);
    }

    destroy() {
        const orig = Main.wm._startSwitcher.bind(Main.wm);
        for (const name of SWITCHER_BINDINGS.keys())
            Main.wm.setCustomKeybindingHandler(name, Shell.ActionMode.NORMAL, orig);
        this._settings = null;
    }
}
