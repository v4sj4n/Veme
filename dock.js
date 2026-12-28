import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Mtk from 'gi://Mtk';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Dash from 'resource:///org/gnome/shell/ui/dash.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {isLight} from './appearance.js';

const scale = () => St.ThemeContext.get_for_stage(global.stage).scale_factor;
// The bare dock glyphs need dark ink on the light dock.
const themedGlyph = name => isLight() ? `${name}-light` : name;
const pointer = Clutter.CursorType.POINTER;
const motion = () => St.Settings.get().enable_animations &&
    St.Settings.get().reduced_motion !== St.ReducedMotion.REDUCE;

function openTrash() {
    Gio.AppInfo.launch_default_for_uri_async('trash:///', global.create_app_launch_context(0, -1),
        null, (_, result) => {
            try {
                Gio.AppInfo.launch_default_for_uri_finish(result);
            } catch (error) {
                Main.notifyError('Could not open Trash', error.message);
            }
        });
}

// Files asks for confirmation and shows the progress.
function emptyTrash() {
    const timestamp = new GLib.Variant('u', global.get_current_time());
    Gio.DBus.session.call('org.gnome.Nautilus', '/org/gnome/Nautilus/FileOperations2',
        'org.gnome.Nautilus.FileOperations2', 'EmptyTrash',
        new GLib.Variant('(ba{sv})', [true, {timestamp}]),
        null, Gio.DBusCallFlags.NONE, -1, null, (connection, result) => {
            try {
                connection.call_finish(result);
            } catch (error) {
                Main.notifyError('Could not empty Trash', error.message);
            }
        });
}

// Use GNOME's own app items, favorites, running indicators, menus and drag handlers.
class DockStyle {
    constructor(dash, desktop, settings) {
        this.settings = settings;
        this.dash = dash;
        this.desktop = desktop;
        this._clip = dash._box.clip_to_allocation;
        dash._box.clip_to_allocation = false;
        const container = dash._dashContainer;
        container.set_child_at_index(dash._showAppsIcon, 0);
        this._cursor = dash.showAppsButton.cursor_type;
        // The overview normally paints window previews after its dash.
        // Keep the enlarged icons above those previews, inside the overview.
        if (!desktop) {
            const parent = dash.get_parent();
            this._originalIndex = parent.get_children().indexOf(dash);
            parent.set_child_above_sibling(dash, null);
        }

        this.divider = new St.Widget({style_class: 'dash-separator', y_align: Clutter.ActorAlign.CENTER});
        container.add_child(this.divider);
        const trash = new Dash.DashItemContainer();
        const trashIcon = new St.Icon({icon_name: themedGlyph('user-trash'), fallback_icon_name: 'user-trash'});
        const icon = new St.Bin({style_class: 'overview-icon', child: trashIcon});
        this._trashBase = {icon: trashIcon, iconSize: dash.iconSize};
        const button = new St.Button({style_class: 'overview-tile', child: icon,
            track_hover: true, can_focus: true});
        button.connect('clicked', openTrash);
        trash.setChild(button);
        trash.setLabelText('Trash');
        trash.show(false);

        container.add_child(trash);
        this.trash = trash;
        this._initTrashMenu(button);
        const resize = () => {
            this._trashBase.iconSize = dash.iconSize;
            this._sizeTexture(this._trashBase);
            this.divider.height = Math.round(dash.iconSize * 0.76 * scale());
        };
        resize();
        this._pointerX = null;
        this._frames = Clutter.Timeline.new_for_actor(dash, 1000);
        this._frames.set_repeat_count(-1);
        this._frames.connect('new-frame', timeline => {
            const dt = Math.min(50, timeline.get_delta());
            if (dt > 0 && this._draw(dt))
                timeline.stop();
        });
        dash.connectObject('icon-size-changed', resize,
            'notify::hover', () => this.zoom(dash.hover ? global.get_pointer()[0] : null),
            'notify::mapped', () => { if (!dash.mapped) this.zoom(null, true); },
            'captured-event', (_, event) => {
                if (event.type() === Clutter.EventType.MOTION)
                    this.zoom(event.get_coords()[0]);
                return Clutter.EVENT_PROPAGATE;
            }, trash);
        this._oldHover = dash.track_hover;
        dash.track_hover = true;
        this._prepared = new Map();
        this._prepare(dash._showAppsIcon);
        this._prepare(trash);
        for (const item of dash._box.get_children())
            this._prepare(item);
        dash._box.connectObject('child-added', (_, item) => this._prepare(item), trash);
        St.ThemeContext.get_for_stage(global.stage).connectObject(
            'notify::scale-factor', () => this._refreshTextures(), trash);
        this._oldBackgroundPivot = dash._background.get_pivot_point();
        dash._background.set_pivot_point(0.5, 0.5);
    }

