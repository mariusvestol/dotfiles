#!/usr/bin/env bash

bootstrap() {
    "$BOOTSTRAPPED" && return
    require_command apt-get
    require_command sudo
    run sudo apt-get update
    run sudo apt-get install -y ca-certificates curl gnupg git python3
    BOOTSTRAPPED=true
}

setup_packages() {
    bootstrap
    local -a packages=()
    mapfile -t packages < <(read_entries "$DOTFILES_DIR/linux/packages.txt")
    if ((${#packages[@]})); then
        run sudo apt-get install -y "${packages[@]}"
    fi
}

install_deb() {
    local command="$1" url="$2" name="$3"
    if command -v "$command" >/dev/null 2>&1; then return; fi
    workspace
    download "$url" "$WORK_DIR/$name.deb"
    run sudo apt-get install -y "$WORK_DIR/$name.deb"
}

add_repository() {
    local name="$1" key_url="$2" repository="$3"
    workspace
    download "$key_url" "$WORK_DIR/$name.asc"
    run gpg --batch --yes --dearmor --output "$WORK_DIR/$name.gpg" "$WORK_DIR/$name.asc"
    run sudo install -d -m 0755 /etc/apt/keyrings
    run sudo install -m 0644 "$WORK_DIR/$name.gpg" "/etc/apt/keyrings/$name.gpg"
    local entry="deb [signed-by=/etc/apt/keyrings/$name.gpg] $repository"
    if "$DRY_RUN"; then
        printf '  %s -> /etc/apt/sources.list.d/%s.list\n' "$entry" "$name"
    else
        printf '%s\n' "$entry" > "$WORK_DIR/$name.list"
        sudo install -m 0644 "$WORK_DIR/$name.list" "/etc/apt/sources.list.d/$name.list"
    fi
    run sudo apt-get update
}

setup_apps() {
    bootstrap
    local architecture
    architecture="$(dpkg --print-architecture)"
    if [[ "$architecture" == amd64 ]]; then
        install_deb google-chrome 'https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb' chrome
        install_deb code 'https://code.visualstudio.com/sha/download?build=stable&os=linux-deb-x64' vscode
        install_deb slack 'https://slack.com/api/desktop.latestRelease?arch=x64&variant=deb&redirect=true' slack
        if ! command -v spotify >/dev/null 2>&1; then
            add_repository spotify 'https://download.spotify.com/debian/pubkey_5384CE82BA52C83A.asc' \
                'https://repository.spotify.com stable non-free'
            run sudo apt-get install -y spotify-client
        fi
    else
        warn "Chrome, VS Code, Slack og Spotify-installasjonen støtter foreløpig bare amd64; hopper over på $architecture."
    fi
    if ! command -v glow >/dev/null 2>&1; then
        add_repository charm 'https://repo.charm.sh/apt/gpg.key' 'https://repo.charm.sh/apt/ * *'
        run sudo apt-get install -y glow
    fi
    local line
    local -a snap_args=()
    if ! command -v snap >/dev/null 2>&1; then run sudo apt-get install -y snapd; fi
    while IFS= read -r line; do
        read -r -a snap_args <<< "$line"
        if ! command -v snap >/dev/null 2>&1 || ! snap list "${snap_args[0]}" >/dev/null 2>&1; then
            run sudo snap install "${snap_args[@]}"
        fi
    done < <(read_entries "$DOTFILES_DIR/linux/snaps.txt")

    if command -v code >/dev/null 2>&1 || { "$DRY_RUN" && [[ "$architecture" == amd64 ]]; }; then
        while IFS= read -r line; do
            run code --install-extension "$line"
        done < <(read_entries "$DOTFILES_DIR/config/vscode/extensions.txt")
    fi
}
