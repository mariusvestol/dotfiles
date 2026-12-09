# Neovim-oppsett

Neovim leser `init.lua` fra `~/.config/nvim/` når programmet starter.

## Hurtigtaster

- Hold `Shift` og bruk piltastene for å markere tekst i Neovim, også mens
  du er i innsettingsmodus. `Shift+Home` og `Shift+End` markerer til starten
  eller slutten av linjen. `Esc` opphever markeringen; skriver du tekst
  mens noe er markert, erstatter den markeringen.
- `Ctrl+S` lagrer filen, akkurat som `:w` og Enter.
- `Ctrl+C` avslutter Neovim og forkaster ulagrede endringer, akkurat som
  `:qa!` og Enter. Hurtigtasten erstatter vanlig `Ctrl+C`.
- `Ctrl+S` og `Ctrl+C` fungerer i normalmodus, innsettingsmodus og visuell modus.
- `Ctrl+Z` angrer siste endring bare i innsettingsmodus (insert-modus).
  Du blir værende i innsettingsmodus og kan fortsette å skrive.
- Vanlig skriving grupperes etter samme ord- og mellomromsregler som i
  VS Code. Skriver du `hei verden`, gir ett trykk på `Ctrl+Z` teksten `hei`.
  Neste trykk angrer `hei`. Flere mellomrom grupperes samlet.
- Enter starter et nytt angresteg. Sammenhengende Backspace- eller
  Delete-trykk kan angres samlet, separat fra teksten du skrev før slettingen.
  Tab og innliming behandles som egne handlinger.
- Inndelingen gjelder nye endringer, og brukes også med `u` i normalmodus.
  Dette tilpasser vanlig skriving og sletting; Neovim beholder sine egne
  regler for blant annet autofullføring og andre redigeringskommandoer.
- Du kan fortsette å skrive etter lagring i innsettingsmodus.
- En ny fil må få et navn først, for eksempel med `:w notater.txt`.

## Telescope

Telescope finner filer, søker i filinnhold og viser åpne filer.

- `Ctrl+P`: finn filer, både i normalmodus og mens du skriver.
- `Ctrl+G`: søk etter tekst i prosjektets filer, både i normalmodus og
  mens du skriver. Filinfo er fortsatt tilgjengelig med `:file`.
- `Ctrl+F`: søk blant linjene i den åpne filen, også i ulagrede endringer.
  Fungerer i normalmodus og mens du skriver.
- `Space`, `f`, `f`: finn filer fra normalmodus.
- `Space`, `f`, `g`: søk etter tekst i prosjektets filer.
- `Space`, `f`, `b`: bytt mellom åpne filer.
- `Space`, `f`, `h`: søk i Neovim-hjelpen.

For Space-snarveiene: trykk først `Esc`, og tast så Space og bokstavene
etter hverandre. Skriv søket, bruk pil opp/ned til å velge og Enter til å
åpne treffet. `Esc` lukker søkevinduet. `Ctrl+S` lagrer filen bak søkevinduet,
og `Ctrl+C` avslutter fortsatt hele Neovim og forkaster ulagrede endringer.

Fil- og prosjektsøk starter i Neovims arbeidsmappe og respekterer `.gitignore`.
Start derfor Neovim fra prosjektmappen, eller bytt mappe med `:cd sti/til/prosjekt`.
`Ctrl+F` søker bare i den åpne filen, uavhengig av arbeidsmappe.

Pluginoppsettet ligger i `lua/plugins/telescope.lua`. `lazy.nvim` installerer
pluginene automatisk ved første oppstart. Telescope 0.1.8 og Plenary 0.1.4
er valgt for Neovim 0.9.5; `telescope-fzf-native` gir raskere filsøk.
`lazy-lock.json` lagrer de installerte revisjonene i Git. Bruk `:Lazy restore`
for å gjenopprette dem og `:checkhealth telescope` for å sjekke installasjonen.

## To filer ved siden av hverandre

- `Ctrl+D` deler den aktive filruten i to og flytter fokus til den nye ruten til høyre.
- Begge rutene viser først samme fil. Bruk `Ctrl+P` i den nye ruten for å åpne
  den andre filen der.
- Klikk i ruten du vil jobbe i for å bytte mellom filene.
- Filvalg fra filpanelet åpnes i filruten du sist brukte. Ctrl+P bruker også
  den ruten dersom du starter søket fra filpanelet.
- Trykk `Ctrl+D` igjen for å lukke den aktive filruten og beholde den andre.

Ctrl+D fungerer i normalmodus og mens du skriver. Filpanelet og Git-grafen beholdes.
Ulagrede endringer i en rute du lukker, ligger fortsatt i minnet. Du kan hente
filen frem igjen med `Space`, `f`, `b` i normalmodus. `Ctrl+C` avslutter fortsatt
hele Neovim og forkaster alle ulagrede endringer, slik du har valgt.

Oppsettet bruker Neovims innebygde deling og ligger i `lua/config/splits.lua`.

## Filpanel

