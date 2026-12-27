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

# Map GNOME's stock surfaces to a low-luminance Aqua Splash tonal palette.
HEX_MAP = {
    "#222226": "#0b0f0f",
    "#2e2e33": "#171e1e",
    "#333333": "#192121",
    "#36363a": "#1d2727",
    "#38383b": "#202a2a",
    "#39393d": "#212b2b",
    "#3a3a3e": "#222c2c",
    "#3d3d42": "#131a1b",
    "#404045": "#232e2e",
    "#414144": "#252f2f",
    "#414146": "#252f2f",
    "#424247": "#263131",
    "#44444c": "#273333",
    "#45454a": "#182121",
    "#46464e": "#293434",
    "#47474c": "#293434",
    "#48484c": "#2b3636",
    "#4a4a4f": "#2d3838",
    "#4a4a50": "#2d3838",
    "#4b4b51": "#2e3939",
    "#4d4d4d": "#2f3b3b",
    "#4f4f54": "#323e3f",
    "#525256": "#364242",
    "#54545a": "#1d2727",
    "#56565c": "#374445",
    "#5b5b62": "#2f3b3b",
    "#606067": "#3b4849",
    "#727275": "#5f7677",
    "#868689": "#87999a",
    "#9b9b9d": "#a8bbbc",
    "#b2b2b4": "#c3d4d5",
    "#fafafb": "#e7f2f2",
}

RGBA_MAP = [
    (r"rgba\(\s*56\s*,\s*56\s*,\s*59\s*,", "rgba(32, 42, 42,"),
    (r"rgba\(\s*54\s*,\s*54\s*,\s*58\s*,", "rgba(29, 39, 39,"),
    (r"rgba\(\s*46\s*,\s*46\s*,\s*51\s*,", "rgba(23, 30, 30,"),
    (r"rgba\(\s*34\s*,\s*34\s*,\s*38\s*,", "rgba(11, 15, 15,"),
    (r"rgba\(\s*63\s*,\s*63\s*,\s*70\s*,", "rgba(29, 39, 39,"),
    (r"rgba\(\s*80\s*,\s*80\s*,\s*89\s*,", "rgba(40, 52, 53,"),
    (r"rgba\(\s*94\s*,\s*94\s*,\s*105\s*,", "rgba(50, 62, 63,"),
    (r"rgba\(\s*155\s*,\s*155\s*,\s*157\s*,", "rgba(168, 187, 188,"),
]

