#!/usr/bin/env python3
"""Build Veme, a Material 3 dark theme for GNOME Shell and GTK."""

import base64
import os
import re
import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio

GRESOURCE_PATH = "/usr/share/gnome-shell/gnome-shell-theme.gresource"
RESOURCE_PREFIX = "/org/gnome/shell/theme"
THEME_NAME = "Veme"
THEME_DIR = os.path.expanduser(f"~/.local/share/themes/{THEME_NAME}")
SHELL_DIR = os.path.join(THEME_DIR, "gnome-shell")
GTK4_DIR = os.path.join(THEME_DIR, "gtk-4.0")
GTK3_DIR = os.path.join(THEME_DIR, "gtk-3.0")

# Map GNOME's stock surfaces to a low-luminance violet tonal palette.
HEX_MAP = {
    "#222226": "#0c0a10",
    "#2e2e33": "#19171e",
    "#333333": "#1b1921",
    "#36363a": "#201d27",
    "#38383b": "#22202a",
    "#39393d": "#23212b",
    "#3a3a3e": "#24222c",
    "#3d3d42": "#15131b",
    "#404045": "#26232e",
    "#414144": "#27252f",
    "#414146": "#27252f",
    "#424247": "#292631",
    "#44444c": "#2a2733",
    "#45454a": "#1a1821",
    "#46464e": "#2c2934",
    "#47474c": "#2c2934",
    "#48484c": "#2e2b36",
    "#4a4a4f": "#302d38",
    "#4a4a50": "#302d38",
    "#4b4b51": "#312e39",
    "#4d4d4d": "#332f3b",
    "#4f4f54": "#36323f",
    "#525256": "#393642",
    "#54545a": "#201d27",
    "#56565c": "#3b3745",
    "#5b5b62": "#342f3b",
    "#606067": "#403b49",
    "#727275": "#685f77",
    "#868689": "#8e879a",
    "#9b9b9d": "#afa8bc",
    "#b2b2b4": "#c9c3d5",
    "#fafafb": "#ebe6f3",
}

RGBA_MAP = [
    (r"rgba\(\s*56\s*,\s*56\s*,\s*59\s*,", "rgba(34, 32, 42,"),
    (r"rgba\(\s*54\s*,\s*54\s*,\s*58\s*,", "rgba(32, 29, 39,"),
    (r"rgba\(\s*46\s*,\s*46\s*,\s*51\s*,", "rgba(25, 23, 30,"),
    (r"rgba\(\s*34\s*,\s*34\s*,\s*38\s*,", "rgba(12, 10, 16,"),
    (r"rgba\(\s*63\s*,\s*63\s*,\s*70\s*,", "rgba(32, 29, 39,"),
    (r"rgba\(\s*80\s*,\s*80\s*,\s*89\s*,", "rgba(43, 40, 53,"),
    (r"rgba\(\s*94\s*,\s*94\s*,\s*105\s*,", "rgba(54, 50, 63,"),
    (r"rgba\(\s*155\s*,\s*155\s*,\s*157\s*,", "rgba(175, 168, 188,"),
]

