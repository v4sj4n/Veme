import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Urgency} from 'resource:///org/gnome/shell/ui/messageTray.js';
import {findMonitorConstraint, getPointerMonitor, withPrimaryMonitor} from './display.js';

function easeParams(params, settings, bin) {
    if (!('opacity' in params) && !('y' in params))
        return params;
    const showing = params.opacity === 255 || params.y === 0;
    const duration = settings.get_int('banner-duration');
    const next = {
        ...params,
        duration: params.duration === 0 ? 0 : showing ? duration : Math.round(duration * 0.78),
        mode: showing ? Clutter.AnimationMode.EASE_OUT_CUBIC : Clutter.AnimationMode.EASE_IN_QUAD,
    };
    if ('y' in next) {
        const distance = 12 * St.ThemeContext.get_for_stage(global.stage).scale_factor;
        bin.set_scale(1, 1);
        if (showing && bin.opacity === 0)
            bin.y = -distance;
        next.y = showing ? 0 : -distance;
    }
    return next;
}

export class CompactNotifications {
    constructor(settings, applyCursor = null) {
        this._settings = settings;
        this._applyCursor = applyCursor;
        const bin = this._bin = Main.messageTray._bannerBin;
        this._oldAlign = bin.x_align;
        const end = bin.get_text_direction() === Clutter.TextDirection.RTL
            ? Clutter.ActorAlign.START : Clutter.ActorAlign.END;
        bin.x_align = end;
        this._addedId = bin.connect('child-added', (_, banner) => {
            bin.x_align = end;
            this._compact(banner);
        });
        for (const banner of bin.get_children())
            this._compact(banner);

        // Keep Shell's completion callbacks, queue, focus and timeout handling.
        this._oldEase = bin.ease;
        const ease = bin.ease.bind(bin);
        this._ease = params => ease(easeParams(params, settings, bin));
        bin.ease = this._ease;
    }

    _syncText(banner) {
        const hasBody = !!banner._bodyLabel.clutter_text.get_text().trim();
        banner.titleLabel.visible = !hasBody ||
            (!!banner.title && this._settings.get_boolean('show-title'));
        banner._bodyBin.visible = hasBody;
    }

    _syncUrgency(banner) {
        if (banner.notification?.urgency === Urgency.CRITICAL)
            banner.add_style_class_name('veme-critical');
        else
            banner.remove_style_class_name('veme-critical');
    }

    _syncActions(banner) {
        banner._actionBin.visible = !!banner._buttonBox?.get_n_children();
        for (const button of banner._buttonBox?.get_children() ?? [])
            this._applyCursor?.(button);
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
        this._applyCursor?.(close);
        row.add_child(close);
        header.hide();

        const content = banner.titleLabel.get_parent();
        for (const actor of [banner._icon, content, close]) {
            actor.y_align = Clutter.ActorAlign.CENTER;
            actor.y_expand = false;
        }

        const sourceIcon = header.get_first_child();
        const syncIcon = () => {
            if (!banner.notification?.gicon)
                banner._icon.gicon = sourceIcon.gicon ?? new Gio.ThemedIcon({name: 'dialog-information-symbolic'});
            banner._icon.visible = true;
        };
        const syncText = () => this._syncText(banner);
        const syncUrgency = () => this._syncUrgency(banner);
        const syncActions = () => this._syncActions(banner);

        const initialStyle = banner.style;
        this._syncBanner = () => {
            const top = this._settings.get_int('banner-top');
            const right = this._settings.get_int('banner-right');
            banner.style = `${initialStyle ?? ''} margin: ${top}px ${right}px 0 0;`;
            syncText();
            syncActions();
            this._applyCursor?.(close);
        };
        this._syncBanner();
        syncIcon();
        syncUrgency();

        banner.connectObject('notify::body', syncText, 'notify::title', syncText, 'notify::icon', syncIcon, close);
        banner.notification.connectObject('notify::urgency', syncUrgency,
            'action-added', syncActions, 'action-removed', syncActions, close);
        const destroyId = banner.connect('destroy', () => {
            this._syncBanner = this._restoreBanner = null;
        });
        this._restoreBanner = () => {
            banner.disconnect(destroyId);
            banner.style = initialStyle;
            banner.disconnectObject(close);
            banner.notification?.disconnectObject(close);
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

    update() {
        this._syncBanner?.();
    }

    destroy() {
        this._bin.disconnect(this._addedId);
        if (this._bin.ease === this._ease)
            this._bin.ease = this._oldEase;
        this._bin.x_align = this._oldAlign;
        this._restoreBanner?.();
        this._syncBanner = this._restoreBanner = null;
        this._bin = this._ease = this._oldEase = null;
        this._settings = this._applyCursor = null;
    }
}

export class ActiveNotifications {
    constructor(settings) {
        this._settings = settings;
        this._targetIndex = null;
        this._tray = Main.messageTray;
        this._constraint = findMonitorConstraint(this._tray);
        if (!this._constraint)
            return;

        this._origShowNotification = this._tray._showNotification;
        const showNotification = this._origShowNotification.bind(this._tray);
        this._showNotification = () => {
            this._applyMonitor(this._settings.get_boolean('all-displays')
                ? getPointerMonitor() : Main.layoutManager.primaryMonitor);
            return showNotification();
        };
        this._tray._showNotification = this._showNotification;

        this._origUpdateState = this._tray._updateState;
        const updateState = this._origUpdateState.bind(this._tray);
        this._updateState = () => {
            if (!this._settings.get_boolean('all-displays') || this._tray._banner)
                return updateState();
            return withPrimaryMonitor(getPointerMonitor(), updateState);
        };
        this._tray._updateState = this._updateState;

        Main.layoutManager.connectObject('monitors-changed', () => {
            if (this._targetIndex !== null && !Main.layoutManager.monitors[this._targetIndex])
                this._applyMonitor(Main.layoutManager.primaryMonitor);
        }, this);
    }

    _applyMonitor(monitor) {
        if (!this._constraint || !monitor)
            return;
        if (monitor.index === Main.layoutManager.primaryIndex) {
            this._targetIndex = null;
            this._constraint.primary = true;
        } else {
            this._targetIndex = monitor.index;
            this._constraint.index = monitor.index;
        }
    }

    update(key) {
        if (key === 'all-displays' && !this._settings.get_boolean('all-displays'))
            this._applyMonitor(Main.layoutManager.primaryMonitor);
    }

    destroy() {
        Main.layoutManager.disconnectObject(this);
        if (this._showNotification && this._tray._showNotification === this._showNotification)
            this._tray._showNotification = this._origShowNotification;
        if (this._updateState && this._tray._updateState === this._updateState)
            this._tray._updateState = this._origUpdateState;
        if (this._constraint) {
            this._targetIndex = null;
            this._constraint.primary = true;
        }
        this._settings = null;
    }
}
