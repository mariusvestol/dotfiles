#!/usr/bin/env bash

setup_rice() {
    local repository="${DOTFILES_RICE_REPOSITORY:-https://github.com/mariusvestol/whitesur-rice.git}"
    local branch="${DOTFILES_RICE_BRANCH:-ubuntu-rice}"
    local checkout="$DOTFILES_DIR/.theme-repos/whitesur-rice"
    if "$DRY_RUN"; then
        log "Hent siste $branch fra $repository og kjør rice/install.sh"
        log 'Ubuntu Rice bygger/installerer GTK-temaer, lys/mørk-bytte og bakgrunnspar; installerer bare manglende byggeverktøy'
        return
    fi
    [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]] || die 'Kjør ./update.sh --only rice fra GNOME-sesjonen.'
    require_command git
    if [[ ! -e "$checkout" ]]; then
        run mkdir -p -- "$(dirname -- "$checkout")"
        run git clone --depth 1 --single-branch --branch "$branch" "$repository" "$checkout"
    else
        [[ "$(git -C "$checkout" remote get-url origin)" == "$repository" ]] || die "Uventet origin i $checkout"
        [[ "$(git -C "$checkout" branch --show-current)" == "$branch" ]] || die "Uventet gren i $checkout"
        [[ -z "$(git -C "$checkout" status --porcelain)" ]] || die "Lokale endringer i $checkout må tas vare på før oppdatering."
        run git -C "$checkout" fetch origin "$branch"
        run git -C "$checkout" merge --ff-only "origin/$branch"
    fi
    [[ -f "$checkout/rice/install.sh" ]] || die 'Ubuntu Rice-repoet mangler rice/install.sh.'
    run bash "$checkout/rice/install.sh"
}