SHELL_OVERRIDES = """
/* === Veme Style Overrides === */
stage { font-family: Cantarell, sans-serif; }

#panel {
  background-color: #100e14;
  color: #ebe6f3;
  border-bottom: 1px solid rgba(232, 222, 255, 0.06);
}

.popup-menu-content,
.candidate-popup-content {
  border-radius: 24px;
  background-color: #201d27;
  border: 1px solid rgba(232, 222, 255, 0.08);
  box-shadow: 0 6px 18px 0 rgba(0, 0, 0, 0.38);
  color: #ebe6f3;
}

.popup-menu-item {
  border-radius: 16px;
}

.popup-menu-item:hover,
.popup-menu-item:selected,
.popup-menu-item:checked {
  background-color: rgba(232, 222, 255, 0.07);
  color: #ebe6f3;
}

.popup-menu-item:active {
  background-color: rgba(232, 222, 255, 0.11);
  color: #ebe6f3;
}

.popup-separator-menu-item .popup-separator-menu-item-separator {
  background-color: rgba(232, 222, 255, 0.08);
}

.message-list {
  width: 24em;
  border-color: rgba(232, 222, 255, 0.08);
}

.message-view .message {
  margin-bottom: 6px !important;
  border-radius: 20px;
}

.message {
  padding: 5px 8px;
  margin: 0;
  border-radius: 20px;
  background-color: #24212d;
  border: 1px solid rgba(232, 222, 255, 0.09);
  box-shadow: 0 2px 6px 0 rgba(0, 0, 0, 0.26);
  color: #ebe6f3;
}

.message:hover {
  background-color: #302c39;
  border-color: rgba(232, 222, 255, 0.14);
}

.message:active {
  background-color: #292631;
  border-color: rgba(232, 222, 255, 0.16);
}

.message:second-in-stack {
  background-color: #1e1b25;
  border: 1px solid rgba(232, 222, 255, 0.05);
  box-shadow: none;
}

.message:lower-in-stack {
  background-color: #18161e;
  border: 1px solid transparent;
  box-shadow: none;
}

.message .message-header {
  spacing: 5px;
  padding: 0 2px;
  color: #c9c3d5;
  font-size: 0.82em;
}

.message .message-header .message-source-icon {
  icon-size: 0.95em;
}

.message .message-header .message-header-content {
  spacing: 5px;
  min-height: 1.3em;
  padding-bottom: 2px;
}

.message .message-header .message-header-content .message-source-title {
  font-weight: bold;
  color: #c9c3d5;
}

.message .message-header .message-header-content .event-time {
  color: #aca4bc;
  font-size: 0.92em;
  padding-bottom: 0;
}

.message .message-box {
  padding: 2px 2px 3px 2px;
  margin-top: 0;
  spacing: 6px;
}

.message .message-box:first-child {
  margin-top: 4px;
}

.message .message-box .message-icon {
  icon-size: 32px;
}

.message .message-box .message-icon:ltr {
  margin-right: 4px;
}

.message .message-box .message-icon:rtl {
  margin-left: 4px;
}

.message .message-box .message-icon.message-themed-icon {
  background-color: rgba(232, 222, 255, 0.05);
  border: 1px solid rgba(232, 222, 255, 0.08);
  min-width: 32px;
  min-height: 32px;
  icon-size: 1em;
}

.message .message-box .message-content {
  spacing: 2px;
}

.message .message-box .message-content .message-title {
  font-weight: bold;
  font-size: 0.9em;
  color: #ebe6f3;
}

.message .message-box .message-content .message-body {
  font-size: 0.85em;
  color: #d4cde2;
}

.message .message-action-bin {
  padding: 2px 2px 2px 2px;
  spacing: 5px;
}

.notification-banner {
  min-height: 0;
  width: 25em;
  margin: 10px 10px 0 0;
  border-radius: 20px;
  background-color: #24212d;
  border: 1px solid rgba(232, 222, 255, 0.09);
  box-shadow: 0 4px 12px 0 rgba(0, 0, 0, 0.38);
}

.notification-banner:hover {
  background-color: #302c39;
  border-color: rgba(232, 222, 255, 0.14);
}

/* Compact notification action buttons ("Undo", etc.) */
.notification-button {
  color: #eadfff;
  background-color: #493c61;
  border: none;
  border-radius: 999px;
  padding: 5px 12px;
  min-height: 0;
  font-size: 0.88em;
  font-weight: 600;
}

.notification-button:hover {
  background-color: #5b4e74;
}

.notification-button:active {
  background-color: #695a84;
}

.notification-button:focus {
  box-shadow: inset 0 0 0 2px rgba(203, 186, 255, 0.65) !important;
}

/* Subtle borderless close (x) and expand buttons inside notifications */
.message .message-header .message-expand-button,
.message .message-header .message-close-button {
  color: #c9c3d5;
  background-color: transparent;
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 3px;
  margin: 1px;
  icon-size: 13px;
}

.message .message-header .message-expand-button:hover,
.message .message-header .message-close-button:hover {
  color: #ebe6f3;
  background-color: rgba(232, 222, 255, 0.1);
  border-color: transparent;
}

.message .message-header .message-expand-button:active,
.message .message-header .message-close-button:active {
  color: #ffffff;
  background-color: rgba(232, 222, 255, 0.16);
}

.message .message-header .message-expand-button:focus,
.message .message-header .message-close-button:focus {
  box-shadow: inset 0 0 0 2px rgba(203, 186, 255, 0.65) !important;
}

.message-notification-group {
  spacing: 6px;
}

.message-notification-group .message-collapse-button {
  color: #ebe6f3;
  background-color: rgba(232, 222, 255, 0.07);
  border: 2px solid transparent;
  padding: 2px !important;
}

.message-notification-group .message-collapse-button:hover {
  background-color: rgba(232, 222, 255, 0.13);
}

.message-notification-group .message-collapse-button:active {
  background-color: rgba(232, 222, 255, 0.18);
}

.message-media-control {
  padding: 0 12px;
  border-radius: 6px;
}

.message-media-control:hover {
  background-color: rgba(232, 222, 255, 0.08);
}

.message-media-control:active {
  background-color: rgba(232, 222, 255, 0.13);
}

/* Single-row ultra-compact toast banner (icon + single text line + x) */
.veme-compact-banner {
  padding: 7px 10px;
  margin: 10px 10px 0 0;
  min-height: 0;
  width: 25em;
  border-radius: 20px;
  background-color: #24212d;
  border: 1px solid rgba(232, 222, 255, 0.09);
  box-shadow: 0 4px 12px 0 rgba(0, 0, 0, 0.38);
}

.veme-compact-banner .message-box {
  padding: 0;
  margin-top: 0 !important;
  spacing: 8px;
}

.veme-compact-banner .message-box:first-child {
  margin-top: 0 !important;
}

.veme-compact-banner .message-box .message-icon:ltr,
.veme-compact-banner .message-box .message-icon:rtl {
  icon-size: 28px;
  margin-right: 0;
  margin-left: 0;
}

.message.veme-compact-banner .message-box .message-icon.message-themed-icon {
  min-width: 28px;
  min-height: 28px;
  icon-size: 14px;
  border-radius: 999px;
  background-color: #4d3979;
  color: #ede3ff;
  border: 1px solid transparent;
}

.veme-compact-banner .message-box .message-content {
  spacing: 0;
}

.veme-compact-banner .message-box .message-content .message-title,
.veme-compact-banner .message-box .message-content .message-body {
  font-size: 0.94em;
  font-weight: normal;
  color: #f1ecfa;
}

.veme-compact-banner .veme-compact-close {
  color: #c2bbcf;
  background-color: transparent;
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 4px;
  margin: 0;
  icon-size: 13px;
}

.veme-compact-banner .veme-compact-close StIcon {
  icon-size: 13px;
}

.veme-compact-banner .veme-compact-close:hover {
  color: #ebe6f3;
  background-color: rgba(232, 222, 255, 0.12);
}

.veme-compact-banner .veme-compact-close:active {
  color: #ffffff;
  background-color: rgba(232, 222, 255, 0.18);
}

.veme-compact-banner .message-action-bin {
  padding: 5px 0 1px 0;
  spacing: 6px;
}

.veme-compact-banner .notification-buttons-bin {
  spacing: 6px;
}

.veme-compact-banner .message-action-bin * {
  margin: 0;
}

.veme-compact-banner.veme-critical {
  background-color: #3b1b20;
  border-color: rgba(255, 180, 171, 0.52);
}

.message.veme-compact-banner.veme-critical .message-box .message-icon.message-themed-icon {
  color: #ffb4ab;
  background-color: rgba(255, 180, 171, 0.13);
  border-color: rgba(255, 180, 171, 0.28);
}

.modal-dialog {
  border-radius: 28px;
  background-color: #201d27;
  border: 1px solid rgba(232, 222, 255, 0.08);
  box-shadow: 0 12px 30px 0 rgba(0, 0, 0, 0.46);
  color: #ebe6f3;
}

.events-button,
.world-clocks-button,
.weather-button {
  background-color: #292632;
  border: 1px solid rgba(232, 222, 255, 0.07);
  color: #ebe6f3;
}

.events-button:hover,
.world-clocks-button:hover,
.weather-button:hover {
  background-color: #2e2b36;
  border-color: rgba(232, 222, 255, 0.11);
}

.events-button:active,
.world-clocks-button:active,
.weather-button:active {
  background-color: #3a3545;
}

.quick-settings {
  background-color: #1c1923;
  border-radius: 28px;
  padding: 16px;
  border: 1px solid rgba(232, 222, 255, 0.06);
  box-shadow: 0 8px 22px 0 rgba(0, 0, 0, 0.38);
}

.quick-settings .quick-toggle,
.quick-settings .quick-toggle-menu-button {
  background-color: #35303f;
  color: #eae4f4;
}

.quick-settings .quick-toggle:hover,
.quick-settings .quick-toggle-menu-button:hover {
  background-color: #443e50;
}

.quick-settings .quick-toggle:checked,
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked,
.calendar .calendar-day.calendar-today,
.toggle-switch:checked {
  background-color: #cbbaff;
  color: #321c64;
}

.quick-settings .quick-toggle:checked:hover,
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked:hover,
.calendar .calendar-day.calendar-today:hover,
.toggle-switch:checked:hover {
  background-color: #decfff;
  color: #291057;
}

.toggle-switch:checked .handle {
  background-color: #392066;
}

.slider {
  -barlevel-height: 8px;
  -barlevel-active-background-color: #cbbaff;
  -barlevel-background-color: #4d435f;
  color: #eaddff;
}

.modal-dialog .modal-dialog-button-box .modal-dialog-button {
  border-radius: 999px;
  color: #ded1ff;
}

.modal-dialog .modal-dialog-button-box .modal-dialog-button.default {
  color: #321c64;
  background-color: #cbbaff;
}

.quick-toggle,
.quick-toggle-has-menu .quick-toggle-button,
.quick-toggle-has-menu .quick-toggle-menu-button,
.quick-settings-system-item .icon-button,
.quick-settings-system-item .power-item {
  border-color: rgba(232, 222, 255, 0.07);
}

.quick-toggle-menu {
  background-color: #26232e;
  border: 1px solid rgba(232, 222, 255, 0.08);
}

.quick-toggle-menu .header .icon {
  background-color: rgba(232, 222, 255, 0.07);
}

.osd-window {
  background-color: #272330;
  border: 1px solid rgba(232, 222, 255, 0.09);
  box-shadow: 0 12px 28px 0 rgba(0, 0, 0, 0.75);
}

#dash .dash-background {
  background-color: rgba(36, 31, 46, 0.93);
  border: 1px solid rgba(232, 222, 255, 0.17);
  border-radius: 30px;
  padding: 6px 9px;
  margin-bottom: 9px;
  box-shadow: 0 6px 18px 0 rgba(0, 0, 0, 0.48);
}

#dash .dash-item-container .show-apps,
#dash .dash-item-container .overview-tile {
  margin: 0 1px;
  padding-bottom: 9px;
}

#dash .dash-item-container .show-apps .overview-icon,
#dash .dash-item-container .overview-tile .overview-icon {
  padding: 4px;
  background-color: transparent;
}

#dash .dash-item-container .show-apps:hover,
#dash .dash-item-container .overview-tile:hover,
#dash .dash-item-container .show-apps:hover .overview-icon,
#dash .dash-item-container .overview-tile:hover .overview-icon,
#dash .dash-item-container .show-apps:checked .overview-icon,
#dash .dash-item-container .show-apps:checked:hover .overview-icon,
#dash .dash-item-container .overview-tile:hover .overview-icon:hover {
  background-color: transparent !important;
}

#dash .dash-item-container .app-grid-running-dot {
  offset-y: -6px;
  background-color: #cbbaff;
  width: 4px;
  height: 4px;
}

#dash .dash-separator {
  margin: 0 6px 9px;
  background-color: rgba(232, 222, 255, 0.2);
}

.unlock-dialog-notifications-container .message,
.unlock-dialog-notifications-container .unlock-dialog-notification-source {
  background-color: rgba(32, 29, 39, 0.88);
  border: 1px solid rgba(232, 222, 255, 0.08);
  color: #ebe6f3;
}

.unlock-dialog-notifications-container .message.critical {
  background-color: rgba(255, 180, 171, 0.16);
  border-color: rgba(255, 180, 171, 0.35);
}

.switcher-list {
  background-color: #201d27;
  border: 1px solid rgba(232, 222, 255, 0.09);
  box-shadow: 0 16px 40px 2px rgba(0, 0, 0, 0.8);
}

.switcher-list .item-box:selected,
.switcher-list .item-box:hover {
  background-color: rgba(232, 222, 255, 0.08);
}

.search-entry {
  border-radius: 999px;
  background-color: #2b2736;
  border: 1px solid rgba(232, 222, 255, 0.1);
  color: #ebe6f3;
}

.search-entry:hover { background-color: #35303f; }
.search-entry:focus {
  border-color: #cbbaff;
  box-shadow: inset 0 0 0 1px #cbbaff;
}
#overviewGroup { background-color: #100e14; }
#dash .show-apps-icon { color: #dfd2ff; }
.overview-tile:hover { background-color: #383147; }
.overview-tile:focus { box-shadow: inset 0 0 0 2px #cbbaff; }
"""