    _initTrashMenu(button) {
        const menu = new PopupMenu.PopupMenu(button, 0.5, St.Side.BOTTOM);
        menu.actor.hide();
        Main.uiGroup.add_child(menu.actor);
        const manager = new PopupMenu.PopupMenuManager(button);
        manager.addMenu(menu);
        const close = () => {
            if (Main.overview.visible)
                Main.overview.hide();
        };
        menu.addAction('Open', () => {
            close();
            openTrash();
        });
        this._emptyItem = menu.addAction('Empty Trash…', () => {
            close();
            emptyTrash();
        });
        this._emptyItem.setSensitive(false);
        menu.connect('open-state-changed', (_, open) => {
            button[open ? 'add_style_pseudo_class' : 'remove_style_pseudo_class']('active');
            if (this.desktop) {
                this.desktop.menuOpen = open;
                this.desktop.syncVisibility();
            }
        });
        const popup = () => menu.open();
        button.connect('button-press-event', (_, event) => {
            if (event.get_button() !== Clutter.BUTTON_SECONDARY)
                return Clutter.EVENT_PROPAGATE;
            popup();
            return Clutter.EVENT_STOP;
        });
        button.connect('popup-menu', () => {
            popup();
            menu.actor.navigate_focus(null, St.DirectionType.TAB_FORWARD, false);
        });
        Main.overview.connectObject('hiding', () => menu.close(), button);
        this._trashMenu = menu;
    }

    _prepare(item) {
        const button = item.child;
        if (!button || !(button instanceof St.Button) || this._prepared.has(item))
            return;
        const original = button.cursor_type;
        if (this.settings.get_boolean('hand-cursor'))
            button.cursor_type = pointer;
        // Transform the button so the enlarged part is also clickable.
        const pivot = button.get_pivot_point();
        button.set_pivot_point(0.5, 0.92);
        const showLabel = item.showLabel;
        item.label?.hide();
        item.showLabel = () => {};
        const base = item === this.trash ? this._trashBase : button._delegate?.icon;
        const state = {original, pivot, showLabel, base, growth: 0};
        this._prepared.set(item, state);
        // BaseIcon replaces its St.Icon when the dash changes size.
        base?._iconBin?.connectObject('notify::child', () => this._sizeTexture(base), this.trash);
        this._sizeTexture(base);
        item.connectObject('destroy', () => this._prepared.delete(item), this.trash);
        if (this.desktop && button.app) {
            const activate = button.activate.bind(button);
            button.activate = key => {
                const focus = global.display.focus_window;
                const ctrl = Clutter.get_current_event()?.get_state() & Clutter.ModifierType.CONTROL_MASK;
                if (this.settings.get_boolean('click-minimize') &&
                    key === Clutter.BUTTON_PRIMARY && !ctrl && focus?.can_minimize() &&
                    button.app.get_windows().includes(focus))
                    focus.minimize();
                else
                    activate(key);
            };
            button.connectObject('menu-state-changed', (_, open) => {
                this.desktop.menuOpen = open;
                this.desktop.syncVisibility();
            }, this.trash);
        }
    }