[nvim-tree](https://github.com/nvim-tree/nvim-tree.lua) viser mappene og
filene til venstre ved oppstart. Åpner du en fil, beholder den fokus.

- `Ctrl+E`: vis/skjul filpanelet, også mens du skriver.
- Pil opp/ned velger fil eller mappe; Enter åpner den.
- Pil høyre åpner en mappe eller fil; pil venstre lukker mappen.
- Du kan også dobbeltklikke for å åpne en fil eller mappe.
- `Space`, `e` i normalmodus flytter fokus til panelet og finner den åpne filen.

Panelet følger arbeidsmappen og markerer Git-endringer med farger.
Oppsettet ligger i `lua/plugins/file-tree.lua`; versjonen `compat-nvim-0.9`
er valgt for Neovim 0.9.5. Ikonene krever ingen ekstra font.

## Git-historikk

[Flog](https://github.com/rbong/vim-flog) og
[Fugitive](https://github.com/tpope/vim-fugitive) viser commits og grener
som en graf. Grafen er skjult til du åpner den.

- `Ctrl+L`: vis/skjul Git-grafen nederst, også mens du skriver.
- Pil opp/ned velger en commit; Enter viser endringene i den.
- `q` i grafen eller `Ctrl+L` lukker grafen.
- `Space`, `g`, `g` i normalmodus gjør det samme som `Ctrl+L`.

Åpne en fil eller mappe i et Git-repo med minst én commit først.
Grafen viser opptil 300 commits på tvers av grenene. Oppsettet ligger i
`lua/plugins/git-history.lua`.

## Git blame på den aktive linjen

[Gitsigns](https://github.com/lewis6991/gitsigns.nvim) viser hvem som sist
endret linjen markøren står på, datoen og commit-meldingen. Teksten vises
dempet etter omtrent ett sekund i normalmodus, og skjules mens du skriver.

- `Space`, `g`, `b`: vis flere detaljer om linjens commit i en liten boks.
- `Space`, `t`, `b`: slå automatisk linje-blame av/på for denne økten.

Trykk `Esc` først for disse Space-snarveiene. Blame vises for filer som spores
av Git. Endringer som ikke er committet vises som `Not Committed Yet`.
Feilmarkeringene i margen beholdes. Oppsettet ligger i `lua/plugins/git-blame.lua`.

## Tema

[Kanagawa](https://github.com/rebelot/kanagawa.nvim) følger systemets utseende:

- Lys modus: **tilpasset Kanagawa Lotus**, med lysegrå bakgrunn (`#F3F3F3`),
  grå tekst og variabler, oransje funksjoner, lilla nøkkelord, turkise typer,
  grønne strenger, rustfargede tall og dempede grå kommentarer.
  C/C++-fargene brukes også av clangd sin semantiske fargelegging.
- Mørk modus: **Kanagawa Wave**.

[auto-dark-mode.nvim](https://github.com/f-person/auto-dark-mode.nvim) leser
systeminnstillingen ved oppstart og følger endringer mens Neovim er åpent.
På denne maskinen følger den lys/mørk modus i GNOME via skrivebordsportalen.
Det krever `dbus-send` og en tilgjengelig skrivebordsportal på Linux; begge
er allerede installert her. Når systemets modus ikke er tilgjengelig,
starter Neovim med Wave.

Oppsettet ligger i `lua/plugins/theme.lua`. Neovim bruker ekte RGB-farger.

Tmux-fargene ligger i `config/tmux/tmux.conf` i hovedrepoet og installeres
som `~/.tmux.conf` av `./setup.sh --only config`. På en eksisterende tmux-server
kan du laste inn filen med `tmux source-file ~/.tmux.conf`. Koble deretter
terminalen fra og til tmux igjen med `Ctrl+B`, så `d`, og `tmux attach`,
slik at den får den nye fargestøtten. Programmene inne i tmux fortsetter å kjøre.

## C og C++

[clangd](https://clangd.llvm.org/) gir funksjonshopp, dokumentasjon,
referansesøk og feilmeldinger i C/C++-filer. Mason installerer clangd lokalt
automatisk første gang du åpner en slik fil. Første installasjon trenger nett.

- Hold `Ctrl` og klikk på funksjonsnavnet for å gå til definisjonen.
- `F12` gjør det samme for funksjonen under markøren, også mens du skriver.
- `gd` i normalmodus går også til definisjonen.
- `Ctrl+O` i normalmodus går tilbake etter hoppet.
- `K` i normalmodus viser funksjonens dokumentasjon og signatur.
- `gr` i normalmodus finner steder som bruker funksjonen.
- `Ctrl+X`, deretter `Ctrl+O`, mens du skriver gir kodefullføring.

Vanlige museklikk flytter fortsatt markøren. Hvis terminalen tar Ctrl+klikk,
kan du bruke F12. `:LspInfo` viser om clangd er tilkoblet, og `:Mason` viser
installasjonen. Oppsettet ligger i `lua/plugins/c-language.lua`.

Feilmeldinger vises som en rød `E` i margen og en understreking i koden.
Advarsler vises som `W`. Klikk på bokstaven for å vise meldingene for den linjen
i en liten boks. Boksen lukkes når du flytter markøren eller skriver videre.
De lange meldingene ved siden av koden er skjult. Dette endrer bare visningen;
clangd og funksjonshopp er fortsatt aktive. Visningsoppsettet ligger i
`lua/config/diagnostics.lua`.

For prosjekter med egne include-mapper, makroer eller krysskompilering trenger
clangd riktige byggeflagg. Bruk prosjektets `compile_commands.json` når den
finnes. Med CMake kan den genereres ved å legge
`-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` til prosjektets vanlige konfigureringskommando.
Ligger filen i byggemappen, kan den lenkes inn i prosjektroten. Uten denne
informasjonen fungerer enkle C-filer, men større prosjekter kan få ufullstendige
hopp og uriktige meldinger om manglende headere.

## GDB og klikkbare breakpoints

Termdebug følger med Neovim og lastes automatisk. Bygg programmet med debug-info,
for eksempel `gcc -g -O0 main.c -o program`, og kjør i Neovim:

```vim
:Termdebug ./program
```

Mens GDB-økten er åpen, får kodevinduene en egen breakpoint-kolonne ytterst til
venstre, etter en eventuell foldekolonne og før feilmarkeringene:

- Klikk i denne kolonnen ved en linje med kjørbar kode for å sette et breakpoint.
  En rød `●` viser at GDB har satt det. Klikk igjen for å fjerne det.
- `▶` viser linjen programmet har stoppet på.
- `E`/`W` står i neste kolonne og kan fortsatt klikkes for forklaring.
- Klikk i selve teksten flytter markøren som vanlig. Et breakpoint-klikk
  beholder markørposisjonen og virker også mens du skriver eller bruker to ruter.

Bruk `:Run` for å kjøre til et breakpoint, `:Over` for neste linje, `:Step` for
å gå inn i en funksjon, `:Continue` for å fortsette og `:Evaluate` for verdien
under markøren. Skriv `quit` i GDB-vinduet for å avslutte debugging. Da forsvinner
breakpoint-kolonnen. Du kan fortsatt bruke de innebygde `:Break` og `:Clear`.
Se også `:help termdebug`.

Klikkefunksjonen bruker en aktiv GDB-økt; breakpoints lagres ikke mellom økter.
GDB jobber med det kompilerte programmet, så lagre og bygg koden før debugging.
Oppsettet ligger i `lua/config/debugger.lua` og `lua/config/diagnostics.lua`.
GDB installeres av pakkelisten i dette repoet.

## Markdown

[render-markdown.nvim](https://github.com/MeanderingProgrammer/render-markdown.nvim)
viser overskrifter, lister, kodeblokker og tabeller direkte i `.md`-filer.
Treesitter gir syntaksfarger for Markdown og C/C++.

- Åpne en `.md`-fil som vanlig. Lesemodus vises automatisk i normalmodus.
- Når du skriver i innsettingsmodus, vises original Markdown-syntaks.
  Trykk `Esc` for å se lesemodus igjen.
- `F6` slår Markdown-visningen av eller på.

Visningen endrer ikke teksten i filen. Oppsettet ligger i
`lua/plugins/markdown.lua`. Pluginversjonene er valgt for Neovim 0.9.5;
noen dekorasjoner krever nyere Neovim og vises derfor ikke her.

## Mus

Musestøtte er aktiv i normalmodus, visuell modus og innsettingsmodus.
Klikk på teksten for å flytte markøren. Er du i innsettingsmodus, kan du
klikke et nytt sted og fortsette å skrive der. I normalmodus trykker du `i`
for å begynne å skrive.

## Utklippstavle

`vim.opt.clipboard = "unnamedplus"` gjør at vanlig kopiering (`y`), sletting
(`d`) og innliming (`p`) bruker systemets utklippstavle. På denne maskinen
brukes `xclip`. På Wayland kan du bruke `wl-clipboard`.

## Ta i bruk oppsettet igjen

Neovim-oppsettet er del av [dotfiles-repoet](../../README.md):

```sh
git clone https://github.com/mariusvestol/dotfiles.git
cd dotfiles
./setup.sh --only packages,config
```

Eksisterende innstillinger, inkludert et eventuelt separat Git-repo i
`~/.config/nvim`, sikkerhetskopieres før mappen blir en symlenke hit.
Start Neovim og kjør `:Lazy restore` for revisjonene i `lazy-lock.json`.
Første oppstart trenger nett for å hente pluginene.

## Endre og lagre oppsettet

`init.lua` laster inn små moduler fra `lua/config/`: innstillinger, hurtigtaster,
angregrupper, delte vinduer og pluginbehandler. Pluginene ligger i `lua/plugins/`.
Endringer gjennom `~/.config/nvim` blir også endringer i hovedrepoet etter installasjon.

```sh
cd /sti/til/dotfiles
git diff
git add config/nvim/
git commit -m "Oppdater Neovim-oppsettet"
git push
```