# Name, normal color, hover color, and a symbol drawn on a 14 px grid.
CONTROLS = (
    ("close", "#ff5f57", "#ff817b", "M4.5 4.5l5 5m0-5l-5 5"),
    ("minimize", "#ff9f0a", "#ffb642", "M4 7h6"),
    ("maximize", "#28c840", "#53db68", "M4.5 4.5h5v5h-5z"),
)


def control_svg(path: str) -> str:
    """Draw a symbol at twice its display size so it stays sharp on HiDPI."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 14 14">'
            f'<path d="{path}" fill="none" stroke="#271d22" stroke-width="1.4" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def window_controls(gtk4: bool) -> str:
    """Keep the same light and glyph geometry on GTK 3 and GTK 4."""
    rules = []
    for action, normal, hover, path in CONTROLS:
        # GTK 4 reads this file through symlinks, so inline the image there.
        # GTK 3 draws nothing for inline images and needs a file instead.
        icon = f"{action}.svg"
        if gtk4:
            icon = "data:image/svg+xml;base64," + base64.b64encode(control_svg(path).encode()).decode()
        button = f"windowcontrols > button.{action}" if gtk4 else f"headerbar button.titlebutton.{action}"
        target = " > image" if gtk4 else ""
        highlight = f"{button}:hover{target}"
        if gtk4:
            highlight += f",\n{button}:focus-visible{target}"
        rules.append(f"""
{button}{target} {{
  background-image: radial-gradient(circle, {normal} 5.75px, transparent 6.75px);
}}