    // Request the texture once at peak zoom. Keep the actor at its normal
    // layout size so animation only changes transforms, never reloads icons.
    _sizeTexture(base, restore = false) {
        const icon = base?.icon;
        if (!(icon instanceof St.Icon))
            return;
        if (base === this.dash._showAppsIcon.icon) {
            // Keep Shell's symbolic grid as the fallback outside Veme themes.
            icon.fallback_icon_name = restore ? null : 'view-app-grid-symbolic';
            icon.icon_name = restore ? 'view-app-grid-symbolic' : themedGlyph('veme-show-apps');
        }
        const size = base.iconSize;
        const zoom = restore ? 0 : this.settings.get_int('magnification');
        const side = zoom ? size * scale() : -1;
        icon.set_size(side, side);
        icon.icon_size = Math.ceil(size * (100 + zoom) / 100);
    }

    setTrashFull(full) {
        this._trashFull = full;
        this._emptyItem.setSensitive(full);
        const name = full ? 'user-trash-full' : 'user-trash';
        this._trashBase.icon.set({icon_name: themedGlyph(name), fallback_icon_name: name});
    }

    _refreshTextures() {
        for (const {base} of this._prepared.values())
            this._sizeTexture(base);
    }

    update() {
        this.setTrashFull(this._trashFull ?? false);
        this._refreshTextures();
        for (const [item, {original}] of this._prepared)
            item.child.cursor_type = this.settings.get_boolean('hand-cursor') ? pointer : original;
        this.zoom(null, true);
    }

    zoom(x, instant = false) {
        if (instant || !motion()) {
            this._frames.stop();
            this._pointerX = null;
            this._draw(0);
            return;
        }
        if (this._pointerX === x)
            return;
        this._pointerX = x;
        if (!this._frames.is_playing())
            this._frames.start();
    }

    // Sample one continuous bell curve across the original icon centers.
    // Never feed displaced positions back into the next frame.
    _draw(dt) {
        const dash = this.dash;
        const background = dash._background;
        const items = [dash._showAppsIcon, ...dash._box.get_children(), this.trash];
        const size = dash.iconSize * scale();
        const radius = size * 2.75;
        let x = this._pointerX;
        if (x !== null && background.has_allocation()) {
            const [left] = background.get_transformed_position();
            const [width] = background.get_transformed_size();
            if (x < left || x > left + width)
                x = null;
        }
        const peak = this.settings.get_int('magnification') / 100;
        // Frame-time smoothing keeps a fast pointer responsive without
        // restarting dozens of independent transitions on each motion event.
        const blend = dt === 0 ? 1 : 1 - Math.exp(-dt / (x === null ? 49 : 34));
        let settled = true;
        let extra = 0;
        for (const item of items) {
            const state = this._prepared.get(item);
            if (!state) continue;
            let target = 0;
            if (x !== null && item.visible && item.has_allocation() && !item.animatingOut) {
                const [left] = item.get_transformed_position();
                const center = left - item.translation_x + item.width / 2;
                const distance = Math.min(1, Math.abs(center - x) / radius);
                target = peak * (1 + Math.cos(Math.PI * distance)) / 2;
            }
            state.growth += (target - state.growth) * blend;
            if (Math.abs(target - state.growth) < 0.0008)
                state.growth = target;
            else
                settled = false;
            extra += state.growth * size;
        }

        // Accumulate the extra widths from left to right to preserve gaps.
        let offset = -extra / 2;
        for (const item of items) {
            const state = this._prepared.get(item);
            const growth = state?.growth ?? 0;
            const change = growth * size;
            item.translation_x = offset + change / 2;
            if (state)
                item.child.set_scale(1 + growth, 1 + growth);
            if (item === this.trash)
                this.divider.translation_x = offset;
            offset += change;
        }
        background.scale_x = 1 + extra / Math.max(background.width, 1);
        return settled;
    }

