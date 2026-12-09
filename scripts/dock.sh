#!/usr/bin/env bash

setup_dock() {
    require_command python3
    if "$DRY_RUN"; then
        log 'Installer manglende Dash to Dock / Blur my Shell for GNOME-versjonen din'
        log 'Installer WhiteSur-ikoner hvis de mangler; importer bare dock-innstillinger'
        log 'Aktiver dock/blur og deaktiver Ubuntu Dock først når erstatningen kjører'
        return
    fi
    if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
        die 'Docken må oppdateres i en GNOME-sesjon. Kjør ./update.sh --only dock der.'
    fi
    require_command gnome-extensions
    require_command gnome-shell
    require_command dconf
    require_command gsettings
    workspace
    run mkdir -p -- "$BACKUP_DIR/gnome"
    # A full setup may already have backed up this branch before the gnome step.
    if [[ ! -f "$BACKUP_DIR/gnome/shell.dconf" ]]; then
        dconf dump /org/gnome/shell/ > "$BACKUP_DIR/gnome/shell.dconf"
    fi
    dconf dump /org/gnome/desktop/interface/ > "$BACKUP_DIR/gnome/interface.dconf"
    python3 "$DOTFILES_DIR/scripts/install-dock.py" --backup-dir "$BACKUP_DIR"

    local icons="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
    if [[ ! -f "$icons/WhiteSur-light/index.theme" && ! -f "$HOME/.icons/WhiteSur-light/index.theme" \
          && ! -f /usr/share/icons/WhiteSur-light/index.theme ]]; then
        require_command git
        local repository="$DOTFILES_DIR/.theme-repos/WhiteSur-icon-theme"
        if [[ ! -d "$repository/.git" ]]; then
            run mkdir -p -- "$(dirname -- "$repository")"
            run git clone --depth 1 https://github.com/vinceliuice/WhiteSur-icon-theme.git "$repository"
        fi
        run mkdir -p -- "$icons"
        run "$repository/install.sh" --dest "$icons"
    fi
    python3 "$DOTFILES_DIR/scripts/prepare-gnome.py" "$DOTFILES_DIR/gnome" "$WORK_DIR" --dock-only
    dconf load /org/gnome/shell/ < "$WORK_DIR/dock.dconf"
    gsettings set org.gnome.desktop.interface icon-theme 'WhiteSur-light'

    # GNOME may discover a newly installed extension only at the next login.
    # Finish the safe handover automatically then, keeping Ubuntu Dock meanwhile.
    link_config "$DOTFILES_DIR/scripts/install-dock.py" "$HOME/.local/bin/dotfiles-dock.py"
    copy_config "$DOTFILES_DIR/config/systemd/user/dotfiles-dock.service" \
        "$CONFIG_HOME/systemd/user/dotfiles-dock.service"
    if command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
        systemctl --user daemon-reload
        systemctl --user enable dotfiles-dock.service
    fi
}
