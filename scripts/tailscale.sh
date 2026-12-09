#!/usr/bin/env bash

setup_tailscale() {
    if ! command -v tailscale >/dev/null 2>&1; then
        local distribution codename
        read -r distribution codename < <(
            # shellcheck source=/dev/null
            source /etc/os-release
            printf '%s %s\n' "$ID" "${VERSION_CODENAME:-}"
        )
        case "$distribution" in
            ubuntu|debian) ;;
            *) die "Tailscale-installasjonen støtter Ubuntu og Debian; fant $distribution." ;;
        esac
        [[ "$codename" =~ ^[a-z][a-z0-9-]+$ ]] || die 'Mangler gyldig VERSION_CODENAME i /etc/os-release.'
        bootstrap
        workspace
        # Use the signed stable repository and key paths published by Tailscale.
        # https://pkgs.tailscale.com/stable/
        local repository="https://pkgs.tailscale.com/stable/$distribution"
        download "$repository/$codename.noarmor.gpg" "$WORK_DIR/tailscale.gpg"
        download "$repository/$codename.tailscale-keyring.list" "$WORK_DIR/tailscale.list"
        run sudo install -d -m 0755 /usr/share/keyrings
        run sudo install -m 0644 "$WORK_DIR/tailscale.gpg" /usr/share/keyrings/tailscale-archive-keyring.gpg
        run sudo install -m 0644 "$WORK_DIR/tailscale.list" /etc/apt/sources.list.d/tailscale.list
        run sudo apt-get update
        run sudo apt-get install -y tailscale
    fi
    if command -v systemctl >/dev/null 2>&1; then
        if ! systemctl is-enabled --quiet tailscaled || ! systemctl is-active --quiet tailscaled; then
            run sudo systemctl enable --now tailscaled
        fi
    else
        warn 'Tailscale er installert, men tailscaled må startes manuelt på dette systemet.'
    fi
    if "$DRY_RUN"; then
        log 'Behold eksisterende Tailscale-innlogging; vis innloggingskommando ved behov'
        return
    fi
    local state
    if state="$(tailscale status --json 2>/dev/null | python3 -c 'import json, sys; print(json.load(sys.stdin).get("BackendState", "unknown"))' 2>/dev/null)" \
        && [[ "$state" == Running ]]; then
        log 'Tailscale er installert og tilkoblet'
    else
        log 'Tailscale er installert. Koble til ved behov: sudo tailscale up'
    fi
}