{highlight} {{
  color: transparent;
  background-color: transparent;
  background-image: url("{icon}"),
                    radial-gradient(circle, {hover} 5.75px, transparent 6.75px);
  background-repeat: no-repeat;
  background-position: center;
  background-size: 14px 14px;
}}
""")
    return "".join(rules)


GTK4_CSS = """/* Veme theme for GTK4 / libadwaita */
@media (prefers-color-scheme: dark) {
  :root {
    --window-bg-color: #100e14;
    --window-fg-color: #ebe6f3;

    --view-bg-color: #15131a;
    --view-fg-color: #ebe6f3;

    --headerbar-bg-color: #100e14;
    --headerbar-fg-color: #ebe6f3;
    --headerbar-border-color: rgba(232, 222, 255, 0.08);
    --headerbar-backdrop-color: #100e14;
    --headerbar-shade-color: rgba(232, 222, 255, 0.06);
    --headerbar-darker-shade-color: rgba(0, 0, 0, 0.85);

    --sidebar-bg-color: #15131a;
    --sidebar-fg-color: #eae5f2;
    --sidebar-backdrop-color: #0c0a10;
    --sidebar-border-color: rgba(232, 222, 255, 0.08);
    --sidebar-shade-color: rgba(232, 222, 255, 0.06);

    --secondary-sidebar-bg-color: #0c0a10;
    --secondary-sidebar-fg-color: #eae5f2;
    --secondary-sidebar-backdrop-color: #100e14;
    --secondary-sidebar-border-color: rgba(232, 222, 255, 0.07);
    --secondary-sidebar-shade-color: rgba(232, 222, 255, 0.05);

    --card-bg-color: #201d27;
    --card-fg-color: #ebe6f3;
    --card-shade-color: rgba(0, 0, 0, 0.65);

    --dialog-bg-color: #201d27;
    --dialog-fg-color: #ebe6f3;

    --popover-bg-color: #201d27;
    --popover-fg-color: #ebe6f3;
    --popover-shade-color: rgba(0, 0, 0, 0.72);

    --thumbnail-bg-color: #201d27;
    --thumbnail-fg-color: #ebe6f3;

    --shade-color: rgba(0, 0, 0, 0.55);
    --scrollbar-outline-color: rgba(232, 222, 255, 0.08);
    --border-color: rgba(232, 222, 255, 0.08);

    --accent-color: #cbbaff;
    --accent-bg-color: #cbbaff;
    --accent-fg-color: #321c64;
    --destructive-bg-color: #ffb4ab;
    --destructive-fg-color: #68000b;
  }

  /* Tonal containers and rounded interactive surfaces */
  list.boxed-list,
  .card {
    background-color: #24212d;
    border-radius: 20px;
    box-shadow: none;
  }

  list.boxed-list > row:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
  list.boxed-list > row:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
  button.raised, button.suggested-action, button.destructive-action { border-radius: 999px; }
  popover > contents { border-radius: 18px; }
  .navigation-sidebar > row { border-radius: 999px; }
  switch:checked slider { background-color: #321c64; }

  list.boxed-list > row:not(:last-child) {
    border-bottom-color: rgba(232, 222, 255, 0.07);
  }

  popover > contents,
  window.dialog,
  alertdialog > box {
    box-shadow:
      inset 0 0 0 1px rgba(232, 222, 255, 0.08),
      0 18px 48px rgba(0, 0, 0, 0.85);
  }

  /* Clean borderless window controls (minimize / maximize / close) */
  windowcontrols > button,
  windowcontrols > button:hover,
  windowcontrols > button:active,
  windowcontrols > button:focus,
  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action),
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action),
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action) {
    background-image: none;
    background-color: transparent;
    box-shadow: none;
    border-color: transparent;
  }

  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action):hover,
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action):hover,
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action):hover {
    background-color: rgba(232, 222, 255, 0.14);
  }

  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action):active,
  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action):checked,
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action):active,
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action):checked,
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action):active,
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action):checked {
    background-color: rgba(232, 222, 255, 0.20);
  }

  /* Keep the outer button clear in header bars. */
  headerbar windowcontrols > button,
  headerbar windowcontrols > button:hover,
  headerbar windowcontrols > button:active,
  headerbar windowcontrols > button:checked,
  headerbar windowcontrols > button:focus {
    background-color: transparent;
    box-shadow: none;
  }

  /* Raised content buttons inside boxed lists / dialogs (not headerbar/windowcontrols) */
  list.boxed-list button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action),
  window.dialog button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action),
  button.raised:not(.suggested-action):not(.destructive-action) {
    background-color: rgba(232, 222, 255, 0.06);
    box-shadow: inset 0 0 0 1px rgba(232, 222, 255, 0.09);
  }

  list.boxed-list button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):hover,
  window.dialog button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):hover,
  button.raised:not(.suggested-action):not(.destructive-action):hover {
    background-color: rgba(232, 222, 255, 0.11);
  }

  list.boxed-list button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):active,
  window.dialog button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):active,
  button.raised:not(.suggested-action):not(.destructive-action):active {
    background-color: rgba(232, 222, 255, 0.15);
  }

  /* Sidebar rows */
  .navigation-sidebar > row:selected {
    color: #ede3ff;
    background-color: #493c61;
  }

  .navigation-sidebar > row:hover:not(:selected) {
    background-color: rgba(232, 222, 255, 0.05);
  }
}

