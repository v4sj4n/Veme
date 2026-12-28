import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Graphene from 'gi://Graphene';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const INACTIVE_DOT_SCALE = 0.75;
const lerp = (from, to, amount) => from + (to - from) * amount;
const clamp = value => Math.max(0, Math.min(1, value));

const WorkspaceDot = GObject.registerClass({
    Properties: {
        'expansion': GObject.ParamSpec.double('expansion', null, null,
            GObject.ParamFlags.READWRITE, 0.0, 1.0, 0.0),
        'width-multiplier': GObject.ParamSpec.double('width-multiplier', null, null,
            GObject.ParamFlags.READWRITE, 1.0, 10.0, 1.0),
    },
}, class VemeWorkspaceDot extends Clutter.Actor {
    _init(params = {}) {
        super._init({
            pivot_point: new Graphene.Point({x: 0.5, y: 0.5}),
            ...params,
        });
        this._dot = new St.Widget({
            style_class: 'workspace-dot',
            y_align: Clutter.ActorAlign.CENTER,
            pivot_point: new Graphene.Point({x: 0.5, y: 0.5}),
            request_mode: Clutter.RequestMode.WIDTH_FOR_HEIGHT,
        });
        this.add_child(this._dot);
        this.connect('notify::width-multiplier', () => this.queue_relayout());
        this.connect('notify::expansion', () => {
            this._updateVisuals();
            this.queue_relayout();
        });
        this._updateVisuals();
        this._destroying = false;
    }

    _updateVisuals() {
        const {expansion} = this;
        this._dot.set({
            opacity: lerp(0.50, 1.0, expansion) * 255,
            scale_x: lerp(INACTIVE_DOT_SCALE, 1.0, expansion),
            scale_y: lerp(INACTIVE_DOT_SCALE, 1.0, expansion),
        });
    }

    vfunc_get_preferred_width(forHeight) {
        const factor = lerp(1.0, this.width_multiplier, this.expansion);
        return this._dot.get_preferred_width(forHeight).map(v => Math.round(v * factor));
    }

    vfunc_get_preferred_height(forWidth) {
        return this._dot.get_preferred_height(forWidth);
    }

    vfunc_allocate(box) {
        this.set_allocation(box);
        box.set_origin(0, 0);
        this._dot.allocate(box);
    }

    scaleIn() {
        this.set({scale_x: 0, scale_y: 0});
        this.ease({
            duration: 500,
            mode: Clutter.AnimationMode.EASE_OUT_CUBIC,
            scale_x: 1.0,
            scale_y: 1.0,
        });
    }

    scaleOutAndDestroy() {
        this._destroying = true;
        this.ease({
            duration: 500,
            mode: Clutter.AnimationMode.EASE_OUT_CUBIC,
            scale_x: 0.0,
            scale_y: 0.0,
            onStopped: () => this.destroy(),
        });
    }

    get destroying() {
        return this._destroying;
    }
});

export const WorkspaceIndicators = GObject.registerClass(
class VemeWorkspaceIndicators extends St.BoxLayout {
    _init() {
        super._init();
        this._workspacesAdjustment = Main.createWorkspacesAdjustment(this);
        this._workspacesAdjustment.connectObject(
            'notify::value', () => this._updateExpansion(),
            'notify::upper', () => this._recalculateDots(),
            this);
        for (let i = 0; i < this._workspacesAdjustment.upper; i++)
            this.insert_child_at_index(new WorkspaceDot(), i);
        this._updateExpansion();
    }

    _activeDots() {
        return this.get_children().filter(dot => !dot.destroying);
    }

    _recalculateDots() {
        const active = this._activeDots();
        const target = this._workspacesAdjustment.upper;
        let remaining = Math.abs(active.length - target);
        while (remaining--) {
            if (active.length < target) {
                const dot = new WorkspaceDot();
                this.add_child(dot);
                dot.scaleIn();
            } else {
                active[active.length - remaining - 1].scaleOutAndDestroy();
            }
        }
        this._updateExpansion();
    }

    _updateExpansion() {
        const n = this._activeDots().length;
        const active = this._workspacesAdjustment.value;
        const widthMultiplier = n <= 2 ? 3.625 : n <= 5 ? 3.25 : 2.75;
        this.get_children().forEach((dot, index) => {
            dot.expansion = clamp(1 - Math.abs(index - active));
            dot.width_multiplier = widthMultiplier;
        });
    }
});
