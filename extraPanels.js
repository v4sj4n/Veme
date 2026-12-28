import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Pango from 'gi://Pango';
import St from 'gi://St';
import * as BoxPointer from 'resource:///org/gnome/shell/ui/boxpointer.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {spacingRule, squareIconPaddingRule, syncPillVisibility} from './display.js';
import {findStatusIndicator, mirrorIndicatorActor} from './indicatorMirror.js';
import {WorkspaceIndicators} from './workspaceIndicators.js';

function allocateEdgeBox(actor, allocWidth, allocHeight, sideWidth, naturalWidth, onRight) {
    const width = Math.min(Math.floor(sideWidth), naturalWidth);
    const x1 = onRight ? Math.max(allocWidth - width, 0) : 0;
    actor.allocate(new Clutter.ActorBox({
        x1,
        y1: 0,
        x2: onRight ? allocWidth : width,
        y2: allocHeight,
    }));
}

function handleAppButtonRelease(indicator, button, event, manager) {
    const btn = event.get_button();
    if (btn === Clutter.BUTTON_MIDDLE && indicator?._indicator?.secondaryActivate) {
        indicator._indicator.secondaryActivate(event.get_time(), ...event.get_coords());
        return Clutter.EVENT_STOP;
    }
    if (indicator?.menu && (!indicator._indicator || indicator.menu.numMenuItems > 0)) {
        manager.toggleMenu(indicator.menu, button);
        return Clutter.EVENT_STOP;
    }
    if (btn === Clutter.BUTTON_PRIMARY && indicator?._indicator?.activate) {
        indicator._indicator.activate(event.get_time(), ...event.get_coords());
        return Clutter.EVENT_STOP;
    }
    return Clutter.EVENT_PROPAGATE;
}