/* macOS-style title buttons. Keep the clickable area larger than the light. */
windowcontrols > button {
  min-width: 14px;
  min-height: 18px;
  padding: 0;
  margin: 2px -2px 0;
  background: transparent;
  border: none;
  box-shadow: none;
}

/* Chromium reads caption margins in reverse when placing controls on the right. */
windowcontrols > button.maximize {
  margin-left: 9px;
}

windowcontrols.end > button {
  margin: 0;
}

windowcontrols.end > button.maximize {
  margin-right: 9px;
}

windowcontrols > button > image {
  min-width: 14px;
  min-height: 14px;
  padding: 0;
  margin: 0;
  background-color: transparent;
  border: none;
  border-radius: 100%;
  box-shadow: none;
  color: transparent;
  -gtk-icon-size: 10px;
  -gtk-icon-shadow: none;
}
""" + window_controls(gtk4=True) + """
windowcontrols > button:active > image {
  filter: brightness(0.75);
}
"""

# Apps without libadwaita ignore its color variables, so color GTK's default theme.
GTK4_BASE_CSS = """/* Veme base for GTK 4 apps without libadwaita */
@import url("resource:///org/gtk/libgtk/theme/Default/Default-dark.css");
@import url("../gtk-4.0/gtk.css");

window.background,
headerbar,
.titlebar:not(.default-decoration) {
  background-color: #100e14;
  background-image: none;
  color: #ebe6f3;
}

