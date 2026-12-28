import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import GObject from 'gi://GObject';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {MediaMessage} from 'resource:///org/gnome/shell/ui/messageList.js';

const EFFECT = 'veme-rounded-cover';

// St rounds an icon's background but not its picture. Matches the placeholder's corners.
const RADIUS = 8;

const RoundedCover = GObject.registerClass(
class VemeRoundedCover extends Clutter.ShaderEffect {
    vfunc_get_static_snippet() {
        return Cogl.Snippet.new(Cogl.SnippetHook.FRAGMENT, `
            uniform vec2 target;
            uniform vec2 cover;
            uniform float radius;
        `, `
            vec2 position = abs(cogl_tex_coord_in[0].xy - 0.5) * target;
            vec2 corner = max(position - cover * 0.5 + radius, 0.0);
            cogl_color_out *= clamp(radius - length(corner) + 0.5, 0.0, 1.0);
        `);
    }

    // Clutter pads the picture, so work in pixels instead of shares of its size.
    vfunc_paint_target(...args) {
        const [ok, width, height] = this.get_target_size();
        if (ok) {
            const scale = this.actor.get_resource_scale();
            this.set_uniform_float('target', 2, [width, height]);
            this.set_uniform_float('cover', 2, [this.actor.width * scale, this.actor.height * scale]);
            this.set_uniform_float('radius', 1, [RADIUS * scale]);
        }
        super.vfunc_paint_target(...args);
    }
});

/** Rounds the album cover of the media controls beside the calendar. */
export class RoundedCovers {
    constructor() {
        this._icons = new Set();
        const round = message => this._round(message._icon);
        this._injections = new InjectionManager();
        this._injections.overrideMethod(MediaMessage.prototype, '_update', original =>
            function () {
                original.call(this);
                round(this);
            });
        // Players that were running before Veme was enabled.
        const visit = actor => {
            if (actor instanceof MediaMessage)
                round(actor);
            else
                actor.get_children().forEach(visit);
        };
        visit(Main.panel.statusArea.dateMenu._messageList);
    }

    _round(icon) {
        if (this._icons.has(icon))
            return;
        this._icons.add(icon);
        icon.add_effect_with_name(EFFECT, new RoundedCover());
        icon.connectObject('destroy', () => this._icons.delete(icon), this);
    }

    destroy() {
        this._injections.clear();
        for (const icon of this._icons) {
            icon.disconnectObject(this);
            icon.remove_effect_by_name(EFFECT);
        }
        this._icons.clear();
    }
}
