#!/usr/bin/env bash
# Shared by setup.sh; no work is performed when this file is sourced.
# Shared variables are consumed by the other sourced modules.
# shellcheck disable=SC2034
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
BACKUP_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/backups/$(date +%Y%m%d-%H%M%S)-$$"
WORK_DIR=''
# shellcheck disable=SC2034
BOOTSTRAPPED=false

log() { printf '\n--- %s ---\n' "$*"; }
warn() { printf 'Merk: %s\n' "$*" >&2; }
die() { printf 'Feil: %s\n' "$*" >&2; exit 1; }
run() {
    if "$DRY_RUN"; then
        printf '  '
        printf '%q ' "$@"
        printf '\n'
    else
        "$@"
    fi
}
require_command() {
    command -v "$1" >/dev/null 2>&1 || die "Mangler $1. Kjør først ./setup.sh --only packages."
}
workspace() {
    if [[ -z "$WORK_DIR" ]]; then
        if "$DRY_RUN"; then
            WORK_DIR='/tmp/dotfiles-preview'
        else
            WORK_DIR="$(mktemp -d -t dotfiles.XXXXXXXX)"
        fi
    fi
}
cleanup() {
    if ! "$DRY_RUN" && [[ -n "$WORK_DIR" && -d "$WORK_DIR" ]]; then
        rm -rf -- "$WORK_DIR"
    fi
}
download() {
    run curl --fail --show-error --location --retry 3 --connect-timeout 20 \
        --output "$2" "$1"
}
backup() {
    local target="$1" destination="$BACKUP_DIR$1"
    if [[ -e "$target" || -L "$target" ]]; then
        run mkdir -p -- "$(dirname -- "$destination")"
        run cp -a -- "$target" "$destination"
        log "Sikkerhetskopi: $destination"
    fi
}
link_config() {
    local source="$1" target="$2" destination="$BACKUP_DIR$2"
    if [[ -L "$target" && "$(readlink -f -- "$target")" == "$source" ]]; then
        return
    fi
    if [[ -e "$target" || -L "$target" ]]; then
        run mkdir -p -- "$(dirname -- "$destination")"
        run mv -- "$target" "$destination"
        log "Sikkerhetskopi: $destination"
    fi
    run mkdir -p -- "$(dirname -- "$target")"
    run ln -s -- "$source" "$target"
}

# Read package/extension lists without eval; allow blank lines and comments.
read_entries() {
    sed -e 's/#.*//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e '/^$/d' "$1"
}

copy_config() {
    local source="$1" target="$2"
    if [[ ! -L "$target" ]] && cmp -s -- "$source" "$target"; then return; fi
    backup "$target"
    run mkdir -p -- "$(dirname -- "$target")"
    run cp --remove-destination -- "$source" "$target"
}

# Runtime theme switches and btop itself write these files. Keep those writes
# outside Git, including when migrating the old symlinked glow directory.
runtime_config_dir() {
    local target="$1" saved="$BACKUP_DIR$1"
    if [[ -L "$target" ]]; then
        run mkdir -p -- "$(dirname -- "$saved")"
        run mv -- "$target" "$saved"
        run mkdir -p -- "$target"
        if [[ -d "$saved" ]] || "$DRY_RUN"; then run cp -aL -- "$saved/." "$target/"; fi
    else
        run mkdir -p -- "$target"
    fi
}