const ExtraPanelWidget = GObject.registerClass(
class VemeExtraPanelWidget extends St.Widget {
    _init(monitorIndex, manager, settings, sourceAppsPill = null) {
        super._init({
            name: 'panel',
            style_class: 'veme-extra-panel',
            reactive: true,
        });
        this.set_offscreen_redirect(Clutter.OffscreenRedirect.ALWAYS);
        this._monitorIndex = monitorIndex;
        this._manager = manager;
        this._settings = settings;
        this._sourceAppsPill = sourceAppsPill;
        this._staticButtons = [];

        this._leftBox = new St.BoxLayout({name: 'panelLeft', style_class: 'veme-panel-pill'});
        this._centerBox = new St.BoxLayout({name: 'panelCenter'});
        this._rightBox = new St.BoxLayout({name: 'panelRight', style_class: 'veme-panel-right'});
        this.add_child(this._leftBox);
        this.add_child(this._centerBox);
        this.add_child(this._rightBox);

        this._initActivities();
        this._initClock();
        this._initAppsPill();
        this._initQuickSettings();
        this._syncOverviewState();
        this.updateCursor();
        this.updateSpacing();

        Main.overview.connectObject(
            'showing', () => this._setOverviewActive(true),
            'hiding', () => this._setOverviewActive(false),
            this);
        global.display.connectObject('workareas-changed', () => this.queue_relayout(), this);
    }

    _syncOverviewState() {
        this._setOverviewActive(Main.overview.visible);
    }

    _setOverviewActive(active) {
        if (active) {
            this.add_style_pseudo_class('overview');
            this._activitiesButton?.add_style_pseudo_class('checked');
        } else {
            this.remove_style_pseudo_class('overview');
            this._activitiesButton?.remove_style_pseudo_class('checked');
        }
    }

    _initActivities() {
        const button = new St.Button({
            name: 'panelActivities',
            style_class: 'panel-button',
            accessible_role: Atk.Role.TOGGLE_BUTTON,
            accessible_name: 'Activities',
            reactive: true,
            track_hover: true,
            can_focus: true,
            y_expand: true,
        });
        button.set_child(new WorkspaceIndicators());
        button.connect('clicked', () => {
            if (!Main.overview.shouldToggleByCornerOrButton())
                return;
            if (this._manager.onOverviewAction)
                this._manager.onOverviewAction(this._monitorIndex, () => Main.overview.toggle());
            else
                Main.overview.toggle();
        });
        button.connect('scroll-event', (_, event) => Main.wm.handleWorkspaceScroll(event));

        const primaryActivities = Main.panel.statusArea.activities?.container;
        primaryActivities?.bind_property('visible', button, 'visible', GObject.BindingFlags.SYNC_CREATE);

        this._activitiesButton = button;
        this._staticButtons.push(button);
        this._leftBox.add_child(button);

        const syncLeft = () => syncPillVisibility(this._leftBox, false);
        this._leftBox.connectObject('child-added', syncLeft, 'child-removed', syncLeft, this);
        button.connectObject('notify::visible', syncLeft, this);
        syncLeft();
    }

    _initClock() {
        const dateMenu = Main.panel.statusArea.dateMenu;
        if (!dateMenu)
            return;
        const button = new St.Button({
            style_class: 'panel-button clock-display',
            reactive: true,
            track_hover: true,
            can_focus: true,
            y_expand: true,
        });
        const box = new St.BoxLayout({style_class: 'clock-display-box'});
        const label = new St.Label({style_class: 'clock'});
        label.clutter_text.y_align = Clutter.ActorAlign.CENTER;
        label.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
        const indicator = new St.Icon({
            style_class: 'messages-indicator',
            icon_name: 'message-indicator-symbolic',
            visible: false,
            y_expand: true,
            y_align: Clutter.ActorAlign.CENTER,
        });
        box.add_child(label);
        box.add_child(indicator);
        button.set_child(box);

        dateMenu._clockDisplay?.bind_property('text', label, 'text', GObject.BindingFlags.SYNC_CREATE);
        dateMenu._indicator?.bind_property('visible', indicator, 'visible', GObject.BindingFlags.SYNC_CREATE);
        button.connect('clicked', () => this._manager.toggleMenu(dateMenu.menu, button));

        this._clockButton = button;
        this._staticButtons.push(button);
        this._centerBox.add_child(button);
    }

    _initAppsPill() {
        const sourcePill = this._sourceAppsPill;
        if (!sourcePill)
            return;
        const pill = new St.BoxLayout({
            style_class: 'veme-panel-pill veme-right-pill veme-apps-pill',
            y_expand: true,
            visible: false,
        });
        this._appsPill = pill;
        this._rightBox.add_child(pill);

        const syncVisible = () => syncPillVisibility(pill, true);
        const rebuild = () => {
            pill.destroy_all_children();
            for (const container of sourcePill.get_children()) {
                const button = this._createAppButton(container, syncVisible);
                if (button)
                    pill.add_child(button);
            }
            this.updateCursor();
            syncVisible();
        };
        rebuild();
        sourcePill.connectObject('child-added', rebuild, 'child-removed', rebuild, this);
    }

    _createAppButton(container, syncPill) {
        const indicator = findStatusIndicator(container);
        const inner = (indicator ?? container).get_first_child?.();
        const mirrored = inner ? mirrorIndicatorActor(inner) : null;
        if (!mirrored)
            return null;

        const button = new St.Button({
            style_class: 'panel-button',
            reactive: true,
            track_hover: true,
            can_focus: true,
            y_expand: true,
            button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO | St.ButtonMask.THREE,
        });
        button.set_child(mirrored);

        const syncVisible = () => {
            button.visible = container.visible && (!indicator || indicator.visible);
            syncPill();
        };
        container.connectObject('notify::visible', syncVisible, button);
        if (indicator && indicator !== container)
            indicator.connectObject('notify::visible', syncVisible, button);
        button.connect('destroy', () => {
            container.disconnectObject(button);
            if (indicator && indicator !== container)
                indicator.disconnectObject(button);
        });
        button.connect('notify::height', () => {
            const rule = squareIconPaddingRule(button);
            if (rule)
                button.set_style(rule);
        });
        button.connect('button-release-event',
            (_, event) => handleAppButtonRelease(indicator, button, event, this._manager));

        syncVisible();
        return button;
    }

    _initQuickSettings() {
        const qs = Main.panel.statusArea.quickSettings;
        const indicators = qs?._indicators ? mirrorIndicatorActor(qs._indicators) : null;
        if (!indicators)
            return;
        indicators.y_align = Clutter.ActorAlign.CENTER;

        const pill = new St.BoxLayout({
            style_class: 'veme-panel-pill veme-right-pill veme-control-pill',
            y_expand: true,
        });
        const button = new St.Button({
            style_class: 'panel-button',
            reactive: true,
            track_hover: true,
            can_focus: true,
            y_expand: true,
        });
        button.set_child(indicators);
        button.connect('clicked', () => this._manager.toggleMenu(qs.menu, button));
        pill.add_child(button);

        this._controlButton = button;
        this._staticButtons.push(button);
        this._rightBox.add_child(pill);
    }

    _allButtons() {
        return this._appsPill
            ? [...this._staticButtons, ...this._appsPill.get_children()]
            : this._staticButtons;
    }

    updateCursor() {
        const type = this._settings.get_boolean('hand-cursor')
            ? Clutter.CursorType.POINTER : Clutter.CursorType.DEFAULT;
        for (const button of this._allButtons())
            button.cursor_type = type;
    }

    updateSpacing() {
        this._controlButton?.set_style(spacingRule(this._settings));
    }

    vfunc_get_preferred_width(_forHeight) {
        const monitor = Main.layoutManager.monitors[this._monitorIndex];
        return [0, monitor ? monitor.width : 0];
    }

    vfunc_allocate(box) {
        this.set_allocation(box);
        const allocWidth = box.x2 - box.x1;
        const allocHeight = box.y2 - box.y1;
        const [, leftW] = this._leftBox.get_preferred_width(-1);
        const [, centerW] = this._centerBox.get_preferred_width(-1);
        const [, rightW] = this._rightBox.get_preferred_width(-1);

        const monitor = Main.layoutManager.monitors[this._monitorIndex];
        let centerOffset = 0;
        if (monitor) {
            const workArea = Main.layoutManager.getWorkAreaForMonitor(monitor.index);
            centerOffset = 2 * (workArea.x - monitor.x) + workArea.width - monitor.width;
        }

        const sideWidth = Math.max(0, (allocWidth - centerW + centerOffset) / 2);
        const rtl = this.get_text_direction() === Clutter.TextDirection.RTL;
        allocateEdgeBox(this._leftBox, allocWidth, allocHeight, sideWidth, leftW, rtl);
        this._centerBox.allocate(new Clutter.ActorBox({
            x1: Math.ceil(sideWidth),
            y1: 0,
            x2: Math.ceil(sideWidth) + centerW,
            y2: allocHeight,
        }));
        allocateEdgeBox(this._rightBox, allocWidth, allocHeight, sideWidth, rightW, !rtl);
    }
});

