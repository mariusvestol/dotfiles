#!/usr/bin/env bash

setup_geogebra() {
    local repository="${DOTFILES_GEOGEBRA_REPOSITORY:-https://github.com/mariusvestol/geogebra.git}"
    local arch revision installed package
    local -a missing=()
    if "$DRY_RUN"; then
        log "GeoGebra Discovery: sjekk master i $repository"
        log 'Bygg ved behov fra verifisert grunnpakke med OpenJDK 21. Sett opp ikon, CAS og .ggb/.ggt i GNOME.'
        return
    fi
    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64|arm64) ;;
        *) warn "GeoGebra Discovery støttes ikke på $arch. Hopper over."; return ;;
    esac
    require_command git
    require_command python3
    revision="$(git ls-remote --exit-code "$repository" refs/heads/master)"
    revision="${revision%%[[:space:]]*}"
    [[ "$revision" =~ ^[a-f0-9]{40}$ ]] || die 'Ugyldig GeoGebra-revisjon.'
    log "GeoGebra Discovery: master (${revision:0:12})"
    installed="$(dpkg-query -W -f='${db:Status-Status} ${Version}' geogebra-discovery 2>/dev/null || true)"
    local build=true
    if [[ -x /usr/bin/geogebra-discovery && -x /opt/geogebra-discovery/bin/desktop &&
          -s /opt/geogebra-discovery/lib/desktop.jar &&
          -s /usr/share/pixmaps/geogebra-discovery.png ]] &&
       python3 "$DOTFILES_DIR/scripts/build-geogebra.py" --current "$revision" "$installed"; then
        build=false
    fi

    local -a needs=(desktop-file-utils shared-mime-info)
    if "$build"; then needs+=(openjdk-21-jdk-headless default-jre); fi
    for package in "${needs[@]}"; do
        if [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)" != installed ]]; then
            missing+=("$package")
        fi
    done
    if ((${#missing[@]})); then
        bootstrap
        run sudo apt-get install -y "${missing[@]}"
    fi
    if "$build"; then
        workspace
        run python3 "$DOTFILES_DIR/scripts/build-geogebra.py" "$WORK_DIR" "$repository" "$revision" "$arch"
        run sudo apt-get install -y --reinstall "$WORK_DIR/geogebra-discovery.deb"
    fi
    setup_geogebra_desktop
}

setup_geogebra_desktop() {
    local src="$DOTFILES_DIR/config/geogebra" data="${XDG_DATA_HOME:-$HOME/.local/share}"
    local app=io.github.mariusvestol.Geogebra.desktop prefs="$HOME/.java/.userPrefs/geogebra50"
    local icon="$data/icons/hicolor/512x512/apps/geogebra-discovery-apt.png"
    link_config /usr/share/pixmaps/geogebra-discovery.png "$icon"
    copy_config "$src/$app" "$data/applications/$app"
    copy_config "$src/geogebra-discovery.desktop" "$data/applications/geogebra-discovery.desktop"
    copy_config "$src/geogebra-discovery.xml" "$data/mime/packages/geogebra-discovery.xml"
    update-mime-database -n "$data/mime"
    update-desktop-database "$data/applications"
    # Only seed the first-launch choice. Existing Java profiles can contain private data.
    if [[ ! -e "$prefs/prefs.xml" && ! -L "$prefs/prefs.xml" ]]; then
        (umask 077; mkdir -p -- "$prefs"; cp --update=none "$src/prefs.xml" "$prefs/prefs.xml")
    fi
}
