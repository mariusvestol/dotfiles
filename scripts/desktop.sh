#!/usr/bin/env bash

setup_themes() {
    setup_rice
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
    setup_keyboard
    log 'Dock og blur aktiveres av dock-trinnet; øvrige utvidelser velges i Extension Manager'
    printf 'Bare docken: ./update.sh --only dock\n'
}

setup_keyboard() {
    if "$DRY_RUN"; then
        log 'Sett Windows/Super til aktivitetsoversikten; fjern gammel Alt/Windows-ombytting'
        return
    fi
    if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
        warn 'Tastaturinnstillinger hoppes over. Kjør --only keyboard fra GNOME-sesjonen din.'
        return
    fi
    require_command python3
    require_command dconf
    require_command gsettings
    run python3 "$DOTFILES_DIR/scripts/install-keyboard.py" "$BACKUP_DIR"
}