export class ExtraPanels {
    constructor(settings, onOverviewAction = null, sourceAppsPill = null) {
        this._settings = settings;
        this.onOverviewAction = onOverviewAction;
        this._sourceAppsPill = sourceAppsPill;
        this._panels = [];
        this._reanchored = new Map();
        Main.layoutManager.connectObject('monitors-changed', () => this.sync(), this);
        this.sync();
    }

    sync() {
        this._clearPanels();
        if (!this._settings.get_boolean('all-displays'))
            return;
        const primaryIndex = Main.layoutManager.primaryIndex;
        for (const monitor of Main.layoutManager.monitors) {
            if (monitor.index === primaryIndex)
                continue;
            const box = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, reactive: false});
            const panel = new ExtraPanelWidget(monitor.index, this, this._settings, this._sourceAppsPill);
            box.add_child(panel);
            box.set_position(monitor.x, monitor.y);
            box.set_size(monitor.width, -1);
            Main.layoutManager.addChrome(box, {affectsStruts: true, trackFullscreen: true});
            this._panels.push({box, panel});
        }
    }

    update(key) {
        if (key === 'all-displays') {
            this.sync();
            return;
        }
        for (const {panel} of this._panels) {
            if (key === 'hand-cursor')
                panel.updateCursor();
            else if (key === 'status-area-spacing')
                panel.updateSpacing();
        }
    }

    toggleMenu(menu, actor) {
        if (!menu || !actor)
            return;
        const existing = this._reanchored.get(menu);
        if (menu.isOpen) {
            const sameActor = existing?.actor === actor;
            menu.close(sameActor ? BoxPointer.PopupAnimation.FULL : BoxPointer.PopupAnimation.NONE);
            if (sameActor)
                return;
        }
        this._restoreMenu(menu);
        const origSource = menu.sourceActor;
        const origArrow = menu._arrowAlignment;
        actor.add_style_pseudo_class('active');
        const closedId = menu.connect('open-state-changed', (_, open) => {
            if (!open)
                this._restoreMenu(menu);
        });
        const destroyId = actor.connect('destroy', () => {
            menu.close(BoxPointer.PopupAnimation.NONE);
            this._restoreMenu(menu, true);
        });
        this._reanchored.set(menu, {origSource, origArrow, actor, closedId, destroyId});
        menu.sourceActor = actor;
        menu.open(BoxPointer.PopupAnimation.FULL);
    }

    _restoreMenu(menu, destroyed = false) {
        const state = this._reanchored.get(menu);
        if (!state)
            return;
        this._reanchored.delete(menu);
        menu.disconnect(state.closedId);
        if (state.actor && !destroyed) {
            state.actor.disconnect(state.destroyId);
            state.actor.remove_style_pseudo_class('active');
        }
        menu.sourceActor = state.origSource;
        menu._boxPointer?.setPosition(state.origSource, state.origArrow);
    }

    _clearPanels() {
        for (const menu of [...this._reanchored.keys()]) {
            if (menu.isOpen)
                menu.close(BoxPointer.PopupAnimation.NONE);
            this._restoreMenu(menu);
        }
        for (const {box} of this._panels) {
            Main.layoutManager.removeChrome(box);
            box.destroy();
        }
        this._panels = [];
    }

    destroy() {
        Main.layoutManager.disconnectObject(this);
        this._clearPanels();
        this._settings = null;
    }
}
