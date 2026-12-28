#!/usr/bin/env bash
# Run a disposable GNOME Shell 51 session with two virtual monitors.
set -euo pipefail
cd "$(dirname "$0")/.."
profile=$(mktemp -d)
trap 'rm -rf "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile/run" XDG_CONFIG_HOME="$profile/.config"
export XDG_DATA_HOME="$profile/.local/share" XDG_CACHE_HOME="$profile/.cache"
export GSETTINGS_BACKEND=keyfile LIBGL_ALWAYS_SOFTWARE=1
unset WAYLAND_DISPLAY DISPLAY SESSION_MANAGER
mkdir -m 700 "$XDG_RUNTIME_DIR"
python3 install.py --stage-only
ext="$XDG_DATA_HOME/gnome-shell/extensions/veme@v4sj4n"
export GSETTINGS_SCHEMA_DIR="$ext/schemas"
gsettings set org.gnome.shell enabled-extensions "['veme@v4sj4n']"
gsettings set org.gnome.shell favorite-apps "['org.gnome.Nautilus.desktop', 'org.gnome.Settings.desktop']"
gsettings set org.gnome.shell.extensions.veme magnification 112
# Instrument only the staged copy. Wait for asynchronous icon loads between checks.
sed -i "1i import GLib from 'gi://GLib';" "$ext/extension.js"
sed -i '/const dock = new FloatingDock/r tests/probe.js' "$ext/extension.js"
status=0
timeout 12s dbus-run-session -- gnome-shell --headless --wayland --no-x11 \
    --virtual-monitor=1280x800 --virtual-monitor=1024x768 >"$profile/log" 2>&1 || status=$?
if [[ $status != 124 && $status != 0 ]] || ! grep -q 'Veme smoke test passed' "$profile/log" ||
    grep -qE 'JS ERROR|JS CRITICAL|Extension veme@v4sj4n: Error' "$profile/log"; then
    cat "$profile/log"
    exit 1
fi
echo "Veme smoke test passed"