SHELL_OVERRIDES = """
/* === Veme Style Overrides === */
stage { font-family: Cantarell, sans-serif; }

#panel {
  background-color: transparent;
  color: #e7f2f2;
  border-bottom: none;
  box-shadow: none;
}

#panel.unlock-screen,
#panel.login-screen {
  background-color: transparent;
}

#panel .veme-panel-pill {
  background-color: rgba(32, 44, 45, 0.88);
  border: 1px solid rgba(210, 238, 240, 0.16);
  border-radius: 999px;
  box-shadow: 0 3px 12px 0 rgba(0, 0, 0, 0.42);
  margin: 3px 0;
  padding: 0 2px;
  spacing: 2px;
}

#panelLeft.veme-panel-pill {
  margin-left: 8px;
}

#panelRight.veme-panel-right {
  background-color: transparent;
  border: none;
  box-shadow: none;
  margin: 0 8px 0 0;
  padding: 0;
  spacing: 6px;
}

#panelRight .veme-right-pill {
  padding: 0 4px;
  spacing: 0;
}

#panelRight .veme-apps-pill {
  padding: 0;
  spacing: 0;
}

#panelRight .veme-right-pill .panel-button {
  -natural-hpadding: 4px;
  -minimum-hpadding: 2px;
  border-width: 1px;
}

#panelRight .veme-right-pill .panel-button .appindicator-icon,
#panelRight .veme-right-pill .panel-button .tray-icon {
  margin: 0;
  padding: 0;
}

#panelRight .veme-right-pill .panel-button .appindicator-box {
  spacing: 0;
}

#panel.unlock-screen .veme-panel-pill,
#panel.login-screen .veme-panel-pill {
  background-color: transparent;
  border-color: transparent;
  box-shadow: none;
  margin: 0;
  padding: 0;
}

#panel.unlock-screen #panelRight.veme-panel-right,
#panel.login-screen #panelRight.veme-panel-right {
  margin: 0;
  spacing: 0;
}

#panel .veme-panel-pill .panel-button {
  border: 2px solid transparent;
  border-radius: 999px;
  color: #e7f2f2;
  -natural-hpadding: 10px;
  -minimum-hpadding: 6px;
}

#panel .veme-panel-pill .panel-button:focus,
#panel .veme-panel-pill .panel-button:hover {
  box-shadow: inset 0 0 0 100px rgba(210, 238, 240, 0.12);
}

#panel .veme-panel-pill .panel-button:active,
#panel .veme-panel-pill .panel-button:checked {
  box-shadow: inset 0 0 0 100px rgba(133, 206, 209, 0.22);
}

#panel .veme-panel-pill .panel-button:active:hover,
#panel .veme-panel-pill .panel-button:checked:hover {
  box-shadow: inset 0 0 0 100px rgba(133, 206, 209, 0.28);
}

#panel .veme-panel-pill .panel-button.screen-recording-indicator {
  box-shadow: inset 0 0 0 100px #c01c28;
  color: #fafafb;
}

#panel .veme-panel-pill .panel-button.screen-recording-indicator:focus,
#panel .veme-panel-pill .panel-button.screen-recording-indicator:hover {
  box-shadow: inset 0 0 0 100px #d61f2d;
}

#panel .veme-panel-pill .panel-button.screen-recording-indicator:active,
#panel .veme-panel-pill .panel-button.screen-recording-indicator:checked {
  box-shadow: inset 0 0 0 100px #e02a37;
}

#panel .veme-panel-pill .panel-button.screen-sharing-indicator {
  box-shadow: inset 0 0 0 100px #ff7800;
  color: #fafafb;
}

#panel .veme-panel-pill .panel-button.screen-sharing-indicator:focus,
#panel .veme-panel-pill .panel-button.screen-sharing-indicator:hover {
  box-shadow: inset 0 0 0 100px #ff861a;
}

#panel .veme-panel-pill .panel-button.screen-sharing-indicator:active,
#panel .veme-panel-pill .panel-button.screen-sharing-indicator:checked {
  box-shadow: inset 0 0 0 100px #ff902e;
}

#panel .veme-panel-pill .panel-button .system-status-icon {
  padding: 0 4px;
  margin: 0 2px;
}

#panel .veme-panel-pill .panel-button .panel-status-indicators-box {
  spacing: 5px;
}

#panel .veme-panel-pill .panel-button .panel-status-indicators-box > .system-status-icon {
  padding: 0;
}

#panel .veme-panel-pill .panel-button.clock-display {
  border-width: 0;
  -natural-hpadding: 0;
  -minimum-hpadding: 0;
}

#panel .veme-panel-pill .panel-button.clock-display .clock {
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 0 4px;
}

#panel .veme-panel-pill .panel-button.clock-display:focus .clock,
#panel .veme-panel-pill .panel-button.clock-display:hover .clock {
  box-shadow: inset 0 0 0 100px rgba(210, 238, 240, 0.12);
}

#panel .veme-panel-pill .panel-button.clock-display:active .clock,
#panel .veme-panel-pill .panel-button.clock-display:checked .clock {
  box-shadow: inset 0 0 0 100px rgba(133, 206, 209, 0.22);
}

#panel .veme-panel-pill .panel-button.clock-display:active .clock:hover,
#panel .veme-panel-pill .panel-button.clock-display:checked .clock:hover {
  box-shadow: inset 0 0 0 100px rgba(133, 206, 209, 0.28);
}

#panel #panelCenter .panel-button.clock-display {
  -natural-hpadding: 0;
  -minimum-hpadding: 0;
}

#panel #panelCenter .panel-button.clock-display .clock-display-box {
  transition-duration: 150ms;
  background-color: rgba(32, 44, 45, 0.88);
  border: 1px solid rgba(210, 238, 240, 0.16);
  border-radius: 999px;
  box-shadow: 0 3px 12px 0 rgba(0, 0, 0, 0.42);
  margin: 3px 0;
  padding: 0 7px;
  spacing: 3px;
  color: #e7f2f2;
}

#panel #panelCenter .panel-button.clock-display:focus .clock-display-box,
#panel #panelCenter .panel-button.clock-display:hover .clock-display-box {
  background-color: rgba(43, 59, 59, 0.92);
  border-color: rgba(210, 238, 240, 0.22);
  box-shadow: 0 3px 12px 0 rgba(0, 0, 0, 0.42);
}

#panel #panelCenter .panel-button.clock-display:active .clock-display-box,
#panel #panelCenter .panel-button.clock-display:checked .clock-display-box {
  background-color: rgba(50, 69, 70, 0.95);
  border-color: rgba(133, 206, 209, 0.32);
  box-shadow: 0 3px 12px 0 rgba(0, 0, 0, 0.42);
}

#panel #panelCenter .panel-button.clock-display .clock,
#panel #panelCenter .panel-button.clock-display:focus .clock,
#panel #panelCenter .panel-button.clock-display:hover .clock,
#panel #panelCenter .panel-button.clock-display:active .clock,
#panel #panelCenter .panel-button.clock-display:checked .clock,
#panel #panelCenter .panel-button.clock-display:active .clock:hover,
#panel #panelCenter .panel-button.clock-display:checked .clock:hover {
  background-color: transparent;
  border: none;
  border-radius: 0;
  box-shadow: none;
  margin: 0;
  padding: 0;
}

#panel #panelCenter .panel-button.clock-display .messages-indicator {
  icon-size: 12px;
  margin: 0 -3px 0 0;
}

#panel.unlock-screen #panelCenter .panel-button.clock-display .clock-display-box,
#panel.login-screen #panelCenter .panel-button.clock-display .clock-display-box {
  background-color: transparent;
  border-color: transparent;
  box-shadow: none;
  margin: 0;
}

.popup-menu-content,
.candidate-popup-content {
  border-radius: 24px;
  background-color: #1d2727;
  border: 1px solid rgba(210, 238, 240, 0.08);
  box-shadow: 0 6px 18px 0 rgba(0, 0, 0, 0.38);
  color: #e7f2f2;
}

.popup-menu-item {
  border-radius: 16px;
}

.popup-menu-item:hover,
.popup-menu-item:selected,
.popup-menu-item:checked {
  background-color: rgba(210, 238, 240, 0.07);
  color: #e7f2f2;
}

.popup-menu-item:active {
  background-color: rgba(210, 238, 240, 0.11);
  color: #e7f2f2;
}

.popup-separator-menu-item .popup-separator-menu-item-separator {
  background-color: rgba(210, 238, 240, 0.08);
}

.message-list {
  width: 24em;
  border-color: rgba(210, 238, 240, 0.08);
}

.message-view .message {
  margin-bottom: 6px !important;
  border-radius: 20px;
}

.message {
  padding: 5px 8px;
  margin: 0;
  border-radius: 20px;
  background-color: #212d2d;
  border: 1px solid rgba(210, 238, 240, 0.09);
  box-shadow: 0 2px 6px 0 rgba(0, 0, 0, 0.26);
  color: #e7f2f2;
}

.message:hover {
  background-color: #2c3839;
  border-color: rgba(210, 238, 240, 0.14);
}

.message:active {
  background-color: #263131;
  border-color: rgba(210, 238, 240, 0.16);
}

.message:second-in-stack {
  background-color: #1b2525;
  border: 1px solid rgba(210, 238, 240, 0.05);
  box-shadow: none;
}

.message:lower-in-stack {
  background-color: #161e1e;
  border: 1px solid transparent;
  box-shadow: none;
}

.message .message-header {
  spacing: 5px;
  padding: 0 2px;
  color: #c3d4d5;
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
  color: #c3d4d5;
}

.message .message-header .message-header-content .event-time {
  color: #a4bbbc;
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
  background-color: rgba(210, 238, 240, 0.05);
  border: 1px solid rgba(210, 238, 240, 0.08);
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
  color: #e7f2f2;
}

.message .message-box .message-content .message-body {
  font-size: 0.85em;
  color: #cfdfe0;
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
  background-color: #212d2d;
  border: 1px solid rgba(210, 238, 240, 0.09);
  box-shadow: 0 4px 12px 0 rgba(0, 0, 0, 0.38);
}

.notification-banner:hover {
  background-color: #2c3839;
  border-color: rgba(210, 238, 240, 0.14);
}

/* Compact notification action buttons ("Undo", etc.) */
.notification-button {
  color: #d7f2f3;
  background-color: #234a4d;
  border: none;
  border-radius: 999px;
  padding: 5px 12px;
  min-height: 0;
  font-size: 0.88em;
  font-weight: 600;
}

.notification-button:hover {
  background-color: #2e5c60;
}

.notification-button:active {
  background-color: #396d71;
}

.notification-button:focus {
  box-shadow: inset 0 0 0 2px rgba(133, 206, 209, 0.65) !important;
}

/* Subtle borderless close (x) and expand buttons inside notifications */
.message .message-header .message-expand-button,
.message .message-header .message-close-button {
  color: #c3d4d5;
  background-color: transparent;
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 3px;
  margin: 1px;
  icon-size: 13px;
}

.message .message-header .message-expand-button:hover,
.message .message-header .message-close-button:hover {
  color: #e7f2f2;
  background-color: rgba(210, 238, 240, 0.1);
  border-color: transparent;
}

.message .message-header .message-expand-button:active,
.message .message-header .message-close-button:active {
  color: #ffffff;
  background-color: rgba(210, 238, 240, 0.16);
}

.message .message-header .message-expand-button:focus,
.message .message-header .message-close-button:focus {
  box-shadow: inset 0 0 0 2px rgba(133, 206, 209, 0.65) !important;
}

.message-notification-group {
  spacing: 6px;
}

.message-notification-group .message-collapse-button {
  color: #e7f2f2;
  background-color: rgba(210, 238, 240, 0.07);
  border: 2px solid transparent;
  padding: 2px !important;
}

.message-notification-group .message-collapse-button:hover {
  background-color: rgba(210, 238, 240, 0.13);
}

.message-notification-group .message-collapse-button:active {
  background-color: rgba(210, 238, 240, 0.18);
}

.message-media-control {
  padding: 0 12px;
  border-radius: 6px;
}

.message-media-control:hover {
  background-color: rgba(210, 238, 240, 0.08);
}

.message-media-control:active {
  background-color: rgba(210, 238, 240, 0.13);
}

/* Single-row ultra-compact toast banner (icon + single text line + x) */
.veme-compact-banner {
  padding: 6px 10px;
  margin: 10px 10px 0 0;
  min-height: 0;
  width: 25em;
  border-radius: 20px;
  background-color: #212d2d;
  border: 1px solid rgba(210, 238, 240, 0.09);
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
  background-color: #1d5054;
  color: #e0f4f5;
  border: 1px solid transparent;
}

.veme-compact-banner .message-box .message-content {
  spacing: 0;
  padding-bottom: 3px;
}

.veme-compact-banner .message-box .message-content .message-title,
.veme-compact-banner .message-box .message-content .message-body {
  font-size: 0.94em;
  font-weight: normal;
  color: #eff6f7;
}

.veme-compact-banner .veme-compact-close {
  color: #bbcecf;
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
  color: #e7f2f2;
  background-color: rgba(210, 238, 240, 0.12);
}

.veme-compact-banner .veme-compact-close:active {
  color: #ffffff;
  background-color: rgba(210, 238, 240, 0.18);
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
  background-color: #1d2727;
  border: 1px solid rgba(210, 238, 240, 0.08);
  box-shadow: 0 12px 30px 0 rgba(0, 0, 0, 0.46);
  color: #e7f2f2;
}

.events-button,
.world-clocks-button,
.weather-button {
  background-color: #263232;
  border: 1px solid rgba(210, 238, 240, 0.07);
  color: #e7f2f2;
}

.events-button:hover,
.world-clocks-button:hover,
.weather-button:hover {
  background-color: #2b3636;
  border-color: rgba(210, 238, 240, 0.11);
}

.events-button:active,
.world-clocks-button:active,
.weather-button:active {
  background-color: #354445;
}

.quick-settings {
  background-color: #192223;
  border-radius: 28px;
  padding: 16px;
  border: 1px solid rgba(210, 238, 240, 0.06);
  box-shadow: 0 8px 22px 0 rgba(0, 0, 0, 0.38);
}

.quick-settings .quick-toggle,
.quick-settings .quick-toggle-menu-button {
  background-color: #303e3f;
  color: #e6f1f2;
}

.quick-settings .quick-toggle:hover,
.quick-settings .quick-toggle-menu-button:hover {
  background-color: #3e4f50;
}

.quick-settings .quick-toggle:checked,
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked,
.calendar .calendar-day.calendar-today,
.toggle-switch:checked {
  background-color: #85ced1;
  color: #0b3739;
}

.quick-settings .quick-toggle:checked:hover,
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked:hover,
.calendar .calendar-day.calendar-today:hover,
.toggle-switch:checked:hover {
  background-color: #a3dfe2;
  color: #072d2f;
}

.toggle-switch:checked .handle {
  background-color: #0e3d40;
}

.slider {
  -barlevel-height: 8px;
  -barlevel-active-background-color: #85ced1;
  -barlevel-background-color: #2b4447;
  color: #d3f0f1;
}

.modal-dialog .modal-dialog-button-box .modal-dialog-button {
  border-radius: 999px;
  color: #bfe5e7;
}

.modal-dialog .modal-dialog-button-box .modal-dialog-button.default {
  color: #0b3739;
  background-color: #85ced1;
}

.quick-toggle,
.quick-toggle-has-menu .quick-toggle-button,
.quick-toggle-has-menu .quick-toggle-menu-button,
.quick-settings-system-item .icon-button,
.quick-settings-system-item .power-item {
  border-color: rgba(210, 238, 240, 0.07);
}

.quick-toggle-menu {
  background-color: #232e2e;
  border: 1px solid rgba(210, 238, 240, 0.08);
}

.quick-toggle-menu .header .icon {
  background-color: rgba(210, 238, 240, 0.07);
}

.osd-window {
  background-color: #232f30;
  border: 1px solid rgba(210, 238, 240, 0.09);
  box-shadow: 0 12px 28px 0 rgba(0, 0, 0, 0.75);
}

#dash .dash-background {
  background-color: rgba(32, 44, 45, 0.93);
  border: 1px solid rgba(210, 238, 240, 0.17);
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
  background-color: #85ced1;
  width: 4px;
  height: 4px;
}

#dash .dash-separator {
  margin: 0 6px 9px;
  background-color: rgba(210, 238, 240, 0.2);
}

.unlock-dialog-notifications-container .message,
.unlock-dialog-notifications-container .unlock-dialog-notification-source {
  background-color: rgba(29, 39, 39, 0.88);
  border: 1px solid rgba(210, 238, 240, 0.08);
  color: #e7f2f2;
}

.unlock-dialog-notifications-container .message.critical {
  background-color: rgba(255, 180, 171, 0.16);
  border-color: rgba(255, 180, 171, 0.35);
}

.switcher-list {
  background-color: #1d2727;
  border: 1px solid rgba(210, 238, 240, 0.09);
  box-shadow: 0 16px 40px 2px rgba(0, 0, 0, 0.8);
}

.switcher-list .item-box:selected,
.switcher-list .item-box:hover {
  background-color: rgba(210, 238, 240, 0.08);
}

.search-entry {
  border-radius: 999px;
  background-color: #273536;
  border: 1px solid rgba(210, 238, 240, 0.1);
  color: #e7f2f2;
}

.search-entry:hover { background-color: #303e3f; }
.search-entry:focus {
  border-color: #85ced1;
  box-shadow: inset 0 0 0 1px #85ced1;
}
#overviewGroup { background-color: #0e1414; }
#dash .show-apps-icon { color: #c5e8ea; }
.overview-tile:hover { background-color: #21383a; }
.overview-tile:focus { box-shadow: inset 0 0 0 2px #85ced1; }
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
            selectors = (f"windowcontrols > button.{action} > image",
                         f"headerbar.default-decoration windowcontrols > button.{action} > image")
            hover_selectors = (f"windowcontrols > button.{action}:hover > image",
                               f"windowcontrols > button.{action}:focus-visible > image",
                               f"headerbar.default-decoration windowcontrols > button.{action}:hover > image",
                               f"headerbar.default-decoration windowcontrols > button.{action}:focus-visible > image")
        else:
            selectors = (f"headerbar button.titlebutton.{action}",
                         f".titlebar button.titlebutton.{action}")
            hover_selectors = (f"headerbar button.titlebutton.{action}:hover",
                               f".titlebar button.titlebutton.{action}:hover")
        rules.append(f"""
{",\n".join(selectors)} {{
  background-image: radial-gradient(circle, {normal} 5.75px, transparent 6.75px);
}}

