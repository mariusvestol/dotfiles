# Control Center og LocalSend

Kjør `./setup.sh --only localsend` fra roten av dotfiles på Ubuntu 24.04.
Logg ut og inn etter første installasjon for å laste GNOME-utvidelsen.
Oppsettet er laget for GNOME Shell 46. Det bruker GNOMEs hurtigmeny og
[LocalSend 1.19.1](https://github.com/localsend/localsend/releases/tag/v1.19.1).
AirDrop-knappen styrer LocalSend. Apples AirDrop-protokoll støttes ikke.

## Tilpass hurtigmenyen

Åpne menyen øverst til høyre og velg **Edit Controls**.

Fire runde knapper får plass på én rad. Avstanden mellom knappene og radene
er 16 piksler. Batteri og strøm står øverst. Under **Add Controls** finner
du **Flameshot**, **Settings** og **Lock**. Flameshot lukker menyen og
bruker samme startskript som Ctrl + Shift + S. Kjør `./setup.sh --only flameshot`
for å installere Flameshot og hurtigtasten separat.

- Dra en knapp dit du vil ha den. Med tastaturet kan du bruke Tab og Ctrl + venstre/høyre pil.
- Klikk på en valgt knapp for å bytte mellom rund og bred.
- Bruk **−** for å skjule en knapp. Under **Add Controls** kan du bruke **+** eller dra en knapp inn i oppsettet.
- **Done** lagrer valgene. **Reset** og deretter **Done** gjenoppretter standardoppsettet. Lukk menyen uten å trykke **Done** for å forkaste endringer.

Høyreklikk på Wi-Fi, Bluetooth eller AirDrop for å åpne undermenyen.
Brede knapper har også en pil. Resten av hurtigmenyen beholder samme
lysstyrke mens undermenyen er åpen. **Focus** styrer Ikke forstyrr.
GNOME viser bare maskinvareknapper når funksjonen er tilgjengelig.
Lyd, lysstyrke og Music-spilleren beholder sin vanlige funksjon.

## Send fra iPhone

1. Installer [LocalSend på iPhone](https://apps.apple.com/app/localsend/id1661733229).
   Gi appen tilgang til lokalnettverket. Koble begge enhetene til samme Wi-Fi.
2. Åpne LocalSend på begge enheter. På Ubuntu kan du høyreklikke **AirDrop** og velge **Open LocalSend**.
3. Velg **Send** på Ubuntu, åpne informasjonen om din iPhone og lagre den som favoritt.
   Bare enheter du stoler på bør være favoritter. Filer fra andre krever godkjenning.
4. Velg bilder i Bilder på telefonen, trykk **Del**, velg **LocalSend** og velg Ubuntu-maskinen.
   Du kan også sende fra LocalSend-appen.

Mottaksmappen er som standard `iPhone` i systemets bildemappe.
**Received Files** åpner mappen valgt i LocalSend. En eksisterende LocalSend-profil
beholder sine egne valg for mottak og lagring.

## Drift

Første installasjon starter LocalSend skjult ved innlogging med
`dotfiles-localsend.service`. AirDrop-knappen slår mottak og automatisk oppstart
av eller på. Når du slår av, avsluttes også appen. Vent til eventuelle overføringer er ferdige.
Hvis du åpner LocalSend fra appmenyen mens automatisk oppstart er av,
starter den for denne økten. La LocalSends egen autostart være avslått.

```bash
systemctl --user status dotfiles-localsend.service
systemctl --user disable --now dotfiles-localsend.service
systemctl --user enable --now dotfiles-localsend.service
gnome-extensions info control-center@dotfiles
```

Utvidelsen sjekker tjenestestatus når menyen åpnes. LocalSend lytter på
TCP og UDP 53317 som standard. Installasjonen endrer ingen brannmurregler.
Programarkivet verifiseres med SHA-256 og pakkes ut under
`~/.local/opt/localsend`. Innstillinger, historikk og enhetsnøkler forblir lokale.
Knappene lagres i GSettings under `org.gnome.shell.extensions.dotfiles-control-center`.
På en ny maskin brukes [det lagrede oppsettet med klokken](layout.json) én gang. Senere oppdateringer
beholder oppsettet du har valgt i menyen. **Reset** gir standardoppsettet
med Wi-Fi, Bluetooth, AirDrop og flymodus øverst.
