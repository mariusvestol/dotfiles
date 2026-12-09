#!/usr/bin/env bash
set -euo pipefail

# GNOME's shortcut launcher needs an explicit Qt backend on Wayland.
# https://flameshot.org/docs/guide/wayland-help/
if [[ "${XDG_SESSION_TYPE:-}" == wayland || -n "${WAYLAND_DISPLAY:-}" ]]; then
    export QT_QPA_PLATFORM=wayland
fi
exec flameshot gui "$@"