{",\n".join(hover_selectors)} {{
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
    --window-bg-color: #0e1414;
    --window-fg-color: #e7f2f2;

    --view-bg-color: #131a1a;
    --view-fg-color: #e7f2f2;

    --headerbar-bg-color: #0e1414;
    --headerbar-fg-color: #e7f2f2;
    --headerbar-border-color: rgba(210, 238, 240, 0.08);
    --headerbar-backdrop-color: #0e1414;
    --headerbar-shade-color: rgba(210, 238, 240, 0.06);
    --headerbar-darker-shade-color: rgba(0, 0, 0, 0.85);

    --sidebar-bg-color: #131a1a;
    --sidebar-fg-color: #e6f1f1;
    --sidebar-backdrop-color: #0b0f0f;
    --sidebar-border-color: rgba(210, 238, 240, 0.08);
    --sidebar-shade-color: rgba(210, 238, 240, 0.06);

    --secondary-sidebar-bg-color: #0b0f0f;
    --secondary-sidebar-fg-color: #e6f1f1;
    --secondary-sidebar-backdrop-color: #0e1414;
    --secondary-sidebar-border-color: rgba(210, 238, 240, 0.07);
    --secondary-sidebar-shade-color: rgba(210, 238, 240, 0.05);

    --card-bg-color: #1d2727;
    --card-fg-color: #e7f2f2;
    --card-shade-color: rgba(0, 0, 0, 0.65);

    --dialog-bg-color: #1d2727;
    --dialog-fg-color: #e7f2f2;

    --popover-bg-color: #1d2727;
    --popover-fg-color: #e7f2f2;
    --popover-shade-color: rgba(0, 0, 0, 0.72);

    --thumbnail-bg-color: #1d2727;
    --thumbnail-fg-color: #e7f2f2;

    --shade-color: rgba(0, 0, 0, 0.55);
    --scrollbar-outline-color: rgba(210, 238, 240, 0.08);
    --border-color: rgba(210, 238, 240, 0.08);

    --accent-color: #85ced1;
    --accent-bg-color: #85ced1;
    --accent-fg-color: #0b3739;
    --destructive-bg-color: #ffb4ab;
    --destructive-fg-color: #68000b;
  }

  /* Tonal containers and rounded interactive surfaces */
  list.boxed-list,
  .card {
    background-color: #212d2d;
    border-radius: 20px;
    box-shadow: none;
  }

  list.boxed-list > row:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
  list.boxed-list > row:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
  button.raised, button.suggested-action, button.destructive-action { border-radius: 999px; }
  popover > contents { border-radius: 18px; }
  .navigation-sidebar > row { border-radius: 999px; }
  switch:checked slider { background-color: #0b3739; }

  list.boxed-list > row:not(:last-child) {
    border-bottom-color: rgba(210, 238, 240, 0.07);
  }

  popover > contents,
  window.dialog,
  alertdialog > box {
    box-shadow:
      inset 0 0 0 1px rgba(210, 238, 240, 0.08),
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
    background-color: rgba(210, 238, 240, 0.14);
  }

  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action):active,
  headerbar button:not(.raised):not(.close):not(.maximize):not(.minimize):not(.suggested-action):not(.destructive-action):checked,
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action):active,
  headerbar menubutton > button:not(.raised):not(.suggested-action):not(.destructive-action):checked,
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action):active,
  headerbar menubutton > togglebutton:not(.raised):not(.suggested-action):not(.destructive-action):checked {
    background-color: rgba(210, 238, 240, 0.20);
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
    background-color: rgba(210, 238, 240, 0.06);
    box-shadow: inset 0 0 0 1px rgba(210, 238, 240, 0.09);
  }

  list.boxed-list button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):hover,
  window.dialog button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):hover,
  button.raised:not(.suggested-action):not(.destructive-action):hover {
    background-color: rgba(210, 238, 240, 0.11);
  }

  list.boxed-list button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):active,
  window.dialog button:not(.flat):not(.circular):not(.suggested-action):not(.destructive-action):active,
  button.raised:not(.suggested-action):not(.destructive-action):active {
    background-color: rgba(210, 238, 240, 0.15);
  }

  /* Sidebar rows */
  .navigation-sidebar > row:selected {
    color: #e0f4f5;
    background-color: #234a4d;
  }

  .navigation-sidebar > row:hover:not(:selected) {
    background-color: rgba(210, 238, 240, 0.05);
  }
}

