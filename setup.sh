#!/usr/bin/env bash
set -Eeuo pipefail

DOTFILES_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DRY_RUN=false
ASSUME_YES=false
STEPS=(packages apps codex music geogebra config terminal gnome keyboard dock flameshot tailscale localsend rice)

usage() {
    cat <<'EOF'
Bruk: ./setup.sh [--only TRINN,...] [--dry-run] [--yes]

Trinn: packages, apps, codex, music, geogebra, config, terminal, gnome, keyboard, dock, flameshot, tailscale, localsend, rice (standard: alle)
Enkeltkomponenter: nvim, tmux, glow, btop
  --only config       Installer innstillinger uten sudo eller nedlasting.
  --only packages    Installer apt-pakker, inkludert Neovim og tmux.
  --only apps        Installer apper, glow, Snap-pakker og VS Code-temaer.
  --only music       Installer eller oppdater Music og terminalspilleren fra main.
  --only geogebra    Installer eller oppdater GeoGebra Discovery fra master med CAS og GNOME-oppsett.
  --only codex       Installer komplett Codex CLI eller reparer gammel dotfiles-installasjon.
  --only rice        Hent siste Ubuntu Rice, GDM-innlogging og Revolve Glitch-boot-tema.
  --only themes      Samme som rice (beholdt for eldre kommandoer).
  --only gnome       Last inn GNOME-innstillinger i gjeldende brukers sesjon.
  --only keyboard    Gjenopprett Windows/Super-oversikten og Alt/Ctrl-oppsettet.
  --only dock        Installer/aktiver dock og blur, ikoner og dock-innstillinger.
  --only terminal    Installer lys/mørk-bytte for terminal, glow og btop.
  --only flameshot   Installer skjermbildeverktøyet og fysisk venstre Alt+Shift+S.
  --only tailscale   Installer Tailscale og aktiver tailscaled ved oppstart.
  --only localsend   Installer LocalSend og redigerbare hurtigknapper i GNOME.
  --only nvim,glow,btop  Oppdater bare disse konfigurasjonene.
  --dry-run          Vis planlagte endringer uten å utføre dem.
  --yes              Last inn GNOME-innstillinger uten spørsmål.
  --help             Vis denne hjelpen.

Kjør som vanlig bruker. Sudo brukes til pakker, tailscaled og endrede Plymouth/GDM-temaer.
EOF
}

while (($#)); do
    case "$1" in
        --only)
            [[ $# -ge 2 && -n "$2" && "$2" != -* ]] || { usage >&2; exit 2; }
            IFS=',' read -r -a STEPS <<< "$2"
            shift 2
            ;;
        --dry-run) DRY_RUN=true; shift ;;
        --yes) ASSUME_YES=true; shift ;;
        -h|--help) usage; exit 0 ;;
        *) printf 'Ukjent argument: %s\n' "$1" >&2; usage >&2; exit 2 ;;
    esac
done
for step in "${STEPS[@]}"; do
    case "$step" in
        packages|apps|codex|music|geogebra|config|themes|gnome|keyboard|nvim|tmux|glow|btop|terminal|dock|flameshot|tailscale|localsend|rice) ;;
        *) printf 'Ukjent trinn: %s\n' "$step" >&2; exit 2 ;;
    esac
done
if ((EUID == 0)) && ! "$DRY_RUN"; then
    printf 'Kjør scriptet som vanlig bruker, uten sudo.\n' >&2
    exit 1
fi

# shellcheck source=scripts/common.sh
source "$DOTFILES_DIR/scripts/common.sh"
# shellcheck source=scripts/packages.sh
source "$DOTFILES_DIR/scripts/packages.sh"
# shellcheck source=scripts/config.sh
source "$DOTFILES_DIR/scripts/config.sh"
# shellcheck source=scripts/desktop.sh
source "$DOTFILES_DIR/scripts/desktop.sh"
# shellcheck source=scripts/dock.sh
source "$DOTFILES_DIR/scripts/dock.sh"
# shellcheck source=scripts/flameshot.sh
source "$DOTFILES_DIR/scripts/flameshot.sh"
# shellcheck source=scripts/rice.sh
source "$DOTFILES_DIR/scripts/rice.sh"
# shellcheck source=scripts/tailscale.sh
source "$DOTFILES_DIR/scripts/tailscale.sh"
# shellcheck source=scripts/localsend.sh
source "$DOTFILES_DIR/scripts/localsend.sh"
# shellcheck source=scripts/music.sh
source "$DOTFILES_DIR/scripts/music.sh"
# shellcheck source=scripts/geogebra.sh
source "$DOTFILES_DIR/scripts/geogebra.sh"
# shellcheck source=scripts/codex.sh
source "$DOTFILES_DIR/scripts/codex.sh"
trap 'printf "Feil på linje %s: %s\n" "$LINENO" "$BASH_COMMAND" >&2' ERR
trap cleanup EXIT

# Always run prerequisites before their consumers, regardless of --only order.
for step in packages apps codex music geogebra config nvim tmux glow btop gnome keyboard terminal dock flameshot tailscale localsend themes rice; do
    selected=false
    for requested in "${STEPS[@]}"; do
        if [[ "$requested" == "$step" ]]; then selected=true; break; fi
    done
    if "$selected"; then
        log "$step"
        "setup_$step"
    fi
done
log 'Ferdig. GNOME-endringer kan kreve utlogging og innlogging.'