headerbar {
  border-bottom: 1px solid rgba(232, 222, 255, 0.08);
  box-shadow: none;
}

windowcontrols {
  border-spacing: 3px;
}

.view,
list,
listview,
columnview,
textview text {
  background-color: #15131a;
  color: #ebe6f3;
}

entry,
spinbutton {
  background-color: #19171e;
  border-color: rgba(232, 222, 255, 0.09);
  color: #ebe6f3;
}

popover > contents,
popover > arrow {
  background-color: #201d27;
  border-color: rgba(232, 222, 255, 0.08);
}

button.text-button {
  background-image: none;
  background-color: rgba(232, 222, 255, 0.06);
  border-color: rgba(232, 222, 255, 0.08);
  color: #ebe6f3;
}

button.text-button:hover {
  background-color: rgba(232, 222, 255, 0.11);
}

button.text-button:active,
button.text-button:checked {
  background-color: rgba(232, 222, 255, 0.15);
}
"""

GTK3_CSS = """/* Veme theme for legacy GTK3 applications */
@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css");

@define-color theme_bg_color #100e14;
@define-color theme_fg_color #ebe6f3;
@define-color theme_base_color #15131a;
@define-color theme_text_color #ebe6f3;
@define-color theme_selected_bg_color #cbbaff;
@define-color theme_selected_fg_color #321c64;
@define-color insensitive_bg_color #15131a;
@define-color insensitive_fg_color #8e879a;
@define-color insensitive_base_color #0c0a10;
@define-color theme_unfocused_bg_color #100e14;
@define-color theme_unfocused_fg_color #c9c3d5;
@define-color theme_unfocused_base_color #15131a;
@define-color theme_unfocused_text_color #c9c3d5;
@define-color borders rgba(232, 222, 255, 0.08);
@define-color unfocused_borders rgba(232, 222, 255, 0.06);
@define-color content_view_bg #15131a;

