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
        this._dock = new FloatingDock(settings);
        this._lamp = new Lamp(settings, this._dock);
        this._changed = settings.connect('changed', (_, key) => {
            if (key === 'hand-cursor') {
                this._hand = settings.get_boolean(key);
                this._resetPointers();
                this._appPointers();
            }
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
