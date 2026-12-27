# Dotfiles

Mitt Ubuntu-oppsett for Neovim, tmux, glow, btop, Codex CLI, Music, GeoGebra, LocalSend, Flameshot, Tailscale, VS Code og GNOME med Ubuntu Rice.
Konfigurasjonene er hentet fra maskinen min. Neovim-pluginene er låst til
versjoner som fungerer med Neovim 0.9.5 i Ubuntu 24.04.

## Kom i gang

På en ny Ubuntu 24.04-installasjon åpner du en terminal i GNOME.
Mangler Git, kjør `sudo apt update && sudo apt install git` først.

```bash
git clone https://github.com/mariusvestol/dotfiles.git
cd dotfiles
./setup.sh --dry-run
./setup.sh
```

Kjør som vanlig bruker. Skriptet bruker sudo til pakker, Tailscale-tjenesten og endrede boot- og innloggingstemaer.
Svar ja til importen av GNOME-innstillinger for å få det lagrede skrivebordet.
Nedlasting av Chrome, VS Code og Slack er satt opp for amd64.
Dash to Dock og Blur my Shell installeres og aktiveres automatisk. Andre
utvidelser velges i Extension Manager.

## Oppdater alt

Etter førstegangsinstallasjonen trenger du bare én kommando fra dotfiles-mappen i GNOME.

```bash
./update.sh
```

Skriptet henter først siste `main` fra dotfiles-repoets `origin` og kjører den nye
versjonen med en gang. Det bruker bare fast-forward. På en annen gren, ved
lokale endringer i versjonerte filer eller ved egne commits stopper det før
innstillingene endres. En eldre klone uten denne funksjonen trenger
`git pull --ff-only` én siste gang.

Dette oppdaterer **Music, GeoGebra, Neovim, tmux, glow, btop, tastatur, terminal, dock, Flameshot, Tailscale, LocalSend og Ubuntu Rice**,
og installerer **Codex CLI** hvis det mangler eller reparerer den gamle dotfiles-installasjonen.
Det sjekker `main` for Music og Ubuntu Rice og `master` for GeoGebra. Det installerer manglende dock-utvidelser,
WhiteSur-ikoner og musepekere, Flameshot, Tailscale, Music-avhengigheter og byggeverktøy. Den store apt-/Snap-listen
kjøres ikke på nytt. Programmene Neovim,
glow og btop må allerede være installert; `packages` og `apps` brukes på en ny maskin.
Eksisterende konfigurasjoner sikkerhetskopieres før de erstattes.

Forhåndsvisning med `./update.sh --dry-run` og valg av enkelttrinn med
`--only` bruker den lokale versjonen av dotfiles uten å hente ny kode til selve repoet.

[Control Center og LocalSend](config/localsend/README.md) gir redigerbare hurtigknapper
og mottak fra iPhone i GNOME 46. LocalSend starter skjult ved innlogging.
Velg **Edit Controls** i hurtigmenyen for å endre oppsettet.

Docken bruker Dash to Dock, Blur my Shell, WhiteSur-light-ikoner, 56-pikslers
ikoner og favorittene fra det lagrede oppsettet. Blur-fargen påvirkes av
bakgrunnsbildet. Bare installerte apper legges i docken. Din Music-fork installeres
før dock-trinnet og brukes som Music-favoritt; vanlig GNOME Music er reservevalg.
På ny installasjon kan GNOME kreve **utlogging og innlogging** før utvidelsene
lastes. Ubuntu Dock deaktiveres først når Dash to Dock faktisk kjører.
Brukertjenesten `dotfiles-dock.service` fullfører aktiveringen etter innlogging.

