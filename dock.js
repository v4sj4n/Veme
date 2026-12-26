import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Mtk from 'gi://Mtk';
import St from 'gi://St';
import * as Dash from 'resource:///org/gnome/shell/ui/dash.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const scale = () => St.ThemeContext.get_for_stage(global.stage).scale_factor;
const pointer = Clutter.CursorType.POINTER;
const motion = () => St.Settings.get().enable_animations &&
    St.Settings.get().reduced_motion !== St.ReducedMotion.REDUCE;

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
        const icon = new St.Icon({icon_name: 'user-trash', style_class: 'overview-icon'});
        const button = new St.Button({style_class: 'overview-tile', child: icon,
            track_hover: true, can_focus: true});
        button.connect('clicked', () => {
            Gio.AppInfo.launch_default_for_uri_async('trash:///', global.create_app_launch_context(0, -1),
                null, (_, result) => {
                    try {
                        Gio.AppInfo.launch_default_for_uri_finish(result);
                    } catch (error) {
                        Main.notifyError('Could not open Trash', error.message);
                    }
                });
        });
        trash.setChild(button);
        trash.setLabelText('Trash');
        trash.show(false);

        container.add_child(trash);
        this.trash = trash;
        const resize = () => {
            icon.icon_size = dash.iconSize;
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
        this._oldBackgroundPivot = dash._background.get_pivot_point();
        dash._background.set_pivot_point(0.5, 0.5);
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
        this._prepared.set(item, {original, pivot, showLabel, growth: 0});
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

    update() {
        this.divider.visible = this.trash.visible = this.settings.get_boolean('show-trash');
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
        for (const [item, {original, pivot, showLabel}] of this._prepared) {
            item.showLabel = showLabel;
            item.child.cursor_type = original;
            item.child.set_pivot_point(...pivot);
        }
        dash._dashContainer.set_child_at_index(dash._showAppsIcon, -1);
        dash.showAppsButton.cursor_type = this._cursor;
        this.trash.destroy();
        this.divider.destroy();
        this._prepared.clear();
    }
}

export class FloatingDock {
    constructor(settings) {
        this.settings = settings;
        this._windows = new Map();
        this.overview = new DockStyle(Main.overview.dash, null, settings);
        const dash = this.dash = new Dash.Dash();
        dash.connect('destroy', () => { this._destroyed = true; });
        this.style = new DockStyle(dash, this, settings);
        this.edge = new St.Widget({reactive: true, track_hover: true});
        this._shown = false;
        dash.opacity = 0;
        dash.translation_y = 160 * scale();
        Main.layoutManager.addChrome(dash, {affectsStruts: false});
        Main.layoutManager.addChrome(this.edge, {affectsStruts: false});
        dash.showAppsButton.toggle_mode = false;
        dash.showAppsButton.connect('clicked', () => Main.overview.showApps());
        this.edge.connect('notify::hover', () => this.syncVisibility());
        dash.connect('notify::hover', () => this.syncVisibility());
        // Recenter after allocation has finished. Moving the dash during
        // allocation invalidates its layout when apps appear or disappear.
        dash.connect('notify::allocation', () => {
            if (this._placement || this._destroyed) return;
            this._placement = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                this._placement = 0;
                if (!this._destroyed) this._place();
                return GLib.SOURCE_REMOVE;
            });
        });
        dash._box.connect('notify::allocation', () => this._queueGeometry());
        dash._box.connect('child-added', (_, item) => {
            item.connectObject('notify::allocation', () => this._queueGeometry(), dash);
            this._queueGeometry();
        });
        dash._box.connect('child-removed', () => this._queueGeometry());
        Main.layoutManager.connectObject('monitors-changed', () => this._place(), dash);
        global.display.connectObject('in-fullscreen-changed', () => this.syncVisibility(),
            'notify::focus-window', () => this._queueGeometry(), dash);
        Main.overview.connectObject('showing', () => this.syncVisibility(),
            'hidden', () => this.syncVisibility(), dash);
        this.update();
    }

    update(key) {
        if (!key || ['magnification', 'show-trash', 'hand-cursor'].includes(key)) {
            this.overview.update();
            this.style.update();
        }
        this._place();
        this.syncVisibility();
    }

    _place() {
        const m = Main.layoutManager.primaryMonitor;
        if (!m) return;
        const s = scale();
        const d = this.dash;
        d.setMaxSize(m.width - (this.style.trash.visible ? 160 : 88) * s, 84 * s);
        const width = d.width;
        const x = m.x + Math.round((m.width - width) / 2);
        const y = m.y + m.height;
        if (d.x !== x || d.y !== y - d.height)
            d.set_position(x, y - d.height);
        this.edge.set_position(x, y - 2 * s);
        this.edge.set_size(width, 2 * s);
        this._queueGeometry();
    }

    _queueGeometry() {
        if (this._later || this._destroyed) return;
        this._later = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this._later = 0;
            if (!this._destroyed) this._geometry();
            return GLib.SOURCE_REMOVE;
        });
    }

    _geometry() {
        const d = this.dash;
        const live = new Set();
        const enabled = this.settings.get_boolean('desktop-dock') && this.settings.get_boolean('minimize-animation');
        for (const item of enabled ? d._box.get_children() : []) {
            const app = item.child?.app;
            if (!app || !item.has_allocation() || item.animatingOut) continue;
            const [x, y] = item.get_transformed_position();
            const size = d.iconSize * scale();
            const rect = new Mtk.Rectangle({
                x: Math.round(x - item.translation_x + (item.width - size) / 2),
                y: Math.round(y - d.translation_y + (item.height - size - 9 * scale()) / 2),
                width: size, height: size,
            });
            for (const win of app.get_windows()) {
                if (win.skip_taskbar) continue;
                if (!this._windows.has(win)) {
                    const [valid, previous] = win.get_icon_geometry();
                    this._windows.set(win, valid ? previous : null);
                    win.connectObject('unmanaged', () => this._windows.delete(win), d);
                }
                win.set_icon_geometry(rect);
                live.add(win);
            }
        }
        for (const [win, previous] of this._windows) {
            if (live.has(win)) continue;
            win.set_icon_geometry(previous);
            win.disconnectObject(d);
            this._windows.delete(win);
        }
    }

    // Pour windows into the visible icon, or off the screen edge while hidden.
    lampY(icon) {
        const m = Main.layoutManager.primaryMonitor;
        return this._shown || !m ? icon.y : m.y + m.height;
    }

    syncVisibility() {
        if (this._destroyed) return;
        if (this._hideId) {
            GLib.source_remove(this._hideId);
            this._hideId = 0;
        }
        const active = this.settings.get_boolean('desktop-dock') && !Main.overview.visible &&
            !Main.layoutManager.primaryMonitor?.inFullscreen;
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
        this.dash.ease({
            translation_y: show ? 0 : this.dash.height + 40 * scale(),
            opacity: show ? 255 : 0,
            duration: instant || !motion() ? 0 : show ? 215 : 180,
            mode: show ? Clutter.AnimationMode.EASE_OUT_CUBIC : Clutter.AnimationMode.EASE_IN_QUAD,
        });
    }

    destroy() {
        this._destroyed = true;
        if (this._hideId) GLib.source_remove(this._hideId);
        if (this._later) GLib.source_remove(this._later);
        if (this._placement) GLib.source_remove(this._placement);
        for (const [win, previous] of this._windows)
            win.set_icon_geometry(previous);
        this._windows.clear();
        this.overview.destroy();
        this.style.destroy();
        this.edge.destroy();
        this.dash.destroy();
    }
}
