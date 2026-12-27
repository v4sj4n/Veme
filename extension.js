import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Urgency} from 'resource:///org/gnome/shell/ui/messageTray.js';
import {FloatingDock} from './dock.js';
import {Lamp} from './lamp.js';

const THEME_PATH = GLib.build_filenamev([GLib.get_home_dir(), '.local', 'share',
    'themes', 'Veme', 'gnome-shell', 'gnome-shell.css']);

const BUTTON_CLASSES = ['button', 'panel-button', 'popup-menu-item', 'quick-toggle',
    'icon-button', 'overview-tile', 'show-apps', 'grid-search-result', 'list-search-result'];

const CONTROL_ROLES = new Set([
    'quickSettings',
    'a11y',
    'keyboard',
    'dwellClick',
    'screenRecording',
    'screenSharing',
]);

export default class VemeExtension extends Extension {
    enable() {
        if (!Gio.File.new_for_path(THEME_PATH).query_exists(null))
            throw new Error('Missing Veme stylesheet');
        Main.setThemeStylesheet(THEME_PATH);
        Main.loadTheme();

        const settings = this._settings = this.getSettings();
        this._cursors = new Map();
        this._hand = settings.get_boolean('hand-cursor');
        const bin = Main.messageTray._bannerBin;
        this._bin = bin;
        this._oldAlign = bin.x_align;
        const end = bin.get_text_direction() === Clutter.TextDirection.RTL
            ? Clutter.ActorAlign.START : Clutter.ActorAlign.END;
        bin.x_align = end;
        this._added = bin.connect('child-added', (_, banner) => {
            bin.x_align = end;
            this._compact(banner);
        });
        for (const banner of bin.get_children())
            this._compact(banner);

        // Keep Shell's completion callbacks, queue, focus and timeout handling.
        // Only change the visual parameters on this one animation target.
        this._oldEase = bin.ease;
        const ease = bin.ease.bind(bin);
        this._ease = params => {
            if ('opacity' in params || 'y' in params) {
                const showing = params.opacity === 255 || params.y === 0;
                const duration = settings.get_int('banner-duration');
                params = {...params,
                    duration: params.duration === 0 ? 0 : showing ? duration : Math.round(duration * 0.78),
                    mode: showing ? Clutter.AnimationMode.EASE_OUT_CUBIC : Clutter.AnimationMode.EASE_IN_QUAD,
                };
                if ('y' in params) {
                    const distance = 12 * St.ThemeContext.get_for_stage(global.stage).scale_factor;
                    bin.set_scale(1, 1);
                    if (showing && bin.opacity === 0)
                        bin.y = -distance;
                    params.y = showing ? 0 : -distance;
                }
            }
            return ease(params);
        };
        bin.ease = this._ease;

        this._events = global.stage.connect('captured-event', (stage, event) => {
            // Clutter does not send ENTER to every ancestor when the pointer
            // crosses between siblings, so also check for a new motion target.
            if (this._hand && (event.type() === Clutter.EventType.ENTER || event.type() === Clutter.EventType.MOTION)) {
                const actor = stage.get_event_actor(event);
                if (actor !== this._lastActor?.deref()) {
                    this._lastActor = actor ? new WeakRef(actor) : null;
                    this._pointer(actor);
                }
            }
            return Clutter.EVENT_PROPAGATE;
        });
        this._grid = Main.overview._overview.controls.appDisplay;
        this._loaded = this._grid.connect('view-loaded', () => this._appPointers());
        this._appPointers();
        this._initPanelPills();
        this._initStatusSpacing();
        this._initClockIndicator();
        this._dock = new FloatingDock(settings);
        this._lamp = new Lamp(settings, this._dock);
        this._changed = settings.connect('changed', (_, key) => {
            if (key === 'hand-cursor') {
                this._hand = settings.get_boolean(key);
                this._resetPointers();
                this._appPointers();
            }
            if (key === 'status-area-spacing')
                this._applyStatusSpacing();
            this._syncBanner?.();
            this._dock.update(key);
        });
    }

    _appPointers() {
        if (!this._hand) return;
        for (const item of this._grid.getAllItems()) {
            this._pointer(item);
            for (const app of item.view?.getAllItems?.() ?? [])
                this._pointer(app);
        }
    }