    destroy() {
        this.zoom(null, true);
        const dash = this.dash;
        if (!this.desktop)
            dash.get_parent().set_child_at_index(dash, this._originalIndex);
        dash._background.set_pivot_point(...this._oldBackgroundPivot);
        dash._box.clip_to_allocation = this._clip;
        dash.track_hover = this._oldHover;
        for (const [item, state] of this._prepared) {
            const {original, pivot, showLabel} = state;
            this._sizeTexture(state.base, true);
            item.showLabel = showLabel;
            item.child.cursor_type = original;
            item.child.set_pivot_point(...pivot);
        }
        dash._dashContainer.set_child_at_index(dash._showAppsIcon, -1);
        dash.showAppsButton.cursor_type = this._cursor;
        this._trashMenu.close({animate: false});
        this._trashMenu.destroy();
        this.trash.destroy();
        this.divider.destroy();
        this._prepared.clear();
    }
}

class MonitorDock {
    constructor(monitorIndex, settings, owner) {
        this.monitorIndex = monitorIndex;
        this.settings = settings;
        this._owner = owner;
        const dash = this.dash = new Dash.Dash();
        dash.connect('destroy', () => { this._destroyed = true; });
        // The overview fades its dash back in after a drag, which would show a hidden dock.
        dash._onWindowDragBegin = dash._onWindowDragEnd = () => {};
        this.style = new DockStyle(dash, this, settings);
        this.edge = new St.Widget({reactive: true, track_hover: true});
        this._shown = false;
        this.menuOpen = false;
        dash.opacity = 0;
        dash.translation_y = 160 * scale();
        Main.layoutManager.addChrome(dash, {affectsStruts: false});
        Main.layoutManager.addChrome(this.edge, {affectsStruts: false});
        dash.showAppsButton.toggle_mode = false;
        dash.showAppsButton.connect('clicked', () => {
            if (this._owner.onOverviewAction)
                this._owner.onOverviewAction(this.monitorIndex, () => Main.overview.showApps());
            else
                Main.overview.showApps();
        });
        this.edge.connect('notify::hover', () => this.syncVisibility());
        dash.connect('notify::hover', () => this.syncVisibility());
        // Recenter after allocation has finished. Moving the dash during
        // allocation invalidates its layout when apps appear or disappear.
        dash.connect('notify::allocation', () => {
            if (this._placement || this._destroyed) return;
            this._placement = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                this._placement = 0;
                if (!this._destroyed) this.place();
                return GLib.SOURCE_REMOVE;
            });
        });
        dash._box.connect('notify::allocation', () => this._owner.queueGeometry());
        dash._box.connect('child-added', (_, item) => {
            item.connectObject('notify::allocation', () => this._owner.queueGeometry(), dash);
            this._owner.queueGeometry();
        });
        dash._box.connect('child-removed', () => this._owner.queueGeometry());
        this.update();
    }

    get monitor() {
        return Main.layoutManager.monitors[this.monitorIndex] ?? null;
    }

    update(key) {
        if (!key || ['magnification', 'hand-cursor', 'color-scheme'].includes(key))
            this.style.update();
        this.place();
        this.syncVisibility();
    }

    place() {
        const m = this.monitor;
        if (!m || this._destroyed) return;
        const s = scale();
        const d = this.dash;
        d.setMaxSize(m.width - 160 * s, 84 * s);
        const width = d.width;
        const x = m.x + Math.round((m.width - width) / 2);
        const y = m.y + m.height;
        if (d.x !== x || d.y !== y - d.height)
            d.set_position(x, y - d.height);
        this.edge.set_position(m.x, y - 2 * s);
        this.edge.set_size(m.width, 2 * s);
        this._owner.queueGeometry();
    }

    collectIconRects() {
        const rects = new Map();
        const d = this.dash;
        if (this._destroyed || !d || !d.get_stage())
            return rects;
        const size = d.iconSize * scale();
        for (const item of d._box.get_children()) {
            const app = item.child?.app;
            if (!app || !item.has_allocation() || item.animatingOut) continue;
            const [x, y] = item.get_transformed_position();
            rects.set(app, new Mtk.Rectangle({
                x: Math.round(x - item.translation_x + (item.width - size) / 2),
                y: Math.round(y - d.translation_y + (item.height - size - 9 * scale()) / 2),
                width: size, height: size,
            }));
        }
        return rects;
    }

    // Pour windows into the visible icon, or off the screen edge while hidden.
    lampY(icon) {
        const m = this.monitor;
        return this._shown || !m ? icon.y : m.y + m.height;
    }

    syncVisibility() {
        if (this._destroyed) return;
        if (this._hideId) {
            GLib.source_remove(this._hideId);
            this._hideId = 0;
        }
        const m = this.monitor;
        const active = !!m && this.settings.get_boolean('desktop-dock') &&
            !Main.overview.visible && !m.inFullscreen;
        this.edge.visible = active;
        if (!active) {
            this._show(false, true);
        } else if (!this.settings.get_boolean('autohide') || this.edge.hover || this.dash.hover || this.menuOpen) {
            this._show(true);
        } else if (this._shown) {
            this._hideId = GLib.timeout_add_once(0, this.settings.get_int('hide-delay'), () => {
                this._hideId = 0;
                this._show(false);
            });
        }
    }

    _show(show, instant = false) {
        if (this._shown === show && !instant) return;
        this._shown = show;
        if (!show) this.style.zoom(null, instant);
        // A hidden dock can lie on the display below, where it must not take the pointer.
        if (show) Shell.util_set_hidden_from_pick(this.dash, false);
        this.dash.ease({
            translation_y: show ? 0 : this.dash.height + 40 * scale(),
            opacity: show ? 255 : 0,
            duration: instant || !motion() ? 0 : show ? 215 : 180,
            mode: show ? Clutter.AnimationMode.EASE_OUT_CUBIC : Clutter.AnimationMode.EASE_IN_QUAD,
            onComplete: () => {
                if (!this._destroyed && !this._shown)
                    Shell.util_set_hidden_from_pick(this.dash, true);
            },
        });
    }

    destroy() {
        this._destroyed = true;
        if (this._hideId) GLib.source_remove(this._hideId);
        if (this._placement) GLib.source_remove(this._placement);
        this._hideId = 0;
        this._placement = 0;
        this.style.destroy();
        this.edge.destroy();
        this.dash.destroy();
    }
}

