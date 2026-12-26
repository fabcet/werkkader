# Een project aansluiten op het werkkader

> **Getest op 2026-12-23**, in de cloud, met twee repo's die niet online staan. Nog niet getest: de sleutel uit deel 2 (het werkkader stond toen openbaar), deel 5 voor een website, en een nieuwe versie die vanzelf binnenkomt (deel 7). Lukt iets niet, dan klopt de handleiding niet, niet jij.

Voor de eigenaar. Wat hier staat, doe jij; al de rest doet de agent met de skill `aansluiten`. Een bestaand en een nieuw project volgen dezelfde weg.

## 1. Past dit project?

| Soort project | Aansluiten? |
|---|---|
| Een eigen project dat niet online staat | ja |
| Een eigen website zonder login en zonder eigen opslag van gegevens | ja |
| Een website met een contactformulier dat alleen naar je mailbox gaat, via een formulierdienst | ja, getest met verzonnen gegevens |
| Een app met een login, klanten, of een eigen database met persoonsgegevens | nee, nog niet beslist hoe |
| Elektronica | nee, nog niet beslist hoe |

## 2. Eén keer: een sleutel die alleen het werkkader leest

Het werkkader is privé. Een werkplek in de cloud heeft daarom een eigen sleutel nodig (besluiten 134 en 138).