**Windows/Super-tasten** åpner [GNOMEs aktivitetsoversikt](https://help.gnome.org/gnome-help/keyboard-key-super.html),
med vinduene og arbeidsområdene som på referanse-PC-en. `keyboard`-trinnet setter
`org.gnome.mutter overlay-key` til `Super_L` og fjerner den gamle
`altwin:swap_alt_win`-innstillingen som flyttet Windows-tasten. Ombyttingen av venstre
Alt/Ctrl beholdes, slik at Flameshot fortsatt bruker fysisk **Alt+Shift+S**.
Andre tastaturvalg, språk og snarveier beholdes. Endrede innstillinger sikkerhetskopieres
under `BACKUP/gnome/keyboard-input-sources.dconf` og `BACKUP/gnome/mutter.dconf`.
Dette skjer ved vanlig `./update.sh`; `./update.sh --only keyboard` gjør bare denne rettelsen.

## Kjør bare det du trenger

```bash
./setup.sh --only config --dry-run  # Se hvilke brukerfiler som endres
./setup.sh --only config            # Koble til innstillingene, uten sudo/nett
./setup.sh --only packages          # apt-verktøy, inkludert Neovim og tmux
./setup.sh --only apps              # Desktop-apper, glow, Snap og VS Code-temaer
./setup.sh --only music             # Music, terminalspilleren og byggeverktøy
./setup.sh --only geogebra          # GeoGebra Discovery med tilpasset CAS og ikon
./setup.sh --only codex             # Installer komplett Codex eller reparer gammel dotfiles-utgave
./setup.sh --only keyboard          # Windows/Super-oversikt og Alt/Ctrl-oppsett
./setup.sh --only rice              # Siste Ubuntu Rice, GTK-temaer og bakgrunnspar
./setup.sh --only themes            # Alias for rice
./setup.sh --only gnome             # Importer øvrige GNOME-innstillinger
./setup.sh --only dock              # Dock, blur, ikoner og favoritter
./setup.sh --only terminal          # Terminalprofiler og automatisk temabytte
./setup.sh --only flameshot         # Program, farger og fysisk venstre Alt+Shift+S
./setup.sh --only tailscale         # Tailscale og tjenesten ved oppstart
./setup.sh --only packages,config   # Flere trinn, i riktig rekkefølge
./setup.sh --only gnome --yes        # Importer GNOME uten spørsmål
```

`config` krever Python 3 og Git. `packages` og `apps` installerer
nedlastingsverktøyene før de brukes. `--dry-run` oppretter ingen filer,
installerer ingenting og endrer ingen innstillinger. Det sjekker hvilke
programmer som finnes, men verifiserer ikke at eksterne nedlastinger virker.

## Hva som lagres

| Del | I repoet | Installeres til |
| --- | --- | --- |
| Neovim | `config/nvim/` | `~/.config/nvim` (symlenke) |
| tmux | `config/tmux/tmux.conf` | `~/.tmux.conf` (symlenke) |
| glow | `config/glow/` | `~/.config/glow` og eventuell Snap-mappe (kopier) |
| btop | `config/btop/` | `~/.config/btop` (kopier, uten logger) |
| Temabytte | `config/bin/`, `config/systemd/user/` | `~/.local/bin/` og systemd-brukertjenester |
| Terminal | `gnome/terminal.dconf` | Automatisk temabytte også i gamle Orange Justise-faner; faste lys/mørk-valg beholdes |
| Flameshot | `config/flameshot/`, `config/bin/flameshot-capture.sh` | Farger og fysisk venstre `Alt+Shift+S` (`Ctrl+Shift+S` i GNOME) |
| Tailscale | `scripts/tailscale.sh` | Offisiell apt-pakke og systemtjenesten `tailscaled` |
| Codex CLI | `scripts/codex.sh`, `scripts/install-codex.py` | Komplett pakke i `$XDG_DATA_HOME/dotfiles/codex/` og symlenke `~/.local/bin/codex` |
| Music | Separat `gnome-music`-repo, grenen `main` | Din Music-app, med kø, equalizer og egne fargeinnstillinger |
| GeoGebra | Separat `geogebra`-repo, grenen `master`, og `config/geogebra/` | Debian-pakken `geogebra-discovery`, ikon, startmeny og filtyper |
| Ubuntu Rice | Separat `whitesur-rice`-repo, grenen `main` | GTK, Chrome, GDM-innlogging, bakgrunnspar og Revolve Glitch-boot-tema |
| Git | `config/.gitconfig` | Manglende navn/e-post legges til i global Git-konfigurasjon |
| VS Code | `config/vscode/` | Temainnstillinger flettes inn; temautvidelser installeres av `apps` |
| GNOME | `gnome/*.dconf` | Valgte desktop- og extension-innstillinger |

`XDG_CONFIG_HOME` og `XDG_STATE_HOME` respekteres. En eksisterende Snap-installasjon
av glow får også en kopi av innstillingene i `~/snap/glow/current/.config/glow/`.
Kjør `--only glow` igjen etter endringer i repoets glow-filer for å oppdatere begge kopiene.
Nye glow-installasjoner bruker [Charms apt-repo](https://github.com/charmbracelet/glow#installation).

Neovim-oppsettet inkluderer Telescope, filpanel, Git-graf, C/C++ med clangd,
Markdown-visning, Git blame, klikkbare feilmeldinger/GDB-breakpoints og et
tilpasset oransje/grått lyst tema med Kanagawa Wave i mørk modus. Se
[Neovim-veiledningen](config/nvim/README.md) for hurtigtaster og pluginoppsett.
Første oppstart trenger nett for å hente pluginene. `:Lazy restore` bruker
revisjonene i `lazy-lock.json`. Mason henter clangd ved første C/C++-oppstart.

Tmux-konfigurasjonen er kopiert fra `~/.tmux.conf` på denne PC-en. Den aktiverer
mus for scrolling, valg av paneler/vinduer og endring av panelstørrelse, og laster
RGB-støtten fra `~/.config/nvim/tmux-colors.conf`, som også ligger i repoet.
`./update.sh` inkluderer nå tmux. Oppdateringen sikkerhetskopierer den gamle filen
og laster konfigurasjonen inn i gjeldende tmux-server uten å avslutte sesjonene.
Hold **Shift** inne ved musebruk for terminalens vanlige tekstmarkering; uten Shift
håndteres musen av tmux eller programmet som kjører i panelet.

Glow bruker `light-orange.json` i
lys modus, mørkt standardtema i mørk modus og linjebredde 80. Btop bruker
`nvim-orange-light` / `nvim-wave-dark`. Tjenesten `terminal-theme-switch.service`
følger GNOME og oppdaterer begge programmene, også inne i tmux. Den oppdaterer
fargene i **Orange Justise (automatisk)**, som settes som standard, og i de to
eldre Orange Justise-profilene. Dermed følger også allerede åpne terminalvinduer
og faner systemets lys/mørk-bytte, uten å starte terminalen eller kommandoene på nytt.
Kjør `./update.sh --only terminal` én gang for å aktivere dette på et eksisterende oppsett.
De opprinnelige fargene ligger i egne profiler merket **alltid lys** og **alltid mørk**,
som også kan velges manuelt. Andre personlige profiler beholder sine egne farger.
Programmer med egne RGB-temaer, som Neovim, trenger fortsatt eget temabytte.
Skriften er Ubuntu Sans Mono 13;
palett, markør og gjennomsiktighet følger det lagrede oppsettet. Gamle btop-versjoner uten støtte
for sikker temaoppdatering må åpnes på nytt; nyere versjoner med SIGUSR2-handler
kan lastes om mens de kjører. VS Code bruker Orange Light og Orange Juice Theme.

Flameshot åpnes med **venstre Alt + Shift + S på det fysiske tastaturet**.
Fordi venstre Alt og Ctrl er byttet om, registrerer GNOME dette som **Ctrl + Shift + S**.
Flameshot-trinnet installerer manglende pakker og setter både tastaturbyttet og
snarveien, også når du bare kjører `--only flameshot`. Andre tastaturalternativer
beholdes; tidligere innstillinger lagres i `BACKUP/gnome/input-sources.dconf`.
En gammel `flameshot gui`-snarvei gjenbrukes, og andre snarveier beholdes. Dersom
en annen egendefinert snarvei bruker akkurat samme tastekombinasjon, frigjøres
den etter sikkerhetskopiering. Både snarveien og appmenyen bruker riktig Qt-backend
på Wayland og app-identiteten `org.flameshot.Flameshot`. Oppdateringen gir denne
appen skjermbildetillatelse i GNOME, som beskrevet i
[Flameshots veiledning](https://flameshot.org/docs/guide/wayland-help/), og sjekker at
tillatelsen ble lagret. Andre appers tillatelser beholdes; tidligere Flameshot-valg
lagres i `BACKUP/gnome/flameshot-permission.json`. Dette krever ikke Flatpak.
Hvis Flameshot allerede kjører ved første oppdatering, avslutt det via
systemstatusikonet én gang; neste snarvei starter det med det nye oppsettet.
Farger og valgene `saveAfterCopy=false` og `copyOnDoubleClick=false` flettes inn
uten å endre egen lagringsmappe eller historikk. Marker et område, slipp musen og
juster eller tegn før **Ctrl+C** kopierer det. **Esc** avbryter; **Ctrl+S** lagrer bare når du selv velger det.

På **GNOME/Wayland** installerer Flameshot-trinnet også
[Disable Screenshot Flash and Sound](https://extensions.gnome.org/extension/10009/disable-screenshot-flash-and-sound/)
i en utgave kompatibel med GNOME-versjonen. Den fjerner GNOMEs forhåndsblink og
kameralyd når Flameshot henter bildet som markeringsvinduet bruker.
**Logg ut og inn én gang etter første installasjon**, slik at GNOME laster utvidelsen.
Skriptet viser om den er aktiv eller venter på ny innlogging. Andre animasjoner,
lyder, skjermbildetillatelser og GNOMEs egen skjermbildemeny beholdes. Utvidelsen
installeres ikke på X11, der denne PC-ens Flameshot allerede åpnes uten blink.
Eksisterende utvidelser beholdes; endret utvidelsesvalg sikkerhetskopieres i
`BACKUP/gnome/flameshot-extensions.dconf`. En installert kompatibel utgave brukes
igjen uten ny nedlasting.

Tailscale installeres automatisk av `setup.sh` og `update.sh` hvis det mangler.
Skriptet bruker [Tailscales offisielle, signerte stable-repo](https://pkgs.tailscale.com/stable/)
for Ubuntu/Debian og aktiverer `tailscaled` ved oppstart. Eksisterende innlogging
beholdes. På en ny maskin kobler du til kontoen med `sudo tailscale up` og åpner
innloggingslenken som vises, som beskrevet i [Tailscales Linux-veiledning](https://tailscale.com/docs/install/linux).
Dette gjøres én gang; installasjonen kjører ikke `tailscale up` på nytt på dine vegne.

## Codex CLI

`./setup.sh`, `./update.sh` og `./update.sh --only codex` installerer en komplett
Codex-pakke hvis `codex` mangler. De reparerer også den gamle dotfiles-utgaven som
bare installerte én programfil og kunne gi **“this CLI has no complete local package”**.
Eksisterende npm-/nvm-installasjoner beholdes, inkludert versjonen på referanse-PC-en.
Innlogging og innstillinger i `~/.codex` endres ikke av dotfiles-installasjonen.

På en ny maskin hentes den siste stabile Linux-utgaven fra
[OpenAIs offisielle Codex-repo](https://github.com/openai/codex#installing-and-running-codex-cli),
for x86_64 eller arm64, som `codex-package-…tar.gz`. SHA-256, pakkemanifest,
hjelpeprogrammer og versjon kontrolleres før pakken tas i bruk. Alle ressurser
beholdes samlet i `${XDG_DATA_HOME:-~/.local/share}/dotfiles/codex/`, og
`~/.local/bin/codex` peker til pakkens programfil. Dette krever ikke Node/npm eller sudo.
Den gamle programfilen beholdes frem til den nye pakken er validert, og sikkerhetskopieres
i `${XDG_STATE_HOME:-~/.local/state}/dotfiles/backups/codex-*/codex` før byttet.
Start med `codex`, eller `~/.local/bin/codex` dersom mappen ennå ikke er i `PATH`.
Ubuntus standard `~/.profile` legger til denne mappen ved neste innlogging.
Logg inn ved første oppstart på den nye maskinen; innlogging og tokens synkroniseres ikke.
Gjentatt kjøring beholder en komplett Codex-versjon uten ny nedlasting. Manglende
hjelpeprogrammer i dotfiles-pakken repareres ved neste kjøring. Ingen `--no-daemon`-omvei trengs.

## GeoGebra Discovery fra egen fork

`./setup.sh` og `./update.sh` følger [geogebra/master](https://github.com/mariusvestol/geogebra/tree/master).
Bruk `./update.sh --only geogebra` for bare denne appen. Åpne **Geogebra** i
startmenyen, eller kjør `geogebra-discovery`. Du får samme ikon, rettelsen for
døde taster og redigering av eksponenter direkte i CAS som på referanse-PC-en.
GNOME registrerer appen for `.ggb` og `.ggt` og skjuler den doble menyoppføringen.
Nye profiler hopper over innloggingsvinduet. Eksisterende Java-innstillinger,
innlogginger og dokumenter beholdes lokalt.

På Ubuntu 24.04 (amd64 og arm64) bygger skriptet pakken i en midlertidig mappe.
Det verifiserer SHA-256 for [grunnpakken](https://github.com/kovzol/geogebra/releases/tag/v5.0.641.0-2026Dec22),
kompilerer endrede Java-filer for skrivebordsappen med OpenJDK 21 og legger
inn startskriptet og ikonet fra forken. Sudo brukes til manglende pakker og
installasjon av den ferdige `.deb`-filen. Utviklingskopien i `~/geogebra` brukes ikke.

Referanseversjonen `+mv2` gjenkjennes direkte. Senere bygg får Git-revisjonen
i versjonsnummeret. Når samme revisjon er installert,
oppdateres bare skrivebordsoppsettet. Ved bytte av grunnversjon eller endringer
utenfor den støttede Java-koden kan [byggeskriptet](scripts/build-geogebra.py)
trenge en oppdatering.

## Music fra eget repo

`./setup.sh` og `./update.sh` installerer din versjon fra
[gnome-music/main](https://github.com/mariusvestol/gnome-music/tree/main).
Bruk `./update.sh --only music` for å oppdatere bare Music. Hver kjøring henter
siste `main` og kjører appens `install.sh --with-terminal`. Dermed følger også nye
installasjonsregler og avhengigheter med uten endringer i dotfiles.
Sudo brukes bare når nødvendige Ubuntu-pakker mangler. Det er ingen tidsstyrt oppdatering.

Åpne **Music** fra startmenyen eller skriv `music` i terminalen.
Begge bruker samme avspillingsmotor. Første bygg laster ned Rust-avhengigheter
og kan ta noen minutter. Installasjonen bruker Rust og Cargo 1.88 eller nyere
hvis de finnes, ellers installerer den `cargo-1.91` fra Ubuntu.
Hvis `~/.local/bin` er ny, kan du bruke `~/.local/bin/music` frem til neste innlogging.
På en ny disk må du overføre musikken, lydbøkene og personlige bibliotekdata separat.

Appen kjøres fra `.app-repos/gnome-music`, som holdes utenfor dotfiles-historikken.
Behold denne mappen; startmenyen peker på den. En eventuell utviklingskopi i
`~/gnome-music` beholdes. Arbeid som skal deles med andre maskiner må pushes
til Music-repoets `main`. Oppdateringen stopper ved lokale endringer, egne commits
eller avvikende historikk i den administrerte kopien. `DOTFILES_MUSIC_REPOSITORY`
kan overstyre repo-adressen; grenen er alltid `main`.

Ved første installasjon i GNOME med tom Music-profil brukes [lagrede innstillinger](gnome/music.dconf)
for oransje aksent i lys og mørk modus, equalizer og 8,7 sekunders overgang mellom sanger.
App-ID-en er fortsatt `org.gnome.Music.Mod`. Eksisterende lyd- og fargevalg beholdes.
Musikkfiler og spillelister endres ikke av installasjonen.
En tidligere startmenyoppføring sikkerhetskopieres i
`~/.local/state/gnome-music-mod/backups/` før den erstattes. En ny kjøring
reparerer også manglende ressurser, ikoner eller startmenyoppføring.
Åpne Music på nytt etter en oppdatering for å bruke den nye versjonen.

## Ubuntu Rice fra eget repo

`./update.sh --only rice` henter siste `main` fra
[whitesur-rice](https://github.com/mariusvestol/whitesur-rice/tree/main) og
kjører `rice/install.sh`. Temaer, bakgrunner og installasjonsregler vedlikeholdes
der. Nye endringer blir med neste gang `update.sh` kjøres, uten endring i dette repoet.
Det er ingen tidsstyrt oppdatering. Uendret installert revisjon bygges ikke på nytt.

Første gang Rice installeres via dotfiles, erstattes standardparet WhiteSur Nord
med **Kobberspor 32:9** for lys og mørk modus. Vanlige oppdateringer beholder motivet du har valgt.

Rice installerer og aktiverer også mikrofonutvidelsen som lar GNOMEs knapp og
volumskyver følge valgt WirePlumber-mikrofon på GNOME 46. `pipewire-bin` installeres
hvis det mangler. **Logg ut og inn én gang** etter første installasjon eller endret
utvidelse. Andre utvidelser beholdes; ingen manuell aktiveringskommando trengs.

Ved hver oppdatering sjekkes også Bluetooth-stereo: Et tilkoblet, paret headset
med A2DP-støtte får et forsøk på å koble til stereoprofilen hvis den mangler.
Fungerende profiler og avslåtte lydkort beholdes, og reparasjonen utsettes ved
mikrofonbruk. Ingen lydtjenester startes på nytt. Ha headsettet tilkoblet under
oppdateringen; eventuelle enhetsfeil vises uten å stoppe resten av installasjonen.
Begge lydrettelsene kjøres også når GTK-temaet er uendret, gjennom `./update.sh`
eller bare `./update.sh --only rice`. Implementasjonen følger Rice-repoets `main`.

Arbeidskopien ligger i `.theme-repos/whitesur-rice`. Oppdateringen bruker
fast-forward og stopper ved lokale endringer eller avvikende historikk.
Eldre arbeidskopier på `ubuntu-rice` flyttes automatisk til `main` når de er rene
og historikken tillater det. Oppdateringen viser gren og commit som installeres.
`DOTFILES_RICE_REPOSITORY` og `DOTFILES_RICE_BRANCH` kan overstyre kilden.
Ikonene styres fortsatt av dock-trinnet. Ubuntu Rice følger GNOMEs lys/mørk-valg;
noen GTK 4-apper må åpnes på nytt for å lese ny CSS. Velg WhiteSur Nord eller
Mojave Nord én gang i bakgrunnsvelgeren for et matchende lys/mørk-par.

Google Chrome og Slack får GNOMEs tittellinje med WhiteSur-vindusknapper til venstre
via Rice. Oppstart fra docken/appmenyen bruker X11, via Xwayland i en Wayland-sesjon,
for å få samme ramme som referanse-PC-en. Xwayland installeres hvis det mangler.
Skrivebordet beholder sin valgte sesjon. Chrome får også GTK-tema og systemets lys/mørk-modus.
Slack settes automatisk til **Preferences → Appearance → Color Mode → System**, slik
at også innholdet følger systemets lys/mørk-valg. Bare dette utseendevalget endres;
innlogginger, arbeidsområder og øvrige innstillinger beholdes, med privat sikkerhetskopi.
Hvis programmene er åpne når du oppdaterer, avslutt dem helt via **Avslutt** i
appmenyen og åpne dem igjen fra docken/appmenyen én gang.
Integrasjonen og lokale sikkerhetskopier av profilinnstillinger vedlikeholdes av
Rice-repoet, og følger med `./update.sh --only rice`.

**Revolve Glitch er standard oppstartsanimasjon.** Rice-trinnet installerer manglende
Plymouth-pakker, registrerer temaene og velger Revolve. Endrede boot-filer eller feil
standardvalg oppdateres med sudo, inkludert initramfs for neste oppstart. Hvis alt
allerede er riktig, hoppes denne systemendringen over. Mainframe er også tilgjengelig
for manuelt valg; en vanlig Rice-oppdatering velger Revolve igjen.

**Innloggingsskjermen før skrivebordet er GDM.** Rice-trinnet installerer et eget
mørkt Rice-tema der. Bakgrunnen følger automatisk bildet du velger i GNOME,
inkludert aktiv lys/mørk-variant, via `whitesur-rice-background.service`.
Første aktivering krever sudo; senere bildebytter synkroniseres uten passord eller
ny kjøring av `update.sh`. En egen PNG-kopi gjør bildet tilgjengelig før innlogging.
Temaet vises når GDM starter igjen, for eksempel ved neste omstart. Skriptet avslutter
ikke økten din. Revolve Glitch er fortsatt den separate oppstartsanimasjonen.
GDM-temaet pakkes separat fra Yaru, og tidligere temavalg kan gjenopprettes med
`sudo python3 .theme-repos/whitesur-rice/rice/gdm.py --restore`.

Ubuntu Rice tar egne sikkerhetskopier under `~/.local/state/whitesur-rice/backups/`.
Se [installasjonsveiledningen](https://github.com/mariusvestol/whitesur-rice/blob/main/rice/README.md)
for gjenoppretting og manuell nybygging.

## Eksisterende innstillinger og sikkerhetskopier

Når `config` erstatter en fil eller mappe med en symlenke, flyttes originalen
først til `~/.local/state/dotfiles/backups/<tidspunkt>-<prosess>/`.
Det gjelder også hele `.git`-mappen hvis Neovim-konfigurasjonen allerede er
et separat Git-repo. Den opprinnelige absolutte stien beholdes under backupmappen.
Gjentatt kjøring beholder riktige symlenker og oppretter ingen unødvendige kopier.

Eksisterende Git-identitet, aliaser, signering og andre Git-innstillinger beholdes.
VS Code-filen leses som JSONC, slik at kommentarer og avsluttende komma er tillatt.
Andre innstillingsverdier beholdes. Hvis temaverdiene må endres, lagres en
sikkerhetskopi før filen skrives som formatert JSON; kommentarer følger med i
sikkerhetskopien. Ugyldig JSONC stopper `config` før de andre brukerfilene endres.

For å angre en symlenke: fjern selve lenken og flytt originalen tilbake fra
stien som ble skrevet ut. Eksempel for standardplasseringen til Neovim:

```bash
# Erstatt BACKUP med riktig mappe fra installasjonsloggen.
unlink ~/.config/nvim
mv "BACKUP$HOME/.config/nvim" ~/.config/nvim
```

WhiteSur bruker sine egne installasjonsscript og endrer også temaressurser,
blant annet GTK4- og Firefox-styling. Disse endringene dekkes ikke av
sikkerhetskopien for `config`.

## Pakker og GNOME

- `linux/packages.txt`: apt-pakker, én per linje.
- `linux/snaps.txt`: Valgfri liste over Snap-pakker, én per linje med eventuelle flagg. Listen er tom som standard.
- `config/vscode/extensions.txt`: VS Code-utvidelser, én ID per linje.
- `linux/gnome-extensions.txt`: GNOME-utvidelser; dock og blur håndteres automatisk.

Pakkelistene støtter tomme linjer og kommentarer med `#`.
Chrome og VS Code hentes fra leverandørene, Slack via lenken til siste deb-utgave.
glow bruker en egen apt-nøkkel avgrenset med `signed-by`.
Firefox, Spotify og Todoist installeres ikke automatisk.
Eksisterende apper beholdes, også dersom de allerede er installert med Snap.
Blender installeres med apt fra Ubuntu-arkivet under `apps`-trinnet.

GNOME-filene inneholder et utvalg av innstillingene: tema, norske taster,
tastemodifikatorer, dock, blur og hurtigtaster. App-grupper fra Vivado,
varslingshistorikk, skjermtilkoblinger og automatisk deaktivering av hvilemodus
inngår ikke. `dock`-trinnet aktiverer Dash to Dock og Blur my Shell og bevarer
andre aktive utvidelser. Ubuntu Dock deaktiveres når erstatningen er aktiv.

Bakgrunnsstiene i `desktop.dconf` er relative til
`~/.local/share/backgrounds/`, slik WhiteSur installerer dem.
Scriptet gjør dem om til URI-er for den aktuelle brukeren før import.
Manglende bakgrunner lar de eksisterende bildevalgene stå, og dock-favoritter
velges bare blant installerte `.desktop`-filer, med støtte for deb- og Snap-navn.
**Bruk `setup.sh --only gnome` for import**, slik at disse tilpasningene utføres.

Før import lagres begge eksisterende dconf-grenene under backupmappens `gnome/`.
For å gjenopprette nøyaktig den tidligere tilstanden, nullstill først de to
berørte grenene og last deretter inn sikkerhetskopiene:

```bash
dconf reset -f /org/gnome/desktop/
dconf reset -f /org/gnome/shell/
dconf load /org/gnome/desktop/ < BACKUP/gnome/desktop.dconf
dconf load /org/gnome/shell/ < BACKUP/gnome/shell.dconf
```

Hvis du også vil angre automatisk dock-aktivering og temabytte, deaktiver
brukertjenestene før du laster inn sikkerhetskopiene:

```bash
systemctl --user disable --now dotfiles-dock.service terminal-theme-switch.service
```

Terminalprofilene sikkerhetskopieres som `BACKUP/gnome/terminal.dconf` når de
endres, og kan lastes inn med `dconf load /org/gnome/terminal/legacy/`.
Flameshot-snarveier sikkerhetskopieres som `BACKUP/gnome/media-keys.dconf`;
last dem tilbake med `dconf load /org/gnome/settings-daemon/plugins/media-keys/`.

## Videre endringer

Etter `./update.sh` går Neovim-endringer rett inn i repoet via symlenken.
Tmux bruker også symlenke etter `./setup.sh --only tmux` eller `--only config`.
Repoet må derfor bli liggende på samme sted.

Glow og btop bruker vanlige filer fordi programmene og temabytteren skriver
til dem. Endre de versjonerte filene i `config/glow/` og `config/btop/`, og kjør
`./update.sh --only glow,btop` for å installere dem. Endringer gjort direkte i
programmene må kopieres tilbake til repoet før commit. Ikke ta med `btop.log`.
Lys/mørk-bytte endrer bare brukerkopiene, så det gjør ikke Git-arbeidstreet skittent.

```bash
git diff
git add config/ linux/ gnome/ scripts/ setup.sh update.sh README.md
git commit -m "Oppdater innstillinger"
git push
```

Ved nye GNOME-innstillinger: eksporter med `dconf dump /org/gnome/desktop/`
eller `dconf dump /org/gnome/shell/`, og flytt bare de relevante nøklene inn i
repoets filer. Behold relative bakgrunnsstier og utelat maskin- og apphistorikk.
Ikke legg inn tokens, SSH-nøkler eller innloggingsdata fra andre konfigurasjonsmapper.

## Kontroller

```bash
./scripts/check.sh
```

Kontrollene sjekker Bash-syntaks, ShellCheck når installert, Lua-syntaks og
deling av Neovim-vinduer når Neovim er installert, og tester JSONC, sikkerhetskopier, symlenker,
gjentatt kjøring, Blender-installasjon med apt, GNOME-stier, temabytte og trygg aktivering av docken. Testene bruker midlertidige mapper
og erstatter nettverk/pakkeinstallasjon med testkommandoer. Med GNOME Terminal og
Xvfb installert testes også temabytte i allerede åpne terminalvinduer på en isolert
testskjerm, med kontroll av at programmene fortsetter å kjøre. GitHub Actions kjører
disse kontrollene på Ubuntu 24.04. Full installasjon med apt, Snap og GNOME må fortsatt
testes på en fersk maskin eller VM.