export class FloatingDock {
    constructor(settings, onOverviewAction = null) {
        this.settings = settings;
        this.onOverviewAction = onOverviewAction;
        this._windows = new Map();
        this._docks = new Map();
        this.overview = new DockStyle(Main.overview.dash, null, settings);
        this._trash = Gio.File.new_for_uri('trash:///');
        this._trashFull = false;
        try {
            this._trashMonitor = this._trash.monitor_directory(Gio.FileMonitorFlags.NONE, null);
            this._trashMonitor.connect('changed', () => this._refreshTrash());
        } catch {
            // Some sessions have no GVfs trash backend.
        }
        this._refreshTrash();
        Main.layoutManager.connectObject('monitors-changed', () => {
            // Displays can also move or change size and keep their index.
            this.update();
        }, this);
        global.display.connectObject(
            'in-fullscreen-changed', () => this.syncVisibility(),
            'notify::focus-window', () => this.queueGeometry(),
            'window-entered-monitor', () => this.queueGeometry(),
            this);
        Main.overview.connectObject(
            'showing', () => this.syncVisibility(),
            'hidden', () => this.syncVisibility(),
            this);
        this.update();
    }

    // One asynchronous count for the overview and every display. Ignore stale
    // replies when several items are moved or restored together.
    _refreshTrash() {
        this._trashQuery?.cancel();
        const query = this._trashQuery = new Gio.Cancellable();
        this._trash.query_info_async('trash::item-count', Gio.FileQueryInfoFlags.NONE,
            GLib.PRIORITY_DEFAULT, query, (file, result) => {
                if (query.is_cancelled())
                    return;
                let info;
                try {
                    info = file.query_info_finish(result);
                } catch {
                    return;
                }
                this._trashFull = info.get_attribute_uint32('trash::item-count') > 0;
                this.overview.setTrashFull(this._trashFull);
                for (const dock of this._docks.values())
                    dock.style.setTrashFull(this._trashFull);
            });
    }

