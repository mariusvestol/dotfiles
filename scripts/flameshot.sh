#!/usr/bin/env bash

setup_flameshot() {
    local package
    local -a missing=()
    for package in flameshot qtwayland5 xdg-desktop-portal xdg-desktop-portal-gnome python3 python3-gi dconf-cli; do
        if [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)" != installed ]]; then
            missing+=("$package")
        fi
    done
    if ((${#missing[@]})); then
        run sudo apt-get update
        run sudo apt-get install -y "${missing[@]}"
    fi
    link_config "$DOTFILES_DIR/config/bin/flameshot-capture.sh" "$HOME/.local/bin/flameshot-capture"
    if "$DRY_RUN"; then
        log 'Sett opp Flameshot, markering uten forhåndsblink på GNOME/Wayland og fysisk venstre Alt+Shift+S, med sikkerhetskopi'
        return
    fi
    require_command python3
    require_command gsettings
    require_command dconf
    /usr/bin/python3 "$DOTFILES_DIR/scripts/install-flameshot.py" "$DOTFILES_DIR/config/flameshot/flameshot.ini" "$BACKUP_DIR"
}
