---
name: aansluiten
description: Sluit een bestaand of nieuw repo aan op het werkkader, of kijkt na of het aangesloten is. Gebruik als de eigenaar een project wil aansluiten, een nieuw project start op een leeg repo, of vraagt of een repo aangesloten is.
---

Aansluiten zet de regels, het startpakket en bij een website de echte site apart. Je bouwt nog niets aan het project zelf. Wat de eigenaar doet, staat in `../../docs/aansluiten.md`: verwijs daarnaar, met het nummer van het deel.

Getest op 2026-12-23, in de cloud, met twee repo's die niet online staan. **Nog niet getest:** stap 2 (de projectenkaart), stap 6 (de echte site apart zetten), de sleutel van de eigenaar, en een nieuwe versie van het werkkader die vanzelf binnenkomt. Klopt een stap niet, meld dat als fout in deze skill in plaats van eromheen te werken.

Vraagt de eigenaar alleen of het repo aangesloten is, ga dan meteen naar Nakijken.

## Stappen

1. **Kijk de werkplek na.** In de cloud eindigt `/tmp/werkkader-setup.log` op `werkkader: klaar`. Elders: `git config core.hooksPath` wijst naar de hooks van een clone van werkkader, en de skills van de basis staan er. Mist er iets, stop en zeg wat, met de regel uit de log. Haal de clone bij met een fast-forward.

2. **Heeft de eigenaar een projectenkaart, lees die eerst**: een eigen repo met wat voor alle projecten al beslist is. Noemt de eigenaar er geen, vraag dan of ze bestaat en in welk repo. Kan je er niet bij, vraag dan toegang voor je verdergaat. Schrijf de besluiten op die dit project raken, met hun nummer: in stap 5 vraag je die niet opnieuw, en in stap 8 komen ze in de README. Klaar als je die lijst hebt, of als de eigenaar zegt dat er geen projectenkaart is.

3. **Past dit project?** Lees het hele repo voor je iets wijzigt, en `../../best-practices/overnemen.md`. Stop en zeg "nog niet beslist" bij een app met een login, klanten of een eigen opslag van persoonsgegevens, en bij elektronica. Een contactformulier dat via een formulierdienst alleen naar de mailbox gaat, mag.

4. **Zoek geheimen en persoonsgegevens**, ook in de geschiedenis: `gitleaks git --redact`. Toon alleen het pad en de soort, nooit de inhoud, en wijzig er niets aan. Een geheim in de geschiedenis is een vraag aan de eigenaar.

5. **Vat samen en vraag.** Wat doet het, welke techniek, welke tests en regels zijn er, waar staat het online en van welke tak. Vraag daarna alleen wat je niet kon vinden, en wat de eigenaar er als eerste mee wil bereiken. Wacht op het antwoord. Bij een nieuw, leeg repo vraag je alleen wat het wordt en of het online komt.

6. **Alleen als het online staat of komt: zet de echte site apart.**
   - Zoek uit of een push naar `main` de echte site wijzigt. Weet je het niet zeker, ga dan uit van ja en push niets naar `main`.
   - Bestaat `production` niet, maak ze dan op GitHub als kopie van wat nu online staat: `gh api repos/<eigenaar>/<repo>/git/refs -f ref=refs/heads/production -f sha=<commit>`. Vergelijk eerst de openbare pagina's met die commit.
   - Vraag de eigenaar deel 5 van `docs/aansluiten.md` in het werkkader te doen. Klaar als de eigenaar zegt dat het gebeurd is, en de openbare site nog gelijk is aan `production`.
   - Is er een andere tak voor staging, laat ze staan en zeg dat `main` die rol overneemt. Wissen doet de eigenaar.