    _pointer(actor) {
        if (!this._hand) return;
        for (let a = actor; a; a = a.get_parent()) {
            if (!a.reactive || !(a instanceof St.Widget))
                continue;
            if (!(a instanceof St.Button) && !BUTTON_CLASSES.some(c => a.has_style_class_name(c)))
                continue;
            if (this._cursors.has(a) || a.cursor_type === Clutter.CursorType.POINTER)
                return;
            const original = a.cursor_type;
            if (![Clutter.CursorType.DEFAULT, Clutter.CursorType.INHERIT].includes(original))
                return;
            a.cursor_type = Clutter.CursorType.POINTER;
            const id = a.connect('destroy', () => this._cursors.delete(a));
            this._cursors.set(a, {original, id});
            return;
        }
    }

    _compact(banner) {
        const header = banner._header;
        const row = banner._icon?.get_parent();
        if (!header || !row || !banner.notification || banner.has_style_class_name('veme-compact-banner'))
            return;
        banner.add_style_class_name('veme-compact-banner');
        const close = header.closeButton;
        header.remove_child(close);
        close.add_style_class_name('veme-compact-close');
        close.child.icon_size = 13;
        this._pointer(close);
        row.add_child(close);
        header.hide();
        const content = banner.titleLabel.get_parent();
        for (const actor of [banner._icon, content, close]) {
            actor.y_align = Clutter.ActorAlign.CENTER;
            actor.y_expand = false;
        }

        const sourceIcon = header.get_first_child();
        const syncIcon = () => {
            const icon = banner._icon;
            if (!banner.notification?.gicon)
                icon.gicon = sourceIcon.gicon ?? new Gio.ThemedIcon({name: 'dialog-information-symbolic'});
            icon.visible = true;
        };
        const syncText = () => {
            const hasBody = !!banner._bodyLabel.clutter_text.get_text().trim();
            banner.titleLabel.visible = !hasBody ||
                (!!banner.title && this._settings.get_boolean('show-title'));
            banner._bodyBin.visible = hasBody;
        };
        const syncUrgency = () => {
            if (banner.notification?.urgency === Urgency.CRITICAL)
                banner.add_style_class_name('veme-critical');
            else
                banner.remove_style_class_name('veme-critical');
        };
        const syncActions = () => {
            banner._actionBin.visible = !!banner._buttonBox?.get_n_children();
            for (const button of banner._buttonBox?.get_children() ?? [])
                this._pointer(button);
        };
        const initialStyle = banner.style;
        this._syncBanner = () => {
            const top = this._settings.get_int('banner-top');
            const right = this._settings.get_int('banner-right');
            banner.style = `${initialStyle ?? ''} margin: ${top}px ${right}px 0 0;`;
            syncText();
            syncActions();
            this._pointer(close);
        };
        this._syncBanner();
        syncIcon();
        syncUrgency();
        const owner = close;
        banner.connectObject('notify::body', syncText, 'notify::title', syncText, 'notify::icon', syncIcon, owner);
        banner.notification.connectObject('notify::urgency', syncUrgency,
            'action-added', syncActions, 'action-removed', syncActions, owner);
        const id = banner.connect('destroy', () => {
            this._syncBanner = this._restoreBanner = null;
        });
        this._restoreBanner = () => {
            banner.disconnect(id);
            banner.style = initialStyle;
            banner.disconnectObject(owner);
            banner.notification?.disconnectObject(owner);
            banner.remove_style_class_name('veme-compact-banner');
            banner.remove_style_class_name('veme-critical');
            row.remove_child(close);
            close.remove_style_class_name('veme-compact-close');
            close.child.icon_size = -1;
            header.add_child(close);
            header.show();
            banner.titleLabel.show();
            banner._bodyBin.show();
            banner._icon.visible = !!banner.notification?.gicon;
            banner._actionBin.visible = banner.expanded && !!banner._buttonBox?.get_n_children();
        };

    }

    _isControlItem(child) {
        for (const role of CONTROL_ROLES) {
            if (Main.panel.statusArea[role]?.container === child)
                return true;
        }
        return false;
    }

    _syncPillVisibility(box, hideWhenEmpty = false) {
        const hasVisible = box.get_children().some(child =>
            child.visible && (!child.get_n_children?.() ||
                child.get_children().some(c => c.visible)));
        if (hideWhenEmpty) {
            box.visible = hasVisible;
        } else if (hasVisible) {
            box.add_style_class_name('veme-panel-pill');
        } else {
            box.remove_style_class_name('veme-panel-pill');
        }
    }