1. Open op GitHub [een nieuwe sleutel maken](https://github.com/settings/personal-access-tokens/new).
2. Naam: `werkkader lezen`. Kies een vervaldatum en zet ze in je agenda.
3. Bij **Repository access**: **Only select repositories**, en kies alleen `werkkader`.
4. Bij **Permissions**: alleen **Contents**, op **Read-only**.
5. Maak de sleutel en houd ze klaar voor de volgende stap.

De agent kan deze sleutel lezen. Daarom mag ze niets anders kunnen dan dit ene repo lezen.

Is ze vervallen, dan zegt een nieuwe sessie `werkkader: NIET klaar`. Maak dan een nieuwe sleutel op dezelfde manier, en vervang de oude in het setup-script van elke omgeving.

## 3. Per project: een omgeving in de cloud

1. Open [claude.ai/code](https://claude.ai/code) en begin een nieuwe sessie, zonder iets te versturen.
2. Klik onder het berichtvak op de eerste knop, die met de naam van de omgeving. Kies **New environment**; staat het er niet meteen, open dan eerst **Environments**.
3. Geef de omgeving de naam van het project. Vul **Environment variables** en **Setup script** in zoals hieronder, en laat **Network access** staan.
4. Klik **Add environment**.

**Environment variables:**

```text
WERKKADER_BIJWERKEN=1
```

**Setup script.** Vul de sleutel in, en de namen die nergens mogen staan: gezinsleden, klanten, je adres.

```bash
#!/bin/bash
umask 077
mkdir -p "$HOME/.config/werkkader/woorden"
cat > "$HOME/.config/werkkader/woorden/alle" <<'EINDE'
VUL HIER DE NAMEN IN, een per regel
EINDE
cat > "$HOME/.config/werkkader/sleutel" <<'EINDE'
https://x-access-token:VUL HIER DE SLEUTEL IN@github.com
EINDE
log=${WERKKADER_LOG:-/tmp/werkkader-setup.log}
# Begint met de vrijgegeven versie, als die er al is.
[ -d "$HOME/werkkader" ] || { GIT_TERMINAL_PROMPT=0 git clone -q -c credential.helper= \
  -c credential.helper="store --file=$HOME/.config/werkkader/sleutel" \
  https://github.com/fabcet/werkkader.git "$HOME/werkkader" 2> "$log" \
  && git -C "$HOME/werkkader" rev-parse -q --verify origin/vrijgegeven > /dev/null \
  && git -C "$HOME/werkkader" reset -q --hard origin/vrijgegeven; }
if [ -f "$HOME/werkkader/scripts/cloud-start.sh" ]; then
  bash "$HOME/werkkader/scripts/cloud-start.sh"
else
  echo "werkkader: NIET klaar, er mist: het werkkader zelf. Kijk de sleutel na." >> "$log"
fi
exit 0
```

Dit script staat alleen in de instellingen van je omgeving, nooit in een repo.

## 4. Het project

- **Nieuw project:** maak op GitHub een leeg privé-repo met een README. De agent kan geen repo aanmaken.
- **Bestaand project:** niets.

Start een sessie op dat repo in de nieuwe omgeving, en plak:

```text
Sluit dit repo aan op het werkkader met de skill aansluiten. Vind je die skill niet, stop dan en toon me /tmp/werkkader-setup.log.
```

Heb je een projectenkaart, een eigen repo met wat je voor al je projecten al besliste? Geef de sessie dan ook dat repo, en plak deze tekst in plaats van de vorige:

```text
Sluit dit repo aan op het werkkader met de skill aansluiten. Vind je die skill niet, stop dan en toon me /tmp/werkkader-setup.log. Mijn projectenkaart is het andere repo in deze sessie: lees die eerst en vraag me niet wat daar al beslist is.
```

De agent zet daarna in de README van het project een link naar je projectenkaart, met de nummers van de besluiten die het project volgt. Zo zie je later welk project ze gebruikt. Is het project openbaar en je projectenkaart privé, dan komen er alleen de nummers, zonder link.

Dit deel over de projectenkaart is nog niet getest.

De agent leest eerst alles, stelt je vragen, en eindigt met een PR die jij merget.

## 5. Alleen voor een website: de echte site en de generale repetitie

`main` wordt staging, de generale repetitie. `production` wordt de echte site (besluiten 135 en 136). De agent maakt `production` als kopie van wat nu online staat en zegt wanneer jij dit doet:

1. Kies in je hosting `production` als tak voor de echte site. Bij Cloudflare Pages heet dat **Production branch**.
2. Zorg dat `main` een eigen adres krijgt, en scherm dat af zodat alleen jij erbij kan. Bij Cloudflare doe je dat met **Access**.

Tot je de eerste stap gedaan hebt, zet de agent niets op `main`: dat kan nog de echte site zijn.

Daarna:

- **Iets online zetten:** de agent maakt een PR van `main` naar `production`, met wat er verandert. Kijk op staging, en merge.
- **De echte site is stuk:** zet in je hosting de vorige versie terug. De herstelling gaat gewoon via staging.
- **Een naam die op de site hoort, maar op je lijst staat:** de agent geeft je de tekst, jij zet ze erin op GitHub.

## 6. Wanneer is het aangesloten?

Start na de merge een **nieuwe** sessie en plak:

```text
Kijk na of dit repo aangesloten is, met het deel Nakijken van de skill aansluiten.
```

Die sessie toont bewijs voor elk punt. Pas dan is het klaar.

## 7. Daarna

- **Nieuwe versies van het werkkader** komen vanzelf, 7 dagen nadat het huis ze kreeg. Dringend? Zie Rijptijd in [`README.md`](../README.md).
- **Nieuw project:** vertel je idee met `/grill-with-docs`, dan `/to-spec` en `/to-tickets`. Daarna één ticket per sessie, en een aparte agent keurt.
- **Lessen:** de agent bewaart ze vanaf dag één als issue met het label `les`. Na een maand vraag je één keer een oogst; daarna beslis je of dat vanzelf mag.
- **Zelf naar staging:** standaard merge jij ook naar `main`. Wil je dat de agent zelf naar staging pusht, zet dan boven `exit 0` in het setup-script: `git config --global werkkader.pushNaarMain true`. Bij een website pas na deel 5.

## Lukt de cloud niet?

Dan krijgt het project een eigen werkplek op je server, met `scripts/werkplek-start.sh` (deel Werkplek in [`README.md`](../README.md)). Dat werkt zeker, maar vraagt meer handwerk. Alles wat telt staat in git, dus verhuizen kan altijd.