/* macOS-style title buttons. Keep the clickable area larger than the light. */
windowcontrols > button,
headerbar.default-decoration windowcontrols > button {
  min-width: 14px;
  min-height: 18px;
  padding: 0;
  margin: 0;
  background: transparent;
  border: none;
  box-shadow: none;
}

/* Horizontal header bar spacing. Standalone vertical controls (e.g. Camera) stay centered. */
headerbar windowcontrols > button,
headerbar.default-decoration windowcontrols > button {
  margin: 2px -2px 0;
}

/* Chromium reads caption margins in reverse when placing controls on the right. */
headerbar windowcontrols > button.maximize,
headerbar.default-decoration windowcontrols > button.maximize {
  margin-left: 9px;
}

headerbar windowcontrols.end > button,
headerbar.default-decoration windowcontrols.end > button {
  margin: 0;
}

headerbar windowcontrols.end > button.maximize,
headerbar.default-decoration windowcontrols.end > button.maximize {
  margin-right: 9px;
}

windowcontrols > button > image,
headerbar.default-decoration windowcontrols > button > image {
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
windowcontrols > button:active > image,
headerbar.default-decoration windowcontrols > button:active > image {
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
  background-color: #0e1414;
  background-image: none;
  color: #e7f2f2;
}

headerbar {
  border-bottom: 1px solid rgba(210, 238, 240, 0.08);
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
  background-color: #131a1a;
  color: #e7f2f2;
}

entry,
spinbutton {
  background-color: #171e1e;
  border-color: rgba(210, 238, 240, 0.09);
  color: #e7f2f2;
}

popover > contents,
popover > arrow {
  background-color: #1d2727;
  border-color: rgba(210, 238, 240, 0.08);
}

button.text-button {
  background-image: none;
  background-color: rgba(210, 238, 240, 0.06);
  border-color: rgba(210, 238, 240, 0.08);
  color: #e7f2f2;
}

button.text-button:hover {
  background-color: rgba(210, 238, 240, 0.11);
}

button.text-button:active,
button.text-button:checked {
  background-color: rgba(210, 238, 240, 0.15);
}
"""

GTK3_CSS = """/* Veme theme for legacy GTK3 applications */
@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css");

@define-color theme_bg_color #0e1414;
@define-color theme_fg_color #e7f2f2;
@define-color theme_base_color #131a1a;
@define-color theme_text_color #e7f2f2;
@define-color theme_selected_bg_color #85ced1;
@define-color theme_selected_fg_color #0b3739;
@define-color insensitive_bg_color #131a1a;
@define-color insensitive_fg_color #87999a;
@define-color insensitive_base_color #0b0f0f;
@define-color theme_unfocused_bg_color #0e1414;
@define-color theme_unfocused_fg_color #c3d4d5;
@define-color theme_unfocused_base_color #131a1a;
@define-color theme_unfocused_text_color #c3d4d5;
@define-color borders rgba(210, 238, 240, 0.08);
@define-color unfocused_borders rgba(210, 238, 240, 0.06);
@define-color content_view_bg #131a1a;

window,
dialog,
.background {
  background-color: #0e1414;
  color: #e7f2f2;
}

headerbar,
.titlebar {
  background-image: none;
  background-color: #0e1414;
  border-bottom: 1px solid rgba(210, 238, 240, 0.08);
  box-shadow: none;
}

popover,
popover.background,
menu,
.menu {
  background-color: #1d2727;
  border: 1px solid rgba(210, 238, 240, 0.08);
}

button:not(.flat):not(.titlebutton):not(.circular) {
  background-image: none;
  background-color: rgba(210, 238, 240, 0.06);
  border-color: rgba(210, 238, 240, 0.08);
  color: #e7f2f2;
}

button:not(.flat):not(.titlebutton):not(.circular):hover {
  background-color: rgba(210, 238, 240, 0.11);
}

button:not(.flat):not(.titlebutton):not(.circular):active,
button:not(.flat):not(.titlebutton):not(.circular):checked {
  background-color: rgba(210, 238, 240, 0.15);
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
  background-color: rgba(210, 238, 240, 0.14);
}

headerbar button.titlebutton:active,
headerbar button.flat:active,
headerbar button.flat:checked {
  background-color: rgba(210, 238, 240, 0.20);
}

entry,
textview text,
treeview.view {
  background-color: #171e1e;
  color: #e7f2f2;
  border-color: rgba(210, 238, 240, 0.09);
}

list,
listbox,
.view {
  background-color: #131a1a;
  color: #e7f2f2;
}

/* Use a centered light while preserving the full title button target. */
headerbar button.titlebutton.minimize,
headerbar button.titlebutton.maximize,
headerbar button.titlebutton.close,
.titlebar button.titlebutton.minimize,
.titlebar button.titlebutton.maximize,
.titlebar button.titlebutton.close {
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

headerbar button.titlebutton.maximize:last-child,
.titlebar button.titlebutton.maximize:last-child {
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
Comment=Veme is a Material 3 inspired dark theme with Aqua Splash accents and traffic-light window controls.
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