    _organizeRightBox() {
        const rightBox = this._rightBox;
        if (!rightBox || !this._appsPill || !this._controlPill)
            return;
        this._organizing = true;
        try {
            for (const child of rightBox.get_children()) {
                if (child === this._appsPill || child === this._controlPill)
                    continue;
                const target = this._isControlItem(child)
                    ? this._controlPill : this._appsPill;
                rightBox.remove_child(child);
                target.add_child(child);
            }
            const children = rightBox.get_children();
            if (children.indexOf(this._appsPill) > children.indexOf(this._controlPill))
                rightBox.set_child_below_sibling(this._appsPill, this._controlPill);
        } finally {
            this._organizing = false;
        }
        this._syncPillVisibility(this._appsPill, true);
        this._syncPillVisibility(this._controlPill, true);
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

    _initPanelPills() {
        this._panelBoxes = [];
        this._rightPills = [];
        this._watchedChildren = new Map();
        this._organizeIdle = 0;
        this._organizing = false;
        const unwatch = child => {
            const inner = this._watchedChildren.get(child);
            if (!this._watchedChildren.has(child))
                return;
            this._watchedChildren.delete(child);
            child.disconnectObject(this);
            inner?.disconnectObject(this);
        };
        const watchChild = (child, sync) => {
            if (!child)
                return;
            unwatch(child);
            const inner = child.get_first_child?.() ?? null;
            this._watchedChildren.set(child, inner);
            child.connectObject('notify::visible', sync,
                'destroy', () => unwatch(child), this);
            inner?.connectObject('notify::visible', sync,
                'destroy', () => {
                    if (this._watchedChildren?.get(child) === inner)
                        this._watchedChildren.set(child, null);
                }, this);
        };
        const watchPillBox = (box, hideWhenEmpty) => {
            const sync = () => this._syncPillVisibility(box, hideWhenEmpty);
            for (const child of box.get_children())
                watchChild(child, sync);
            box.connectObject(
                'child-added', (_, child) => { watchChild(child, sync); sync(); },
                'child-removed', (_, child) => { unwatch(child); sync(); },
                this);
            sync();
        };

        if (Main.panel._leftBox) {
            this._panelBoxes.push(Main.panel._leftBox);
            watchPillBox(Main.panel._leftBox, false);
        }

        const rightBox = Main.panel._rightBox;
        if (rightBox) {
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
            this._organizing = true;
            try {
                rightBox.add_child(this._appsPill);
                rightBox.add_child(this._controlPill);
                for (const child of existing) {
                    const target = this._isControlItem(child)
                        ? this._controlPill : this._appsPill;
                    rightBox.remove_child(child);
                    target.add_child(child);
                }
            } finally {
                this._organizing = false;
            }
            watchPillBox(this._appsPill, true);
            watchPillBox(this._controlPill, true);
            rightBox.connectObject(
                'child-added', (_, child) => {
                    if (this._organizing || child === this._appsPill || child === this._controlPill)
                        return;
                    this._queueOrganizeRightBox();
                },
                this);
        }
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
        this._appsPill = null;
        this._controlPill = null;
        this._rightPills = null;
        this._rightBox = null;
        this._panelBoxes = null;
        this._watchedChildren = null;
    }

    _initStatusSpacing() {
        this._spacingActors = new Map();
        this._spacingPending = new Set();
        this._spacingIdle = 0;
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
        if (!this._appsPill || !button)
            return false;
        const parent = button.get_parent();
        return parent === this._appsPill || parent?.get_parent() === this._appsPill;
    }

    _spacingRule(button) {
        if (this._isAppsPillButton(button) && button.height > 0) {
            const child = button.get_first_child?.();
            const [, childW] = child ? child.get_preferred_width(-1) : [0, 0];
            if (childW > 0 && childW < button.height) {
                const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor || 1;
                const pad = Math.round(((button.height - childW) / 2) / scale * 2) / 2;
                return `-natural-hpadding: ${pad}px; -minimum-hpadding: ${pad}px`;
            }
        }
        const pad = this._settings.get_int('status-area-spacing');
        const minPad = Math.min(pad, 2);
        return `-natural-hpadding: ${pad}px; -minimum-hpadding: ${minPad}px`;
    }

    _setSpacingStyle(button) {
        const rule = this._spacingRule(button);
        const entry = this._spacingActors.get(button);
        if (!entry)
            return;
        const original = entry.original ? `${entry.original}; ` : '';
        const target = `${original}${rule}`;
        entry.lastRule = rule;
        entry.applying = true;
        try {
            button.set_style(target);
            const oldClass = button.get_style_class_name();
            button.set_style_class_name('veme-spacing-refresh');
            button.set_style_class_name(oldClass);
        } finally {
            entry.applying = false;
        }
    }

    _watchSpacingActor(actor) {
        const button = this._findPanelButton(actor);
        if (!button || this._spacingActors.has(button))
            return;
        const entry = {
            original: button.get_style() ?? '',
            lastRule: '',
            applying: false,
            styleId: 0,
            heightId: 0,
            destroyId: 0,
        };
        this._spacingActors.set(button, entry);
        // Use explicit signal IDs so disconnecting never touches _initPanelPills handlers.
        entry.styleId = button.connect('style-changed', () => {
            if (entry.applying || !this._spacingActors?.has(button))
                return;
            const rule = this._spacingRule(button);
            const curr = button.get_style() ?? '';
            if (!curr.includes(rule)) {
                entry.original = curr;
                this._spacingPending.add(button);
                if (!this._spacingIdle) {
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
            }
        });
        entry.heightId = button.connect('notify::height', () => {
            if (!this._spacingActors?.has(button) || !this._isAppsPillButton(button))
                return;
            const rule = this._spacingRule(button);
            if (rule !== entry.lastRule)
                this._setSpacingStyle(button);
        });
        entry.destroyId = button.connect('destroy', () => {
            this._spacingPending?.delete(button);
            this._spacingActors?.delete(button);
        });
        this._setSpacingStyle(button);
    }

    _unwatchSpacingActor(actor) {
        const button = this._findPanelButton(actor);
        if (!button)
            return;
        const entry = this._spacingActors?.get(button);
        if (!entry)
            return;
        this._spacingPending?.delete(button);
        this._spacingActors.delete(button);
        button.disconnect(entry.styleId);
        button.disconnect(entry.heightId);
        button.disconnect(entry.destroyId);
        button.set_style(entry.original || null);
        const oldClass = button.get_style_class_name();
        button.set_style_class_name('veme-spacing-refresh');
        button.set_style_class_name(oldClass);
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
        for (const [button, entry] of this._spacingActors ?? []) {
            button.disconnect(entry.styleId);
            button.disconnect(entry.heightId);
            button.disconnect(entry.destroyId);
            button.set_style(entry.original || null);
            const oldClass = button.get_style_class_name();
            button.set_style_class_name('veme-spacing-refresh');
            button.set_style_class_name(oldClass);
        }
        this._spacingPending?.clear();
        this._spacingActors?.clear();
        this._spacingPending = null;
        this._spacingActors = null;
        this._spacingBoxes = null;
    }

    _initClockIndicator() {
        const dateMenu = Main.panel.statusArea.dateMenu;
        const indicator = dateMenu?._indicator;
        const box = indicator?.get_parent();
        if (!box)
            return;
        const pad = box.get_children().find(child =>
            child !== dateMenu._clockDisplay && child !== indicator);
        if (!pad)
            return;
        this._clockIndicator = indicator;
        this._clockIndicatorPad = pad;
        this._clockPadVisibleId = pad.connect('notify::visible', () => {
            if (pad.visible)
                pad.visible = false;
        });
        this._clockPadDestroyId = pad.connect('destroy', () => {
            this._clockPadVisibleId = 0;
            this._clockPadDestroyId = 0;
            this._clockIndicatorPad = null;
            this._clockIndicator = null;
        });
        pad.visible = false;
    }

    _destroyClockIndicator() {
        const pad = this._clockIndicatorPad;
        const indicator = this._clockIndicator;
        if (pad) {
            if (this._clockPadVisibleId)
                pad.disconnect(this._clockPadVisibleId);
            if (this._clockPadDestroyId)
                pad.disconnect(this._clockPadDestroyId);
            pad.visible = !!indicator?.visible;
        }
        this._clockPadVisibleId = 0;
        this._clockPadDestroyId = 0;
        this._clockIndicatorPad = null;
        this._clockIndicator = null;
    }

    _resetPointers() {
        for (const [actor, {original, id}] of this._cursors) {
            actor.disconnect(id);
            if (actor.cursor_type === Clutter.CursorType.POINTER)
                actor.cursor_type = original;
        }
        this._cursors.clear();
        this._lastActor = null;
    }

    disable() {
        this._settings.disconnect(this._changed);
        this._grid.disconnect(this._loaded);
        global.stage.disconnect(this._events);
        this._resetPointers();
        this._destroyClockIndicator();
        this._destroyStatusSpacing();
        this._destroyPanelPills();
        this._lamp.destroy();
        this._lamp = null;
        this._dock.destroy();
        this._dock = null;
        this._bin.disconnect(this._added);
        if (this._bin.ease === this._ease)
            this._bin.ease = this._oldEase;
        this._bin.x_align = this._oldAlign;
        this._restoreBanner?.();
        this._syncBanner = this._restoreBanner = this._settings = this._grid = null;
        this._bin = this._ease = this._oldEase = null;
        Main.setThemeStylesheet(null);
        Main.loadTheme();
    }
}
