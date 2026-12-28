import Clutter from 'gi://Clutter';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const BUTTON_CLASSES = [
    'button', 'panel-button', 'popup-menu-item', 'quick-toggle',
    'icon-button', 'overview-tile', 'show-apps',
    'grid-search-result', 'list-search-result',
];

export class HandCursor {
    constructor(settings) {
        this._settings = settings;
        this._cursors = new Map();
        this._lastActor = null;
        this._enabled = settings.get_boolean('hand-cursor');

        // An open menu grabs input away from the stage, but not from its event filters.
        this._filterId = Clutter.Event.add_filter(global.stage, event => {
            // Clutter does not send ENTER to every ancestor when the pointer
            // crosses between siblings, so also check for a new motion target.
            const type = event.type();
            if (this._enabled && (type === Clutter.EventType.ENTER || type === Clutter.EventType.MOTION)) {
                const actor = global.stage.get_event_actor(event);
                if (actor !== this._lastActor?.deref()) {
                    this._lastActor = actor ? new WeakRef(actor) : null;
                    this.apply(actor);
                }
            }
            return Clutter.EVENT_PROPAGATE;
        });

        this._grid = Main.overview._overview.controls.appDisplay;
        this._loadedId = this._grid.connect('view-loaded', () => this._applyAppGrid());
        this._applyAppGrid();
    }

    _applyAppGrid() {
        if (!this._enabled)
            return;
        for (const item of this._grid.getAllItems()) {
            this.apply(item);
            for (const app of item.view?.getAllItems?.() ?? [])
                this.apply(app);
        }
    }

    apply(actor) {
        if (!this._enabled)
            return;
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

    update(key) {
        if (key !== 'hand-cursor')
            return;
        this._enabled = this._settings.get_boolean(key);
        this.reset();
        this._applyAppGrid();
    }

    reset() {
        for (const [actor, {original, id}] of this._cursors) {
            actor.disconnect(id);
            if (actor.cursor_type === Clutter.CursorType.POINTER)
                actor.cursor_type = original;
        }
        this._cursors.clear();
        this._lastActor = null;
    }

    destroy() {
        this._grid.disconnect(this._loadedId);
        Clutter.Event.remove_filter(this._filterId);
        this.reset();
        this._grid = null;
        this._settings = null;
    }
}
