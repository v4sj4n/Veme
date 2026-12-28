import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export function findStatusIndicator(container) {
    for (const indicator of Object.values(Main.panel.statusArea)) {
        if (indicator?.container === container || indicator === container)
            return indicator;
    }
    const first = container.get_first_child?.();
    if (first?.menu)
        return first;
    return container.menu ? container : null;
}

export function mirrorIndicatorActor(source) {
    if (source instanceof St.Icon)
        return mirrorIcon(source);
    if (source instanceof St.Label)
        return mirrorLabel(source);
    if (source instanceof St.Bin)
        return mirrorBin(source);
    if (source instanceof St.BoxLayout)
        return mirrorBox(source);
    return null;
}

function mirrorIcon(source) {
    const icon = new St.Icon({
        style_class: source.get_style_class_name() ?? 'system-status-icon',
        y_align: Clutter.ActorAlign.CENTER,
        visible: source.visible,
    });
    if (source.fallback_icon_name)
        icon.fallback_icon_name = source.fallback_icon_name;

    const syncIcon = () => {
        icon.icon_size = source.icon_size;
        if (source.icon_name)
            icon.icon_name = source.icon_name;
        else
            icon.gicon = source.gicon;
    };
    const syncStyle = () => {
        const cls = source.get_style_class_name() ?? 'system-status-icon';
        if (icon.get_style_class_name() !== cls)
            icon.set_style_class_name(cls);
        const style = source.get_style();
        if (icon.get_style() !== style)
            icon.set_style(style);
    };

    syncIcon();
    syncStyle();
    source.bind_property('visible', icon, 'visible', GObject.BindingFlags.SYNC_CREATE);
    source.bind_property('opacity', icon, 'opacity', GObject.BindingFlags.SYNC_CREATE);
    source.connectObject(
        'notify::gicon', syncIcon,
        'notify::icon-name', syncIcon,
        'notify::icon-size', syncIcon,
        'style-changed', syncStyle,
        icon);
    icon.connect('destroy', () => source.disconnectObject(icon));
    return icon;
}

function mirrorLabel(source) {
    const label = new St.Label({
        style_class: source.get_style_class_name() ?? '',
        y_align: Clutter.ActorAlign.CENTER,
        visible: source.visible,
    });
    label.clutter_text.y_align = Clutter.ActorAlign.CENTER;
    source.bind_property('visible', label, 'visible', GObject.BindingFlags.SYNC_CREATE);
    source.bind_property('text', label, 'text', GObject.BindingFlags.SYNC_CREATE);
    return label;
}

function mirrorBin(source) {
    const bin = new St.Bin({
        style_class: source.get_style_class_name() ?? '',
        y_align: Clutter.ActorAlign.CENTER,
        visible: source.visible,
    });
    source.bind_property('visible', bin, 'visible', GObject.BindingFlags.SYNC_CREATE);
    const child = source.get_child?.();
    const mirrored = child ? mirrorIndicatorActor(child) : null;
    if (mirrored)
        bin.set_child(mirrored);
    return bin;
}

function mirrorBox(source) {
    const box = new St.BoxLayout({
        style_class: source.get_style_class_name() ?? 'panel-status-indicators-box',
        y_align: Clutter.ActorAlign.CENTER,
        visible: source.visible,
    });
    source.bind_property('visible', box, 'visible', GObject.BindingFlags.SYNC_CREATE);
    const rebuild = () => {
        box.destroy_all_children();
        for (const child of source.get_children()) {
            const mirrored = mirrorIndicatorActor(child);
            if (mirrored)
                box.add_child(mirrored);
        }
    };
    rebuild();
    source.connectObject(
        'child-added', rebuild,
        'child-removed', rebuild,
        box);
    box.connect('destroy', () => source.disconnectObject(box));
    return box;
}
