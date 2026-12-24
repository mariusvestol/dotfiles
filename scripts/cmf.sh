#!/usr/bin/env bash

setup_cmf() {
    local unit=cmf-media-keys.service
    local service="$CONFIG_HOME/systemd/user/$unit" script="$HOME/.local/lib/cmf-media-keys.py"
    local src="$DOTFILES_DIR/config" fresh=false package
    local -a missing=()
    if "$DRY_RUN"; then
        log 'Installer CMF-tjenesten for parede CMF Buds 2 Plus og behold lydprofilen'
        return
    fi
    require_command systemctl
    for package in python3-dbus python3-gi; do
        if [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)" != installed ]]; then
            missing+=("$package")
        fi
    done
    if ((${#missing[@]})); then
        bootstrap
        run sudo apt-get install -y "${missing[@]}"
    fi
    if cmp -s "$src/bin/cmf-media-keys.py" "$script" &&
        cmp -s "$src/systemd/user/$unit" "$service"; then
        return
    fi
    if [[ ! -e "$service" && ! -L "$service" ]]; then fresh=true; fi
    copy_config "$src/bin/cmf-media-keys.py" "$script"
    copy_config "$src/systemd/user/$unit" "$service"
    run systemctl --user daemon-reload
    if "$fresh"; then
        run systemctl --user enable --now "$unit"
    else
        run systemctl --user try-restart "$unit"
    fi
}
