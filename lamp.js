import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const clamp = value => Math.max(0, Math.min(1, value));
const mix = (from, to, amount) => from + (to - from) * amount;
const ease = value => 0.5 - 0.5 * Math.cos(Math.PI * value);
const phaseLength = distance => Math.trunc(Math.log(distance / 2 + 1)) * 50;

// Follow the macOS Genie geometry and timing. The sides bend into a cosine
// funnel while the window slides down it, and each row disappears at the slot.
// The bend finishes as the bottom edge arrives. Based on the Dock analysis at
// https://www.raphaelsalaja.com/work/genie
const LampEffect = GObject.registerClass(
class VemeLampEffect extends Clutter.OffscreenEffect {
    // Both rectangles are relative to the picture, which includes window shadows.
    _init(frame, slot) {
        super._init();
        this._frame = frame;
        this._slot = slot;
        const bottom = frame.y + frame.height;
        const gap = Math.max(0, slot.y - bottom);
        const overlap = Math.max(0, bottom - slot.y);
        const sideways = (Math.abs(slot.x - frame.x) +
            Math.abs(slot.x + slot.width - frame.x - frame.width)) / 8;
        this._travel = slot.y;
        const bend = phaseLength(Math.max(sideways, overlap * 2));
        this._slideLength = Math.max(50, phaseLength(this._travel));
        const reach = this._slideLength * Math.acos(1 - 2 * gap / this._travel) / Math.PI;
        this._bendLength = Math.max(bend, reach, 1);
        this._lead = Math.max(bend - reach, 0);
        this.setProgress(0);
    }

    setProgress(progress) {
        this.progress = progress;
        const along = (this._slideLength + this._lead) * progress;
        this._bent = ease(clamp(along / this._bendLength));
        this._slid = this._travel * ease(clamp((along - this._lead) / this._slideLength));
        this.queue_repaint();
    }

    // The funnel reaches outside the picture, so do not clip to its bounds.
    vfunc_modify_paint_volume() {
        return false;
    }

    // Draw one-pixel rows, each with its own width. Clutter's DeformEffect
    // skipped frames here and bends straight lines between its triangles.
    vfunc_paint_target(node) {
        const pipeline = this.get_pipeline();
        const [ok, textureWidth, textureHeight] = this.get_target_size();
        if (!pipeline || !ok)
            return;
        const {_frame: frame, _slot: slot} = this;
        const {width, height} = this.actor;
        const scale = this.actor.get_resource_scale();
        const right = width * scale / textureWidth;
        const bottom = scale / textureHeight;
        // A window behind the dock retreats to the slot instead of being cut off.
        const edge = mix(Math.max(height, slot.y), slot.y, this._bent);
        const end = Math.min(height + this._slid, edge);
        const step = 1 / scale;
        const strip = Clutter.PipelineNode.new(pipeline);
        node.add_child(strip);
        // Add rows one by one. The binding for add_texture_rectangles() passes
        // the number of floats as the number of rectangles and reads too far.
        const row = new Clutter.ActorBox();
        for (let y = this._slid; y < end; y += step) {
            const next = Math.min(y + step, end);
            const bend = this._bent * ease(clamp((y - frame.y) / (slot.y - frame.y)));
            const x1 = mix(0, slot.x - frame.x / frame.width * slot.width, bend);
            const x2 = mix(width, slot.x + (width - frame.x) / frame.width * slot.width, bend);
            row.set_origin(x1 * scale, y * scale);
            row.set_size((x2 - x1) * scale, (next - y) * scale);
            strip.add_texture_rectangle(row, 0, (y - this._slid) * bottom,
                right, (next - this._slid) * bottom);
        }
    }
});

export class Lamp {
    constructor(settings, dock) {
        this._settings = settings;
        this._dock = dock;
        this._running = new Map();
        // GNOME's handlers run first and decide whether a window should animate.
        global.window_manager.connectObject(
            'minimize', (_, actor) => this._start(actor, true),
            'unminimize', (_, actor) => this._start(actor, false),
            'kill-window-effects', (_, actor) => {
                const progress = this._running.get(actor)?.effect.progress;
                if (progress !== undefined)
                    this._interrupted = {actor, progress, time: GLib.get_monotonic_time()};
                this._clear(actor);
            },
            'destroy', (_, actor) => this._clear(actor), this);
    }

    _start(actor, minimizing) {
        const pending = minimizing ? Main.wm._minimizing : Main.wm._unminimizing;
        const window = actor.meta_window;
        if (!pending.has(actor) || !this._settings.get_boolean('minimize-animation') ||
            !this._settings.get_boolean('lamp-effect') || window.is_monitor_sized() ||
            St.Settings.get().reduced_motion === St.ReducedMotion.REDUCE)
            return;
        const [valid, icon] = window.get_icon_geometry();
        if (!valid)
            return;
        const rect = window.get_buffer_rect();
        const bounds = window.get_frame_rect();
        const frame = {x: bounds.x - rect.x, y: bounds.y - rect.y,
            width: bounds.width, height: bounds.height};
        const slot = {x: icon.x - rect.x, y: this._dock.lampY(icon, window) - rect.y, width: icon.width};
        // The funnel needs room below the top edge. Keep GNOME's animation otherwise.
        if (slot.y - frame.y < icon.height)
            return;

        // Replace GNOME's transition without reporting that it has finished.
        pending.delete(actor);
        actor.remove_all_transitions();
        pending.add(actor);
        this._clear(actor);
        actor.set_scale(1, 1);
        actor.set_position(rect.x, rect.y);
        actor.opacity = 255;
        const finish = () => {
            if (minimizing)
                Main.wm._minimizeWindowDone(global.window_manager, actor);
            else
                Main.wm._unminimizeWindowDone(global.window_manager, actor);
            this._clear(actor);
        };

        // Pour a still picture, so the app cannot redraw halfway through.
        let content = null;
        try {
            content = actor.paint_to_content(null);
        } catch (error) {
            console.warn(`Veme: could not capture the window: ${error.message}`);
        }
        if (!content) {
            finish();
            return;
        }
        actor.opacity = 0;
        const picture = new Clutter.Actor({content, x: rect.x, y: rect.y,
            width: rect.width, height: rect.height});
        actor.get_parent().insert_child_above(picture, actor);

        // Mutter ends the old animation just before starting the opposite one.
        // Continue from the same shape when that happens.
        const to = minimizing ? 1 : 0;
        const from = this._interrupted?.actor === actor &&
            GLib.get_monotonic_time() - this._interrupted.time < 20000
            ? this._interrupted.progress : 1 - to;
        this._interrupted = null;
        const effect = new LampEffect(frame, slot);
        effect.setProgress(from);
        picture.add_effect(effect);
        const timeline = Clutter.Timeline.new_for_actor(picture,
            Math.max(1, Math.abs(to - from) * this._settings.get_int('lamp-duration')));
        this._running.set(actor, {effect, picture, timeline, finish});
        timeline.connect('new-frame', () => {
            effect.setProgress(mix(from, to, timeline.get_progress()));
        });
        timeline.connect('completed', finish);
        timeline.start();
    }

    _clear(actor) {
        const state = this._running.get(actor);
        if (!state)
            return;
        this._running.delete(actor);
        state.timeline.stop();
        state.picture.destroy();
        actor.opacity = 255;
    }

    destroy() {
        global.window_manager.disconnectObject(this);
        this._interrupted = null;
        for (const {finish} of [...this._running.values()])
            finish();
    }
}
