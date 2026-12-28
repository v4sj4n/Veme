import Clutter from 'gi://Clutter';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {findMonitorConstraint, getPointerMonitor} from './display.js';

export class ActiveOverview {
    constructor(settings) {
        this._settings = settings;
        this._targetIndex = null;
        this._forcedIndex = null;
        this._overview = Main.overview._overview;
        this._controls = this._overview?.controls;
        this._layout = this._controls?.layout_manager;
        this._thumbnails = this._controls?._thumbnailsBox;
        this._wsDisplay = this._controls?._workspacesDisplay;
        this._constraint = findMonitorConstraint(this._overview);

        if (!this._constraint || !this._layout || !this._wsDisplay)
            return;

        this._injections = new InjectionManager();
        const search = this._controls._searchController;
        this._injections.overrideMethod(search, '_onStageKeyPress', original => () => {
            if (Main.modalCount <= 1 && !search._searchActive &&
                this._controls.dash.showAppsButton.checked &&
                !this._controls._appDisplay._displayingDialog &&
                search._stageKeyController.get_key()[1] === Clutter.KEY_Escape) {
                Main.overview.hide();
                return Clutter.EVENT_STOP;
            }
            return original.call(search);
        });

        // A touchpad swipe opens the overview without calling show().
        const active = this;
        this._injections.overrideMethod(this._controls, 'gestureBegin', original => function (tracker) {
            active._chooseMonitor();
            return original.call(this, tracker);
        });

        this._origShow = Main.overview.show;
        const show = this._origShow.bind(Main.overview);
        this._show = state => {
            this._chooseMonitor();
            return show(state);
        };
        Main.overview.show = this._show;

        this._origUpdateWorkArea = this._layout._updateWorkAreaBox;
        const updateWorkArea = this._origUpdateWorkArea.bind(this._layout);
        this._updateWorkArea = () => {
            const monitor = this._targetIndex !== null
                ? Main.layoutManager.monitors[this._targetIndex] : null;
            if (!monitor)
                return updateWorkArea();
            const workArea = Main.layoutManager.getWorkAreaForMonitor(monitor.index);
            this._layout._workAreaBox.set_origin(workArea.x - monitor.x, workArea.y - monitor.y);
            this._layout._workAreaBox.set_size(workArea.width, workArea.height);
        };
        this._layout._updateWorkAreaBox = this._updateWorkArea;

        this._origUpdateViews = this._wsDisplay._updateWorkspacesViews;
        const updateViews = this._origUpdateViews.bind(this._wsDisplay);
        this._updateViews = () => {
            if (this._targetIndex === null || !Main.layoutManager.monitors[this._targetIndex])
                return updateViews();
            const savedPrimary = Main.layoutManager.primaryIndex;
            Main.layoutManager.primaryIndex = this._targetIndex;
            try {
                return updateViews();
            } finally {
                Main.layoutManager.primaryIndex = savedPrimary;
            }
        };
        this._wsDisplay._updateWorkspacesViews = this._updateViews;

        this._origSetPrimaryVisible = this._wsDisplay.setPrimaryWorkspaceVisible;
        const setPrimaryVisible = this._origSetPrimaryVisible.bind(this._wsDisplay);
        this._setPrimaryVisible = visible => {
            if (this._targetIndex === null)
                return setPrimaryVisible(visible);
            if (this._wsDisplay._primaryVisible === visible)
                return;
            this._wsDisplay._primaryVisible = visible;
            const view = this._wsDisplay._workspacesViews[this._targetIndex];
            if (view)
                view.visible = visible;
        };
        this._wsDisplay.setPrimaryWorkspaceVisible = this._setPrimaryVisible;

        Main.layoutManager.connectObject('monitors-changed', () => {
            if (this._targetIndex !== null && !Main.layoutManager.monitors[this._targetIndex])
                this._applyMonitor(Main.layoutManager.primaryIndex);
        }, this);
    }

    showOn(index, callback) {
        this._forcedIndex = index;
        try {
            return callback();
        } finally {
            this._forcedIndex = null;
        }
    }

    _chooseMonitor() {
        if (!this._settings.get_boolean('all-displays'))
            this._applyMonitor(Main.layoutManager.primaryIndex);
        else if (!Main.overview._shown)
            this._applyMonitor(this._forcedIndex ?? this._getActiveMonitorIndex());
    }

    _getActiveMonitorIndex() {
        const monitor = getPointerMonitor();
        return monitor ? monitor.index : Main.layoutManager.primaryIndex;
    }

    _applyMonitor(index) {
        if (!this._constraint || !Main.layoutManager.monitors[index])
            return;
        const primaryIndex = Main.layoutManager.primaryIndex;
        if (index === primaryIndex) {
            this._targetIndex = null;
            this._constraint.primary = true;
            this._thumbnails?.setMonitorIndex(primaryIndex);
        } else {
            this._targetIndex = index;
            this._constraint.index = index;
            this._thumbnails?.setMonitorIndex(index);
        }
        this._layout._updateWorkAreaBox();
        this._overview.queue_relayout();
    }

    update(key) {
        if (key === 'all-displays' && !this._settings.get_boolean('all-displays'))
            this._applyMonitor(Main.layoutManager.primaryIndex);
    }

    destroy() {
        this._injections?.clear();
        Main.layoutManager.disconnectObject(this);
        if (this._show && Main.overview.show === this._show)
            Main.overview.show = this._origShow;
        if (this._updateWorkArea && this._layout._updateWorkAreaBox === this._updateWorkArea)
            this._layout._updateWorkAreaBox = this._origUpdateWorkArea;
        if (this._updateViews && this._wsDisplay._updateWorkspacesViews === this._updateViews)
            this._wsDisplay._updateWorkspacesViews = this._origUpdateViews;
        if (this._setPrimaryVisible && this._wsDisplay.setPrimaryWorkspaceVisible === this._setPrimaryVisible)
            this._wsDisplay.setPrimaryWorkspaceVisible = this._origSetPrimaryVisible;
        if (this._constraint) {
            this._targetIndex = null;
            this._constraint.primary = true;
            this._thumbnails?.setMonitorIndex(Main.layoutManager.primaryIndex);
            this._layout?._updateWorkAreaBox();
            this._overview?.queue_relayout();
        }
        this._settings = null;
    }
}
