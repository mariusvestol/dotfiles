#!/usr/bin/env bash
set -euo pipefail

# GNOME's shortcut launcher needs an explicit Qt backend on Wayland.
# https://flameshot.org/docs/guide/wayland-help/
if [[ "${XDG_SESSION_TYPE:-}" == wayland || -n "${WAYLAND_DISPLAY:-}" ]]; then
    export QT_QPA_PLATFORM=wayland
fi
if [[ "${1:-}" == --run ]]; then
    shift
else
    set -- gui "$@"
fi

# Give the shortcut and desktop actions the same portal app ID. Otherwise
# GNOME's shortcut launcher may identify this as "flameshot-capture" instead.
desktop="${XDG_CURRENT_DESKTOP:-}"
if [[ ":${desktop,,}:" == *:gnome:* && -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
    exec systemd-run --user --scope --quiet --collect \
        --unit="app-org.flameshot.Flameshot-$$.scope" -- flameshot "$@"
fi
exec flameshot "$@"
