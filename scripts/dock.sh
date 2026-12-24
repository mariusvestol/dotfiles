#!/usr/bin/env bash

install_whitesur_cursors() {
    local icons="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
    local target="$icons/WhiteSur-cursors" location
    for location in "$target" "$HOME/.icons/WhiteSur-cursors" /usr/share/icons/WhiteSur-cursors; do
        if [[ -f "$location/index.theme" && -f "$location/cursors/left_ptr" ]]; then
            return
        fi
    done

    # Install the prebuilt theme, including its relative cursor aliases.
    local revision=e190baf618ed95ee217d2fd45589bd309b37672b
    workspace
    local source="$WORK_DIR/WhiteSur-cursors"
    git init -q "$source"
    git -C "$source" fetch --quiet --depth 1 https://github.com/vinceliuice/WhiteSur-cursors.git "$revision"
    git -C "$source" checkout --quiet "$revision" -- dist
    [[ -f "$source/dist/index.theme" && -s "$source/dist/cursors/left_ptr" ]] ||
        die 'Det nedlastede WhiteSur-musepekertemaet er ufullstendig.'
    mkdir -p -- "$icons"
    if [[ -e "$target" || -L "$target" ]]; then
        mkdir -p -- "$(dirname -- "$BACKUP_DIR$target")"
        mv -- "$target" "$BACKUP_DIR$target"
    fi
    cp -a -- "$source/dist" "$target"
}

setup_dock() {
    require_command python3
    if "$DRY_RUN"; then
        log 'Installer manglende Dash to Dock / Blur my Shell for GNOME-versjonen din'
        log 'Installer WhiteSur-ikoner og musepekere hvis de mangler, og importer dock-innstillingene'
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
    install_whitesur_cursors
    python3 "$DOTFILES_DIR/scripts/prepare-gnome.py" "$DOTFILES_DIR/gnome" "$WORK_DIR" --dock-only
    dconf load /org/gnome/shell/ < "$WORK_DIR/dock.dconf"
    gsettings set org.gnome.desktop.interface icon-theme 'WhiteSur-light'
    gsettings set org.gnome.desktop.interface cursor-theme 'WhiteSur-cursors'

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
