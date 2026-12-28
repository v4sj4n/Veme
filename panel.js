import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {refreshStyleClass, spacingRule, squareIconPaddingRule, syncPillVisibility} from './display.js';

const CONTROL_ROLES = new Set([
    'quickSettings',
    'a11y',
    'keyboard',
    'dwellClick',
    'screenRecording',
    'screenSharing',
]);

export class PrimaryPanel {
    constructor(settings) {
        this._settings = settings;
        this._initPanelPills();
        this._initStatusSpacing();
        this._initClockIndicator();
    }

    get appsPill() {
        return this._appsPill;
    }

    update(key) {
        if (key === 'status-area-spacing')
            this._applyStatusSpacing();
    }

    _isControlItem(child) {
        for (const role of CONTROL_ROLES) {
            if (Main.panel.statusArea[role]?.container === child)
                return true;
        }
        return false;
    }

    _moveChildrenToPills(children) {
        const rightBox = this._rightBox;
        this._organizing = true;
        try {
            for (const child of children) {
                if (child === this._appsPill || child === this._controlPill)
                    continue;
                const target = this._isControlItem(child) ? this._controlPill : this._appsPill;
                rightBox.remove_child(child);
                target.add_child(child);
            }
            const order = rightBox.get_children();
            if (order.indexOf(this._appsPill) > order.indexOf(this._controlPill))
                rightBox.set_child_below_sibling(this._appsPill, this._controlPill);
        } finally {
            this._organizing = false;
        }
    }

    _organizeRightBox() {
        if (!this._rightBox || !this._appsPill || !this._controlPill)
            return;
        this._moveChildrenToPills(this._rightBox.get_children());
        syncPillVisibility(this._appsPill, true);
        syncPillVisibility(this._controlPill, true);
    }

