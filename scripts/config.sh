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

    link_config "$DOTFILES_DIR/config/nvim" "$CONFIG_HOME/nvim"
    link_config "$DOTFILES_DIR/config/tmux/tmux.conf" "$HOME/.tmux.conf"
    link_config "$DOTFILES_DIR/config/glow" "$CONFIG_HOME/glow"
    # Snap uses its own XDG directory; a regular file works with confinement.
    local snap_settings="$HOME/snap/glow/current/.config/glow/glow.yml"
    if [[ -d "$HOME/snap/glow/current" ]]; then
        if ! cmp -s "$DOTFILES_DIR/config/glow/glow.yml" "$snap_settings"; then
            backup "$snap_settings"
            run mkdir -p -- "$(dirname -- "$snap_settings")"
            run cp -- "$DOTFILES_DIR/config/glow/glow.yml" "$snap_settings"
        fi
    fi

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
