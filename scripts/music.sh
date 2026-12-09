#!/usr/bin/env bash

setup_music() {
    local repository="${DOTFILES_MUSIC_REPOSITORY:-https://github.com/mariusvestol/gnome-music.git}"
    local checkout="$DOTFILES_DIR/.app-repos/gnome-music"
    if "$DRY_RUN"; then
        log "Hent siste main fra $repository og kjør install.sh"
        log 'Installer din Music-versjon med kø, equalizer og egne farger; sudo brukes bare til manglende pakker'
        return
    fi
    require_command git
    if [[ ! -e "$checkout" && ! -L "$checkout" ]]; then
        run mkdir -p -- "$(dirname -- "$checkout")"
        run git clone --depth 1 --single-branch --branch main "$repository" "$checkout"
    else
        [[ "$(git -C "$checkout" remote get-url origin)" == "$repository" ]] || die "Uventet origin i $checkout"
        [[ -z "$(git -C "$checkout" status --porcelain)" ]] || die "Lokale endringer i $checkout må tas vare på før oppdatering."
        [[ "$(git -C "$checkout" branch --show-current)" == main ]] || die "Music må stå på main i $checkout."
        run git -C "$checkout" fetch origin refs/heads/main:refs/remotes/origin/main
        git -C "$checkout" merge-base --is-ancestor HEAD origin/main || \
            die "Lokale commits eller avvikende historikk i $checkout må tas vare på før oppdatering."
        run git -C "$checkout" merge --ff-only origin/main
    fi
    log "Music: main ($(git -C "$checkout" rev-parse --short HEAD))"
    [[ -f "$checkout/install.sh" ]] || die 'Music-repoet mangler install.sh.'
    run bash "$checkout/install.sh"
}