window,
dialog,
.background {
  background-color: #100e14;
  color: #ebe6f3;
}

headerbar,
.titlebar {
  background-image: none;
  background-color: #100e14;
  border-bottom: 1px solid rgba(232, 222, 255, 0.08);
  box-shadow: none;
}

popover,
popover.background,
menu,
.menu {
  background-color: #201d27;
  border: 1px solid rgba(232, 222, 255, 0.08);
}

button:not(.flat):not(.titlebutton):not(.circular) {
  background-image: none;
  background-color: rgba(232, 222, 255, 0.06);
  border-color: rgba(232, 222, 255, 0.08);
  color: #ebe6f3;
}

button:not(.flat):not(.titlebutton):not(.circular):hover {
  background-color: rgba(232, 222, 255, 0.11);
}

button:not(.flat):not(.titlebutton):not(.circular):active,
button:not(.flat):not(.titlebutton):not(.circular):checked {
  background-color: rgba(232, 222, 255, 0.15);
}

headerbar button.titlebutton,
headerbar button.flat {
  background-image: none;
  background-color: transparent;
  border-color: transparent;
  box-shadow: none;
}

headerbar button.titlebutton:hover,
headerbar button.flat:hover {
  background-color: rgba(232, 222, 255, 0.14);
}

headerbar button.titlebutton:active,
headerbar button.flat:active,
headerbar button.flat:checked {
  background-color: rgba(232, 222, 255, 0.20);
}

entry,
textview text,
treeview.view {
  background-color: #19171e;
  color: #ebe6f3;
  border-color: rgba(232, 222, 255, 0.09);
}

list,
listbox,
.view {
  background-color: #15131a;
  color: #ebe6f3;
}

/* Use a centered light while preserving the full title button target. */
headerbar button.titlebutton.minimize,
headerbar button.titlebutton.maximize,
headerbar button.titlebutton.close {
  min-width: 14px;
  min-height: 18px;
  background-repeat: no-repeat;
  background-position: center;
  background-size: 14px 14px;
  padding: 0;
  margin: 0 -2px;
  border: none;
  box-shadow: none;
  background-color: transparent;
  color: transparent;
  -gtk-icon-shadow: none;
}

