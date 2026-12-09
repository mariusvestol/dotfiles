#!/usr/bin/env bash

setup_codex() {
    local installed
    installed="$(command -v codex || true)"
    if [[ -n "$installed" && "$installed" != "$HOME/.local/bin/codex" ]]; then
        log "Beholder eksisterende Codex-installasjon: $installed"
        return
    fi
    if "$DRY_RUN"; then
        log 'Installer komplett Codex-pakke hvis den mangler; reparer gammel ~/.local/bin/codex'
        return
    fi
    require_command python3
    run python3 "$DOTFILES_DIR/scripts/install-codex.py"
    log 'Start Codex med ~/.local/bin/codex. Logg inn ved første oppstart på en ny maskin.'
}
