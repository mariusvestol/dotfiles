#!/usr/bin/env bash

setup_config() {
    require_command python3
    require_command git
    # Validate and merge VS Code first, before touching the other settings.
    local -a options=()
    if "$DRY_RUN"; then options+=(--dry-run); fi
    python3 "$DOTFILES_DIR/scripts/merge-settings.py" \
        "$DOTFILES_DIR/config/vscode/settings.json" "$CONFIG_HOME/Code/User/settings.json" \
        --backup-dir "$BACKUP_DIR" "${options[@]}"

    setup_nvim
    setup_tmux
    setup_glow
    setup_btop

    # Preserve existing identity, aliases, signing and credential settings.
    local key value git_backed_up=false
    for key in user.name user.email; do
        if ! git config --global --get "$key" >/dev/null; then
            if ! "$git_backed_up"; then
                backup "$HOME/.gitconfig"
                backup "$CONFIG_HOME/git/config"
                git_backed_up=true
            fi
            value="$(git config --file "$DOTFILES_DIR/config/.gitconfig" --get "$key")"
            run git config --global "$key" "$value"
        fi
    done
}

setup_nvim() { link_config "$DOTFILES_DIR/config/nvim" "$CONFIG_HOME/nvim"; }
setup_tmux() {
    link_config "$DOTFILES_DIR/config/tmux/tmux.conf" "$HOME/.tmux.conf"
    if "$DRY_RUN"; then
        log 'Last inn tmux-konfigurasjonen på nytt hvis en server kjører'
    elif command -v tmux >/dev/null 2>&1 && tmux list-sessions >/dev/null 2>&1; then
        run tmux source-file "$HOME/.tmux.conf"
    fi
}

render_config() {
    local app="$1" source="$2" target="$3"
    if "$DRY_RUN"; then
        log "Oppdater $target fra $source, med gjeldende lys/mørk-tema og sikkerhetskopi"
        return
    fi
    require_command python3
    workspace
    python3 "$DOTFILES_DIR/config/bin/desktop-theme-sync.py" --render "$app" \
        --template "$source" --directory "$(dirname -- "$target")" > "$WORK_DIR/$app.conf"
    copy_config "$WORK_DIR/$app.conf" "$target"
}

setup_glow() {
    local directory
    local -a directories=("$CONFIG_HOME/glow")
    if [[ -d "$HOME/snap/glow/current" ]]; then
        directories+=("$HOME/snap/glow/current/.config/glow")
    fi
    for directory in "${directories[@]}"; do
        runtime_config_dir "$directory"
        copy_config "$DOTFILES_DIR/config/glow/light-orange.json" "$directory/light-orange.json"
        render_config glow "$DOTFILES_DIR/config/glow/glow.yml" "$directory/glow.yml"
    done
}

setup_btop() {
    runtime_config_dir "$CONFIG_HOME/btop"
    local theme
    for theme in "$DOTFILES_DIR/config/btop/themes/"*.theme; do
        copy_config "$theme" "$CONFIG_HOME/btop/themes/${theme##*/}"
    done
    render_config btop "$DOTFILES_DIR/config/btop/btop.conf" "$CONFIG_HOME/btop/btop.conf"
}

setup_terminal() {
    require_command python3
    link_config "$DOTFILES_DIR/config/bin/desktop-theme-sync.py" "$HOME/.local/bin/desktop-theme-sync.py"
    copy_config "$DOTFILES_DIR/config/systemd/user/terminal-theme-switch.service" \
        "$CONFIG_HOME/systemd/user/terminal-theme-switch.service"
    if "$DRY_RUN"; then
        log 'Slå sammen terminalprofiler og start terminal-theme-switch.service i brukersesjonen'
        return
    fi
    if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
        warn 'Terminaltjenesten må aktiveres fra GNOME-sesjonen: ./setup.sh --only terminal'
        return
    fi
    require_command dconf
    python3 "$DOTFILES_DIR/scripts/install-terminal-profiles.py" "$DOTFILES_DIR/gnome/terminal.dconf" "$BACKUP_DIR"
    python3 "$HOME/.local/bin/desktop-theme-sync.py"
    if command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
        systemctl --user daemon-reload
        systemctl --user enable terminal-theme-switch.service
        systemctl --user restart terminal-theme-switch.service
    else
        warn 'Kunne ikke starte brukertjenesten; kjør --only terminal fra GNOME-sesjonen.'
    fi
}
