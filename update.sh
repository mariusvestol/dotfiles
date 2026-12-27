#!/usr/bin/env bash
set -euo pipefail
DOTFILES_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

sync_dotfiles() {
    local -a repo=(git -C "$DOTFILES_DIR")
    local head latest changes
    if [[ "$("${repo[@]}" branch --show-current)" != main ]]; then
        printf 'Dotfiles: Bytt til main før du oppdaterer. Ingen innstillinger er endret.\n' >&2
        return 1
    fi
    changes="$("${repo[@]}" status --porcelain --untracked-files=no)"
    if [[ -n "$changes" ]]; then
        printf 'Dotfiles: Ta vare på lokale endringer før oppdatering. Se git status.\n' >&2
        return 1
    fi
    head="$("${repo[@]}" rev-parse HEAD)"
    "${repo[@]}" fetch --no-tags origin refs/heads/main
    latest="$("${repo[@]}" rev-parse FETCH_HEAD)"
    if [[ "$head" == "$latest" ]]; then return; fi
    if ! "${repo[@]}" merge-base --is-ancestor "$head" "$latest"; then
        printf 'Dotfiles: Lokal main har egne commits. Avklar dem med origin/main før oppdatering.\n' >&2
        return 1
    fi
    "${repo[@]}" merge --ff-only --no-autostash --no-overwrite-ignore "$latest"
    # The new revision may have changed the update steps. Run it once without fetching again.
    DOTFILES_UPDATE_RESTARTED=1 exec "$DOTFILES_DIR/update.sh"
}

# Explicit selections, previews and help always use the current working copy.
if (( $# == 0 && EUID != 0 )) && [[ -e "$DOTFILES_DIR/.git" && -z "${DOTFILES_UPDATE_RESTARTED:-}" ]]; then
    sync_dotfiles
fi
unset DOTFILES_UPDATE_RESTARTED
exec "$DOTFILES_DIR/setup.sh" --only codex,music,geogebra,nvim,tmux,glow,btop,keyboard,terminal,dock,flameshot,tailscale,localsend,rice --yes "$@"
