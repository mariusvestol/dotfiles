#!/usr/bin/env bash

setup_rice() {
    local repository="${DOTFILES_RICE_REPOSITORY:-https://github.com/mariusvestol/whitesur-rice.git}"
    local branch="${DOTFILES_RICE_BRANCH:-main}"
    local checkout="$DOTFILES_DIR/.theme-repos/whitesur-rice"
    if "$DRY_RUN"; then
        log "Hent siste $branch fra $repository og kjør rice/install.sh"
        log 'Ubuntu Rice oppdaterer GTK, bakgrunnspar, Chrome/Slack, GDM-innlogging og Revolve Glitch som boot-tema'
        log 'Installer/aktiver mikrofonutvidelsen og sjekk manglende Bluetooth-stereo via Rice'
        log 'Sudo brukes til manglende pakker og endret Plymouth/GDM; uendrede systemtemaer hoppes over'
        return
    fi
    [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]] || die 'Kjør ./update.sh --only rice fra GNOME-sesjonen.'
    require_command git
    if [[ ! -e "$checkout" ]]; then
        run mkdir -p -- "$(dirname -- "$checkout")"
        run git clone --depth 1 --single-branch --branch "$branch" "$repository" "$checkout"
    else
        [[ "$(git -C "$checkout" remote get-url origin)" == "$repository" ]] || die "Uventet origin i $checkout"
        [[ -z "$(git -C "$checkout" status --porcelain)" ]] || die "Lokale endringer i $checkout må tas vare på før oppdatering."
        local current_branch
        current_branch="$(git -C "$checkout" branch --show-current)"
        if [[ "$current_branch" != "$branch" && ! ( "$current_branch" == ubuntu-rice && "$branch" == main ) ]]; then
            die "Uventet gren i $checkout: $current_branch"
        fi
        # Old --single-branch clones only fetch ubuntu-rice by default. Name the
        # destination ref explicitly so main exists even in those checkouts.
        run git -C "$checkout" fetch origin "refs/heads/$branch:refs/remotes/origin/$branch"
        if [[ "$current_branch" == ubuntu-rice && "$branch" == main ]]; then
            git -C "$checkout" merge-base --is-ancestor HEAD origin/main || \
                die "Lokale commits i $checkout må tas vare på før overgang til main."
            if git -C "$checkout" show-ref --verify --quiet refs/heads/main; then
                git -C "$checkout" merge-base --is-ancestor main origin/main || \
                    die "Den lokale main-grenen i $checkout har egne commits."
                run git -C "$checkout" switch main
            else
                run git -C "$checkout" switch --no-track --create main origin/main
            fi
            run git -C "$checkout" remote set-branches --add origin main
            run git -C "$checkout" branch --set-upstream-to=origin/main main
        fi
        run git -C "$checkout" merge --ff-only "origin/$branch"
    fi
    log "Ubuntu Rice: $branch ($(git -C "$checkout" rev-parse --short HEAD))"
    [[ -f "$checkout/rice/install.sh" ]] || die 'Ubuntu Rice-repoet mangler rice/install.sh.'
    local first_install=false
    if [[ ! -e "${XDG_STATE_HOME:-$HOME/.local/state}/whitesur-rice/revision" ]]; then
        first_install=true
    fi
    run bash "$checkout/rice/install.sh"
    if "$first_install"; then
        /usr/bin/python3 "$DOTFILES_DIR/scripts/first-background.py"
    fi
}