    _primaryDock() {
        return this._docks.get(Main.layoutManager.primaryIndex) ??
            this._docks.values().next().value ?? null;
    }

    get dash() {
        return this._primaryDock()?.dash ?? null;
    }

    get style() {
        return this._primaryDock()?.style ?? null;
    }

    get edge() {
        return this._primaryDock()?.edge ?? null;
    }

    _syncMonitors() {
        if (this._destroyed) return;
        const targets = new Set();
        if (this.settings.get_boolean('all-displays')) {
            for (const monitor of Main.layoutManager.monitors)
                targets.add(monitor.index);
        } else if (Main.layoutManager.primaryMonitor) {
            targets.add(Main.layoutManager.primaryIndex);
        }
        for (const [index, dock] of this._docks) {
            if (!targets.has(index)) {
                dock.destroy();
                this._docks.delete(index);
            }
        }
        for (const index of targets) {
            if (!this._docks.has(index)) {
                const dock = new MonitorDock(index, this.settings, this);
                dock.style.setTrashFull(this._trashFull);
                this._docks.set(index, dock);
            }
        }
    }

    update(key) {
        if (!key || ['magnification', 'hand-cursor', 'color-scheme'].includes(key))
            this.overview.update();
        if (!key || key === 'all-displays')
            this._syncMonitors();
        for (const dock of this._docks.values())
            dock.update(key);
        this.queueGeometry();
    }

    queueGeometry() {
        if (this._later || this._destroyed) return;
        this._later = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 50, () => {
            this._later = 0;
            if (!this._destroyed) this._geometry();
            return GLib.SOURCE_REMOVE;
        });
    }

    _geometry() {
        const live = new Set();
        const enabled = this.settings.get_boolean('desktop-dock') &&
            this.settings.get_boolean('minimize-animation');
        const primary = this._primaryDock();
        if (enabled && primary) {
            const rectsByDock = new Map();
            const apps = new Set();
            for (const [index, dock] of this._docks) {
                const rects = dock.collectIconRects();
                rectsByDock.set(index, rects);
                for (const app of rects.keys())
                    apps.add(app);
            }
            for (const app of apps) {
                for (const win of app.get_windows()) {
                    if (win.skip_taskbar) continue;
                    const monIndex = win.get_monitor();
                    const rect = rectsByDock.get(monIndex)?.get(app) ??
                        rectsByDock.get(primary.monitorIndex)?.get(app);
                    if (!rect) continue;
                    if (!this._windows.has(win)) {
                        const [valid, previous] = win.get_icon_geometry();
                        this._windows.set(win, valid ? previous : null);
                        win.connectObject('unmanaged', () => this._windows.delete(win), this);
                    }
                    win.set_icon_geometry(rect);
                    live.add(win);
                }
            }
        }
        for (const [win, previous] of this._windows) {
            if (live.has(win)) continue;
            win.set_icon_geometry(previous);
            win.disconnectObject(this);
            this._windows.delete(win);
        }
    }

    // Pour windows into the visible icon on their monitor, or off the edge while hidden.
    lampY(icon, window) {
        const dock = (window ? this._docks.get(window.get_monitor()) : null) ?? this._primaryDock();
        return dock ? dock.lampY(icon) : icon.y;
    }

    syncVisibility() {
        if (this._destroyed) return;
        for (const dock of this._docks.values())
            dock.syncVisibility();
    }

    destroy() {
        this._destroyed = true;
        this._trashMonitor?.cancel();
        this._trashQuery?.cancel();
        if (this._later) GLib.source_remove(this._later);
        this._later = 0;
        Main.layoutManager.disconnectObject(this);
        global.display.disconnectObject(this);
        Main.overview.disconnectObject(this);
        for (const [win, previous] of this._windows) {
            win.set_icon_geometry(previous);
            win.disconnectObject(this);
        }
        this._windows.clear();
        for (const dock of this._docks.values())
            dock.destroy();
        this._docks.clear();
        this.overview.destroy();
    }
}