    _queueOrganizeRightBox() {
        if (this._organizeIdle)
            return;
        // Wait until Panel._addToPanelBox finishes registering statusArea[role].
        this._organizeIdle = GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
            this._organizeIdle = 0;
            this._organizeRightBox();
            return GLib.SOURCE_REMOVE;
        });
    }

    _unwatchPillChild(child) {
        if (!this._watchedChildren.has(child))
            return;
        const inner = this._watchedChildren.get(child);
        this._watchedChildren.delete(child);
        child.disconnectObject(this);
        inner?.disconnectObject(this);
    }

    _watchPillChild(child, sync) {
        if (!child)
            return;
        this._unwatchPillChild(child);
        const inner = child.get_first_child?.() ?? null;
        this._watchedChildren.set(child, inner);
        child.connectObject('notify::visible', sync,
            'destroy', () => this._unwatchPillChild(child), this);
        inner?.connectObject('notify::visible', sync,
            'destroy', () => {
                if (this._watchedChildren?.get(child) === inner)
                    this._watchedChildren.set(child, null);
            }, this);
    }

    _watchPillBox(box, hideWhenEmpty) {
        const sync = () => syncPillVisibility(box, hideWhenEmpty);
        for (const child of box.get_children())
            this._watchPillChild(child, sync);
        box.connectObject(
            'child-added', (_, child) => { this._watchPillChild(child, sync); sync(); },
            'child-removed', (_, child) => { this._unwatchPillChild(child); sync(); },
            this);
        sync();
    }

    _initPanelPills() {
        this._panelBoxes = [];
        this._rightPills = [];
        this._watchedChildren = new Map();
        this._organizeIdle = 0;
        this._organizing = false;

        if (Main.panel._leftBox) {
            this._panelBoxes.push(Main.panel._leftBox);
            this._watchPillBox(Main.panel._leftBox, false);
        }

        const rightBox = Main.panel._rightBox;
        if (!rightBox)
            return;
        this._rightBox = rightBox;
        rightBox.add_style_class_name('veme-panel-right');
        this._appsPill = new St.BoxLayout({
            style_class: 'veme-panel-pill veme-right-pill veme-apps-pill',
            y_expand: true,
        });
        this._controlPill = new St.BoxLayout({
            style_class: 'veme-panel-pill veme-right-pill veme-control-pill',
            y_expand: true,
        });
        this._rightPills = [this._appsPill, this._controlPill];

        const existing = rightBox.get_children();
        rightBox.add_child(this._appsPill);
        rightBox.add_child(this._controlPill);
        this._moveChildrenToPills(existing);
        this._watchPillBox(this._appsPill, true);
        this._watchPillBox(this._controlPill, true);

        rightBox.connectObject('child-added', (_, child) => {
            if (!this._organizing && child !== this._appsPill && child !== this._controlPill)
                this._queueOrganizeRightBox();
        }, this);
    }

    _destroyPanelPills() {
        if (this._organizeIdle) {
            GLib.Source.remove(this._organizeIdle);
            this._organizeIdle = 0;
        }
        for (const [child, inner] of this._watchedChildren ?? []) {
            child.disconnectObject(this);
            inner?.disconnectObject(this);
        }
        this._watchedChildren?.clear();
        for (const box of this._panelBoxes ?? []) {
            box.disconnectObject(this);
            box.remove_style_class_name('veme-panel-pill');
        }
        const rightBox = this._rightBox;
        if (rightBox) {
            rightBox.disconnectObject(this);
            rightBox.remove_style_class_name('veme-panel-right');
            this._organizing = true;
            try {
                for (const pill of this._rightPills ?? []) {
                    pill.disconnectObject(this);
                    for (const child of pill.get_children()) {
                        pill.remove_child(child);
                        rightBox.add_child(child);
                    }
                    pill.destroy();
                }
            } finally {
                this._organizing = false;
            }
        }
        this._appsPill = this._controlPill = this._rightPills = null;
        this._rightBox = this._panelBoxes = this._watchedChildren = null;
    }

    _initStatusSpacing() {
        this._spacingActors = new Map();
        this._spacingPending = new Set();
        this._spacingIdle = 0;
        // Dedicated owner for spacing signal connections, so disconnectObject
        // doesn't interfere with pill-visibility handlers that use `this`.
        this._spacingOwner = {};
        const boxes = this._rightPills?.length
            ? this._rightPills
            : (Main.panel._rightBox ? [Main.panel._rightBox] : []);
        this._spacingBoxes = boxes.map(box => ({
            box,
            addedId: box.connect('child-added', (_, actor) => this._watchSpacingActor(actor)),
            removedId: box.connect('child-removed', (_, actor) => this._unwatchSpacingActor(actor)),
        }));
        this._applyStatusSpacing();
    }

    _findPanelButton(actor) {
        if (!actor)
            return null;
        if (actor.has_style_class_name?.('panel-button'))
            return actor;
        const first = actor.get_first_child?.();
        return first?.has_style_class_name?.('panel-button') ? first : null;
    }

    _isAppsPillButton(button) {
        const parent = button?.get_parent();
        return !!this._appsPill && (parent === this._appsPill || parent?.get_parent() === this._appsPill);
    }

    _spacingRule(button) {
        if (this._isAppsPillButton(button))
            return squareIconPaddingRule(button) ?? spacingRule(this._settings);
        return spacingRule(this._settings);
    }

    _setSpacingStyle(button) {
        const entry = this._spacingActors.get(button);
        if (!entry)
            return;
        const rule = this._spacingRule(button);
        const original = entry.original ? `${entry.original}; ` : '';
        entry.lastRule = rule;
        entry.applying = true;
        try {
            entry.applied = `${original}${rule}`;
            button.set_style(entry.applied);
            refreshStyleClass(button);
        } finally {
            entry.applying = false;
        }
    }

    _queueSpacingRefresh(button) {
        this._spacingPending.add(button);
        if (this._spacingIdle)
            return;
        this._spacingIdle = GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
            this._spacingIdle = 0;
            for (const btn of this._spacingPending) {
                if (this._spacingActors?.has(btn))
                    this._setSpacingStyle(btn);
            }
            this._spacingPending.clear();
            return GLib.SOURCE_REMOVE;
        });
    }

    _watchSpacingActor(actor) {
        const button = this._findPanelButton(actor);
        if (!button || this._spacingActors.has(button))
            return;
        const entry = {
            original: button.get_style() ?? '',
            lastRule: '',
            applied: '',
            applying: false,
        };
        this._spacingActors.set(button, entry);
        button.connectObject(
            'style-changed', () => {
                if (entry.applying || !this._spacingActors?.has(button))
                    return;
                const curr = button.get_style() ?? '';
                if (curr !== entry.applied)
                    entry.original = curr;
                else if (this._spacingRule(button) === entry.lastRule)
                    return;
                this._queueSpacingRefresh(button);
            },
            'notify::height', () => {
                if (!this._spacingActors?.has(button) || !this._isAppsPillButton(button))
                    return;
                if (this._spacingRule(button) !== entry.lastRule)
                    this._setSpacingStyle(button);
            },
            'destroy', () => {
                this._spacingPending?.delete(button);
                this._spacingActors?.delete(button);
            },
            this._spacingOwner);
        this._setSpacingStyle(button);
    }

    _restoreSpacingEntry(button, entry) {
        button.disconnectObject(this._spacingOwner);
        button.set_style(entry.original || null);
        refreshStyleClass(button);
    }

    _unwatchSpacingActor(actor) {
        const button = this._findPanelButton(actor);
        const entry = button ? this._spacingActors?.get(button) : null;
        if (!entry)
            return;
        this._spacingPending?.delete(button);
        this._spacingActors.delete(button);
        this._restoreSpacingEntry(button, entry);
    }

    _applyStatusSpacing() {
        for (const {box} of this._spacingBoxes ?? []) {
            for (const actor of box.get_children()) {
                const button = this._findPanelButton(actor);
                if (!button)
                    continue;
                if (this._spacingActors.has(button))
                    this._setSpacingStyle(button);
                else
                    this._watchSpacingActor(actor);
            }
        }
    }

    _destroyStatusSpacing() {
        if (this._spacingIdle) {
            GLib.Source.remove(this._spacingIdle);
            this._spacingIdle = 0;
        }
        for (const {box, addedId, removedId} of this._spacingBoxes ?? []) {
            box.disconnect(addedId);
            box.disconnect(removedId);
        }
        for (const [button, entry] of this._spacingActors ?? [])
            this._restoreSpacingEntry(button, entry);
        this._spacingPending?.clear();
        this._spacingActors?.clear();
        this._spacingPending = this._spacingActors = this._spacingBoxes = this._spacingOwner = null;
    }

    _initClockIndicator() {
        const dateMenu = Main.panel.statusArea.dateMenu;
        const indicator = dateMenu?._indicator;
        const pad = indicator?.get_parent()?.get_children()
            .find(child => child !== dateMenu._clockDisplay && child !== indicator);
        if (!pad)
            return;
        this._clockIndicator = indicator;
        this._clockIndicatorPad = pad;
        this._clockPadVisibleId = pad.connect('notify::visible', () => {
            if (pad.visible)
                pad.visible = false;
        });
        this._clockPadDestroyId = pad.connect('destroy', () => {
            this._clockPadVisibleId = this._clockPadDestroyId = 0;
            this._clockIndicatorPad = this._clockIndicator = null;
        });
        pad.visible = false;
    }

    _destroyClockIndicator() {
        const pad = this._clockIndicatorPad;
        if (pad) {
            if (this._clockPadVisibleId)
                pad.disconnect(this._clockPadVisibleId);
            if (this._clockPadDestroyId)
                pad.disconnect(this._clockPadDestroyId);
            pad.visible = !!this._clockIndicator?.visible;
        }
        this._clockPadVisibleId = this._clockPadDestroyId = 0;
        this._clockIndicatorPad = this._clockIndicator = null;
    }

    destroy() {
        this._destroyClockIndicator();
        this._destroyStatusSpacing();
        this._destroyPanelPills();
        this._settings = null;
    }
}
