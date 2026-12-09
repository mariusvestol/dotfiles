#!/usr/bin/env bash

setup_codex() {
    if command -v codex >/dev/null 2>&1; then
        log "Codex er allerede installert: $(command -v codex)"
        return
    fi
    if [[ -x "$HOME/.local/bin/codex" ]]; then
        log "Codex er allerede installert: $HOME/.local/bin/codex"
        return
    fi
    if "$DRY_RUN"; then
        log 'Installer siste stabile Codex CLI fra openai/codex til ~/.local/bin/codex'
        return
    fi
    require_command python3
    run python3 "$DOTFILES_DIR/scripts/install-codex.py"
    log 'Start Codex med ~/.local/bin/codex. Logg inn ved første oppstart på en ny maskin.'
}
