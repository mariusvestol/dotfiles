#!/usr/bin/env bash

setup_localsend() {
    local src="$DOTFILES_DIR/config/localsend" unit=dotfiles-localsend.service
    local data="${XDG_DATA_HOME:-$HOME/.local/share}" uuid=control-center@dotfiles
    local app=org.localsend.localsend_app target="$CONFIG_HOME/systemd/user/$unit"
    local ext="$data/gnome-shell/extensions/$uuid" first=false pkg
    local -a missing=()
    for pkg in python3 python3-gi gnome-clocks curl libgtk-3-0t64 libayatana-appindicator3-1 \
        libayatana-ido3-0.4-0 libegl1 libgles2 xdg-user-dirs xdg-utils libglib2.0-bin libgdk-pixbuf2.0-bin; do
        if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -qx 'install ok installed'; then
            missing+=("$pkg")
        fi
    done
    if ((${#missing[@]})); then run sudo apt-get install -y "${missing[@]}"; fi
    if "$DRY_RUN"; then
        log 'Hent og verifiser LocalSend, installer mottak ved innlogging og Control Center for GNOME 46'
        return
    fi
    [[ -e "$target" ]] || first=true
    python3 "$DOTFILES_DIR/scripts/install-localsend.py" install
    copy_config "$src/localsend" "$HOME/.local/bin/localsend"
    copy_config "$src/$unit" "$target"
    copy_config "$src/$app.svg" "$data/icons/hicolor/scalable/apps/$app.svg"
    workspace
    # Use our own monochrome version of the Control Center glyph in the tray.
    sed 's/#2e3436/#ffffff/g' "$src/$uuid/airdrop-symbolic.svg" > "$WORK_DIR/tray.svg"
    gdk-pixbuf-thumbnailer -s 32 "$WORK_DIR/tray.svg" "$WORK_DIR/tray.png"
    local assets="$HOME/.local/opt/localsend/current/data/flutter_assets/assets/img"
    if ! cmp -s "$WORK_DIR/tray.png" "$assets/logo-32-white.png"; then
        install -m 644 "$WORK_DIR/tray.png" "$assets/logo-32-white.png"
    fi
    sed "s|^Exec=.*|Exec=\"$HOME/.local/bin/localsend\"|" "$src/$app.desktop" > "$WORK_DIR/$app.desktop"
    copy_config "$WORK_DIR/$app.desktop" "$data/applications/$app.desktop"

    if gnome-shell --version 2>/dev/null | grep -q ' 46\.'; then
        local file
        link_config "$DOTFILES_DIR/config/bin/flameshot-capture.sh" "$HOME/.local/bin/flameshot-capture"
        for file in "$src/$uuid/"{*.js,*.svg,*.css,metadata.json,schemas/*.xml}; do
            copy_config "$file" "$ext/${file#"$src/$uuid/"}"
        done
        glib-compile-schemas --strict "$ext/schemas"
        python3 "$DOTFILES_DIR/scripts/install-localsend.py" activate
    else
        warn 'Hurtigmenyen krever GNOME 46. LocalSend kan brukes fra appmenyen.'
    fi
    systemctl --user daemon-reload
    # Preserve an explicit Off choice on subsequent updates.
    if "$first"; then systemctl --user enable --now "$unit"; fi
}
