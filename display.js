import Mtk from 'gi://Mtk';
import St from 'gi://St';
import * as LayoutManager from 'resource:///org/gnome/shell/ui/layout.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export function getPointerMonitor() {
    const [x, y] = global.get_pointer();
    const rect = new Mtk.Rectangle({x, y, width: 1, height: 1});
    const index = global.display.get_monitor_index_for_rect(rect);
    if (index >= 0 && index < Main.layoutManager.monitors.length)
        return Main.layoutManager.monitors[index];
    const current = global.display.get_current_monitor();
    if (current >= 0 && current < Main.layoutManager.monitors.length)
        return Main.layoutManager.monitors[current];
    return Main.layoutManager.primaryMonitor;
}

export function withPrimaryMonitor(monitor, fn) {
    if (!monitor)
        return fn();
    const saved = Main.layoutManager.primaryMonitor;
    if (saved === monitor)
        return fn();
    Main.layoutManager.primaryMonitor = monitor;
    try {
        return fn();
    } finally {
        Main.layoutManager.primaryMonitor = saved;
    }
}

export function findMonitorConstraint(actor) {
    return actor?.get_constraints()
        .find(c => c instanceof LayoutManager.MonitorConstraint) ?? null;
}

export function hasVisibleChildren(box) {
    return box.get_children().some(child =>
        child.visible && (!child.get_n_children?.() ||
            child.get_children().some(c => c.visible)));
}

export function syncPillVisibility(box, hideWhenEmpty = false) {
    const visible = hasVisibleChildren(box);
    if (hideWhenEmpty)
        box.visible = visible;
    else if (visible)
        box.add_style_class_name('veme-panel-pill');
    else
        box.remove_style_class_name('veme-panel-pill');
}

export function spacingRule(settings) {
    const pad = settings.get_int('status-area-spacing');
    const minPad = Math.min(pad, 2);
    return `-natural-hpadding: ${pad}px; -minimum-hpadding: ${minPad}px`;
}

export function squareIconPaddingRule(button) {
    if (!button || button.height <= 0)
        return null;
    const child = button.get_first_child?.();
    const [, childW] = child ? child.get_preferred_width(-1) : [0, 0];
    if (childW <= 0 || childW >= button.height)
        return null;
    const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor || 1;
    const pad = Math.round(((button.height - childW) / 2) / scale * 2) / 2;
    return `-natural-hpadding: ${pad}px; -minimum-hpadding: ${pad}px`;
}

export function refreshStyleClass(widget) {
    const oldClass = widget.get_style_class_name();
    widget.set_style_class_name('veme-spacing-refresh');
    widget.set_style_class_name(oldClass);
}
