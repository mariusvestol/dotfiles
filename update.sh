#!/usr/bin/env bash
# Update the components missing from the original installer, without reinstalling the desktop.
set -euo pipefail
DOTFILES_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "$DOTFILES_DIR/setup.sh" --only codex,music,geogebra,nvim,tmux,glow,btop,keyboard,terminal,dock,flameshot,tailscale,localsend,rice --yes "$@"