headerbar button.titlebutton.maximize:last-child {
  margin-right: 10px;
}
""" + window_controls(gtk4=False)


def main() -> None:
    for d in (SHELL_DIR, GTK4_DIR, GTK3_DIR):
        os.makedirs(d, exist_ok=True)

    res = Gio.Resource.load(GRESOURCE_PATH)
    raw_css = res.lookup_data(f"{RESOURCE_PREFIX}/gnome-shell-dark.css", 0).get_data().decode("utf-8")

    hex_pattern = re.compile("|".join(re.escape(k) for k in HEX_MAP), re.IGNORECASE)
    css = hex_pattern.sub(lambda m: HEX_MAP[m.group(0).lower()], raw_css)

    for pat, repl in RGBA_MAP:
        css = re.sub(pat, repl, css)

    css = css.rstrip() + "\n" + SHELL_OVERRIDES

    if css.count("{") != css.count("}"):
        raise ValueError("Unbalanced Shell CSS braces")
    with open(os.path.join(SHELL_DIR, "gnome-shell.css"), "w", encoding="utf-8") as f:
        f.write(css)

    dark_link = os.path.join(SHELL_DIR, "gnome-shell-dark.css")
    if os.path.lexists(dark_link):
        os.unlink(dark_link)
    os.symlink("gnome-shell.css", dark_link)

    for asset in ("calendar-today.svg", "calendar-today-light.svg", "gnome-shell-start.svg", "workspace-placeholder.svg"):
        try:
            data = res.lookup_data(f"{RESOURCE_PREFIX}/{asset}", 0).get_data()
            with open(os.path.join(SHELL_DIR, asset), "wb") as f:
                f.write(data)
        except Exception as e:
            print(f"Warning: skipped {asset}: {e}")

    with open(os.path.join(GTK4_DIR, "gtk.css"), "w", encoding="utf-8") as f:
        f.write(GTK4_CSS)
    gtk4_dark = os.path.join(GTK4_DIR, "gtk-dark.css")
    if os.path.lexists(gtk4_dark):
        os.unlink(gtk4_dark)
    os.symlink("gtk.css", gtk4_dark)

    with open(os.path.join(GTK3_DIR, "gtk.css"), "w", encoding="utf-8") as f:
        f.write(GTK3_CSS)
    gtk3_dark = os.path.join(GTK3_DIR, "gtk-dark.css")
    if os.path.lexists(gtk3_dark):
        os.unlink(gtk3_dark)
    os.symlink("gtk.css", gtk3_dark)

    for action, _, _, path in CONTROLS:
        with open(os.path.join(GTK3_DIR, f"{action}.svg"), "w", encoding="utf-8") as f:
            f.write(control_svg(path))

    # Apps without libadwaita load the selected theme instead of GTK's default,
    # so it must import the default. GTK prefers this folder over gtk-4.0, which
    # is also linked as the user stylesheet and must not reset libadwaita.
    base_dir = os.path.join(THEME_DIR, "gtk-4.2")
    os.makedirs(base_dir, exist_ok=True)
    for name in ("gtk.css", "gtk-dark.css"):
        with open(os.path.join(base_dir, name), "w", encoding="utf-8") as f:
            f.write(GTK4_BASE_CSS)

    index_theme = f"""[Desktop Entry]
Type=X-GNOME-Metatheme
Name={THEME_NAME}
Comment=Veme is a Material 3 inspired dark theme with violet accents and traffic-light window controls.
Encoding=UTF-8

[X-GNOME-Metatheme]
Name={THEME_NAME}
GtkTheme={THEME_NAME}
MetacityTheme={THEME_NAME}
IconTheme=Adwaita
CursorTheme=Adwaita
"""
    with open(os.path.join(THEME_DIR, "index.theme"), "w", encoding="utf-8") as f:
        f.write(index_theme)

    # Symlink ~/.themes/Veme -> ~/.local/share/themes/Veme for legacy tools & Tweaks
    themes_root = os.path.expanduser("~/.themes")
    os.makedirs(themes_root, exist_ok=True)
    legacy_link = os.path.join(themes_root, THEME_NAME)
    if os.path.lexists(legacy_link):
        os.unlink(legacy_link)
    os.symlink(THEME_DIR, legacy_link)

    print(f"Built complete {THEME_NAME} theme (Shell + GTK4/libadwaita + GTK3) at {THEME_DIR}")


if __name__ == "__main__":
    main()
