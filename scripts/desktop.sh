#!/usr/bin/env bash

setup_themes() {
    bootstrap
    run sudo apt-get install -y sassc libglib2.0-dev-bin libxml2-utils \
        gtk2-engines-murrine gnome-themes-extra
    local theme_dir="$DOTFILES_DIR/.theme-repos" repository
    run mkdir -p -- "$theme_dir"
    for repository in WhiteSur-gtk-theme WhiteSur-icon-theme WhiteSur-cursors WhiteSur-wallpapers; do
        if [[ ! -d "$theme_dir/$repository/.git" ]]; then
            run git clone --depth 1 "https://github.com/vinceliuice/$repository.git" "$theme_dir/$repository"
        fi
    done
    run "$theme_dir/WhiteSur-gtk-theme/install.sh" -l -N glassy
    run "$theme_dir/WhiteSur-gtk-theme/tweaks.sh" -F -c Light
    run "$theme_dir/WhiteSur-icon-theme/install.sh"
    run "$theme_dir/WhiteSur-cursors/install.sh"
    run "$theme_dir/WhiteSur-wallpapers/install-gnome-backgrounds.sh" -t whitesur -s 4k
}

setup_gnome() {
    if "$DRY_RUN"; then
        log 'Sikkerhetskopier dconf, tilpass bakgrunnsstier og last inn gnome/*.dconf'
        return
    fi
    if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]] || ! command -v dconf >/dev/null 2>&1; then
        warn 'GNOME-innstillinger hoppes over. Kjør --only gnome fra GNOME-sesjonen din.'
        return
    fi
    require_command python3
    local answer
    if ! "$ASSUME_YES"; then
        if ! read -r -p 'Last inn GNOME-innstillinger (tema, dock, tastatur)? [j/N] ' answer; then return; fi
        case "$answer" in j|J|y|Y) ;; *) return ;; esac
    fi
    workspace
    python3 "$DOTFILES_DIR/scripts/prepare-gnome.py" "$DOTFILES_DIR/gnome" "$WORK_DIR"
    mkdir -p -- "$BACKUP_DIR/gnome"
    dconf dump /org/gnome/desktop/ > "$BACKUP_DIR/gnome/desktop.dconf"
    dconf dump /org/gnome/shell/ > "$BACKUP_DIR/gnome/shell.dconf"
    log "GNOME-sikkerhetskopi: $BACKUP_DIR/gnome"
    dconf load /org/gnome/desktop/ < "$WORK_DIR/desktop.dconf"
    dconf load /org/gnome/shell/ < "$WORK_DIR/shell.dconf"
    log 'Installer og aktiver ønskede utvidelser i Extension Manager'
    cat "$DOTFILES_DIR/linux/gnome-extensions.txt"
    printf 'Deaktiver Ubuntu Dock når Dash to Dock er installert og aktivert.\n'
}