7. **Zet de regels erin**, op een eigen tak.
   - Zet in `AGENTS.md` de lege markers van het blok `alle`, en van `gehost` als het online staat of komt. Behoud wat er al staat. De vorm van een marker staat in `../../README.md`, deel Blokken in een repo.
   - Volg `setup-matt-pocock-skills` uit de basis. Je kan haar niet starten en ziet haar niet in je lijst: zoek haar `SKILL.md` in de map van de plugin `mattpocock-skills` (`find ~ -path '*setup-matt-pocock-skills/SKILL.md'`) en lees ze, met de sjablonen ernaast. De antwoorden: GitHub, de standaardlabels, één context. Haar blok komt in `AGENTS.md`, ook als er een `CLAUDE.md` is. Faalt haar controle met `gh repo view`, dan volstaat dat `gh api repos/<eigenaar>/<repo>` het project toont.
   - Vul de blokken: `uv run --no-project --python 3.12 python <werkkader>/scripts/sync.py <repo>`. Klaar als dezelfde opdracht met `--check` niets meldt.
   - Botst een bestaande regel met een blok, leg de keuze voor.

8. **Vul het startpakket aan**, kort en alleen met wat nu waar is: `README.md`, `HANDOFF.md`, `docs/best-practices.md`, en het label `les`. Wat er al is, blijft. Is er een projectenkaart, zet dan één regel in `README.md`: een link naar haar repo, en de nummers van de besluiten uit stap 2 die dit project volgt. Wijkt het project van een besluit af, noem dat nummer met de reden. Zet geen link in een openbaar repo als de projectenkaart privé is: noem dan alleen de nummers.

9. **Maak tickets** voor wat ontbreekt, zoals tests of een geheim in de geschiedenis. Elk met "Klaar als", een regel `Bewijs:` per punt en het label `needs-triage`. Maak ook een ticket "eerste oogst met de hand" voor over een maand. `werkkader.oogst` zet alleen de eigenaar.

10. **Maak de PR** naar `main` en laat ze keuren door een aparte agent met verse context, met de skill `verifieren`. "Klaar als" in de PR is de lijst onder Nakijken, zonder het punt over de merge. Geef de eigenaar de link, het ruwe bewijs en wat niet geverifieerd is. De eigenaar merget.

11. **Wijs de volgende stap aan**: deel 6 van `docs/aansluiten.md` in het werkkader, in een nieuwe sessie.

## Nakijken

In een nieuwe sessie, na de merge. Toon per punt de ruwe uitvoer. Eén punt zonder bewijs: niet aangesloten.

| Punt | Bewijs |
|---|---|
| Regels geladen | noem de eerste regel van elk blok uit je context, zonder het bestand te openen; `sync.py --check` meldt niets |
| Skills geladen | de skills van werkkader en van de basis staan in je lijst |
| De git-hooks draaien in dit project | `git config --show-origin core.hooksPath`, in het project zelf, wijst naar de hooks van werkkader. Een eigen instelling van het project, zoals die van husky, zet ze uit: leg dat voor aan de eigenaar |
| Een verboden naam komt er niet in | in een wegwerprepo onder `/tmp`, met `WERKKADER_WOORDEN` op een map met een lijst `alle` met één verzonnen naam: een commit met die naam wordt geweigerd, een commit zonder lukt |
| `production` is op slot | de tests van werkkader zelf: `tests/test_pre_push.py`, en `tests/test_eenrichting.py -k slot`, vanuit de clone van werkkader |
| Startpakket en labels | de bestanden van stap 8, `docs/agents/`, en de zes labels op GitHub |
| De README noemt de projectenkaart, als de eigenaar er een heeft | de regel uit `README.md`, en per genoemd nummer de titel van het besluit op de projectenkaart |
| Online: de echte site staat apart | `production` bestaat, de openbare site is eraan gelijk, en staging vraagt een login |
| Gekeurd en gemerged | het oordeel op de PR, en wie merget |

Test een push naar `production` nooit op het project zelf: lukt hij toch, dan staat het online.

## In de cloud

`gh issue` en `gh pr` kunnen er een 403 geven. Gebruik dan `gh api repos/<eigenaar>/<repo>/...`. Een comment vraagt ook daar het merkteken.

Een naam die op de openbare site hoort maar op de lijst van de eigenaar staat, kan jij niet committen. Geef de volledige tekst; de eigenaar zet ze erin.
