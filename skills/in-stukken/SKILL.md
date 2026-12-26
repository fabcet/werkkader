---
name: in-stukken
description: Werkt een groot ticket af in stukken na elkaar, elk met een verse bouwer en een andere keurder. Gebruik als een ticket minstens twee delen heeft die apart te keuren zijn en niet ruim in één sessie past, of als een sessie of agent bij de grens van 150.000 tokens moet overdragen.
---

Elke bouwer begint fris, en een fout komt boven voor het volgende stuk erop verder bouwt. De reden staat in de besluiten 131, 133 en 146 van het werkkader.

**Welke rol heb je?**

- Je praat met de eigenaar: deel 1.
- Je bent de hoofdsessie, gestart met een logboek: deel 2.
- Je zit aan de grens, in welke rol ook: "De grens".

De scripts staan in `../../scripts/` vanaf de map van deze skill. Start ze met `uv run --no-project --python 3.12 python`.

## 1. Verdelen, met de eigenaar

1. **Beslis of het ticket groot is.** Groot is allebei: minstens twee delen die apart te keuren zijn, en te veel om ruim in één sessie te passen. Anders is het klein: één bouwer en één keurder, en deze skill stopt hier.
2. **Verdeel.** Elk stuk is apart te bouwen en te keuren, heeft een eigen "Klaar als" met `Bewijs:`, en past ruim onder de grens. Maak zo weinig stukken als kan: elke nieuwe agent leest eerst alle regels opnieuw. Zet ze in de volgorde waarin ze op elkaar bouwen. Samen dekken ze elk punt van "Klaar als" van het ticket.
3. **Vraag de eigenaar om de verdeling goed te keuren**, in gewone woorden: per stuk wat er dan werkt. Vraag er meteen bij of elk stuk het label `ready-for-agent` mag krijgen: zonder dat label mag een bouwer niet beginnen. Wacht op een ja.
4. **Maak per stuk een sub-issue** onder het ticket, met `github.py issue create --parent <nummer van het ticket> --label ready-for-agent`.
5. **Maak het logboek** buiten git, op een vaste plek buiten de tijdelijke map van je sessie, volgens "Het logboek".
6. **Start een verse hoofdsessie** in de achtergrond. Geef haar alleen deze skill, haar rol, en het pad van het logboek. Jij bouwt en keurt niets aan dit ticket. Zeg de eigenaar dat het loopt. Je volgt haar met `context.py wachten`, zoals zij haar agents volgt.

## 2. Uitvoeren, als hoofdsessie

Je verdeelt, volgt op en houdt het logboek bij. Bouwen en keuren doen anderen.

1. **Lees het logboek, het ticket en `git log`.** Wat af is, blijft af. Schrijf je eerste stap in het logboek.
2. **Laat het eerste open stuk bouwen** door een verse agent. Eén bouwer tegelijk, allemaal op dezelfde branch en in dezelfde worktree. Geef hem het nummer van het stuk, de branch, de map en "Regels voor een agent" hieronder.
3. **Volg hem** volgens "Volgen", tot `KLAAR`. Controleer dat zijn werk gecommit is, en noteer de commits en zijn keuzes.
4. **Laat het stuk keuren** door een andere verse agent, met de skill `verifieren`. Geef hem het nummer van het stuk, de commits en de map, en niets van wat de bouwer vertelde. Volg hem op dezelfde manier. Het oordeel staat op het sub-issue.
   - Goedgekeurd: noteer het stuk als af.
   - Afgekeurd: een bouwer krijgt het oordeel en herstelt, daarna keurt een verse keurder. Tel de afkeuringen per stuk in het logboek. Bij de derde stop je en beslist de eigenaar.
5. **Meet jezelf** met `context.py meten zelf`, na elk stuk, letterlijk zo en in de voorgrond. Zegt het "niet zeker", draai het dan opnieuw als eigen opdracht. Je hebt de zwaarste context van allemaal. Staat er nog een stuk open en zit je boven 100.000, draag dan nu al over: tussen twee stukken is dat het goedkoopst.
6. **Herhaal** 2 tot 5 tot elk stuk af is.
7. **Rond af in git.** Werk `HANDOFF.md` en, waar nodig, de README bij. Haal de laatste hoofdbranch op, verwerk ze zoals `AGENTS.md` zegt, draai alle tests, push en maak de PR met `github.py pr create`.
8. **Laat het geheel keuren** door een verse agent met de skill `verifieren`, tegen "Klaar als" van het hele ticket. Dit vindt wat tussen de stukken misloopt. Zijn oordeel staat op de PR. Afgekeurd: herstel en keur opnieuw zoals bij een stuk.
9. **Kijk of het oordeel nog geldt** zolang de PR open staat, volgens "Na de laatste keuring".
10. **Sluit de sub-issues** met het bewijs als comment. Het ticket zelf volgt de gewone regels voor sluiten, en de eigenaar merget.
11. **Zet de meting op het ticket**: per rol de hoogste context, de doorlooptijd, het aantal afkeuringen, het aantal vragen aan de eigenaar, en wat pas de laatste keuring vond. Wat niet gemeten is, noem je zo. Er is nog niet bewezen dat deze werkwijze beter of goedkoper is dan één sessie.
12. **Schrijf `KLAAR` onderaan het logboek**, met de link naar de PR, en geef dat terug.

### Wie beslist

Een keuze die terug te draaien is en de opdracht niet verandert, maak je zelf, met de reden in het logboek. De eigenaar beslist als de opdracht verandert, als iets niet volledig terug te draaien is, en na drie afkeuringen. Schrijf dan `WACHT` met de vraag onderaan het logboek en geef de vraag terug aan de sessie die met de eigenaar praat.

### Regels voor een agent

Geef deze regels letterlijk mee aan elke bouwer en keurder:

> Je werkt alleen aan dit stuk. Je start zelf geen andere agents. Een bouwer commit op deze branch, pusht niet en schrijft niets op GitHub. Een keurder wijzigt niets, en zet alleen zijn oordeel.
> Krijg je het bericht `AFRONDEN`, van de hoofdsessie of van een hook, maak dan alleen af wat halfweg is, begin niets nieuws, en stop. Een bouwer commit eerst zijn werk.
> Geef terug: wat af is, wat rest, de commits, en elke keuze met haar reden.

### Volgen

Start elke agent in de achtergrond (`run_in_background: true`): in de voorgrond wacht je tot hij klaar is, en ziet niemand de grens. `context.py wachten <id van de agent>` geeft één regel. Draai het in de voorgrond met een time-out van 600000 ms, want het wacht tot 9 minuten. Herhaal tot er een einde is.

| Woord | Wat je doet |
|---|---|
| `KLAAR` | Verder met de volgende stap. Noteer `hoogste` in het logboek. |
| `AFRONDEN` | Stuur de agent het bericht `AFRONDEN`. Wacht verder met `--gemeld`. |
| `TE-VOL` | Stop de agent. Bekijk met `git status` wat er ligt en noteer dat. Een verse agent gaat verder. |
| `GESTOPT` | Een fout van buiten, zoals een gebruikslimiet. Het werk is niet af. Laat dezelfde agent verdergaan zodra het kan, anders een verse. |
| `STIL` | Al 10 minuten niets. Kijk wat er loopt: een lange test mag, een vastgelopen agent vervang je. |
| `BEZIG` | Draai het script opnieuw. |

## De grens

Een bouwer, keurder of hoofdsessie rondt af bij 150.000 tokens context, en niemand komt boven 180.000. De meting beslist, niet je gevoel. Ze loopt een beurt achter, daarom ligt er marge tussen de twee. De hook `contextgrens` meldt een grens aan wie ze haalt, met hetzelfde woord `AFRONDEN` of `TE-VOL`. Blijft de melding uit, dan bewijst dat niets: blijf meten. Dicht bij de grens houdt dezelfde hook grote uitvoer achter en zegt hij hoe je ze later leest: volg dat, en draai een opdracht met gevolgen niet opnieuw.

Wie de grens haalt:

1. bewaart zijn werk, een bouwer in een commit;
2. schrijft op wat af is en wat rest: een hoofdsessie in het logboek, een bouwer of keurder in zijn antwoord, waarna de hoofdsessie het in het logboek zet;
3. stopt, en blijft ook daarna gestopt.

Een verse agent in dezelfde rol doet de rest, vanaf het logboek en `git log`. Een verse keurder keurt het hele stuk opnieuw. Overdragen vraagt geen nieuwe goedkeuring, tenzij de opdracht zelf verandert. Een hoofdsessie start haar opvolger zelf, zoals in deel 1 stap 6, met de regel uit "Het oude gesprek archiveren".

**Praat je met de eigenaar?** Dan draag je niet over: het gesprek vat zichzelf samen en je werkt verder. De eigenaar kopieert niets.

1. Houd tijdens het werk de geheugensteun bij: de beslissingen van de eigenaar in eigen woorden, wat af is, wat rest, en welke vraag op de eigenaar wacht. Een hook geeft het pad aan het begin van het gesprek, en herinnert je er met `BIJWERKEN` aan vanaf 110.000 tokens. Bij een groot ticket hoort het pad van het logboek erin.
2. Bij `AFRONDEN` werk je ze bij voor al de rest, en werk je door.
3. Na het samenvatten krijg je ze terug. Zeg in één regel dat het gesprek samengevat is, zonder vraag, en ga verder.
4. Bij `TE-VOL` is het samenvatten mislukt. Start zelf een nieuw gesprek met `create_session`, met de geheugensteun in de opdracht en de regel uit "Het oude gesprek archiveren", en geef de link. Blijft het op `PENDING`, dan zit de werkplek vol: zeg dat het begint zodra de eigenaar een gesprek afsluit dat klaar is. Werk er daarna niet meer aan.

### Het oude gesprek archiveren

Start je een nieuw gesprek met `create_session`, zet dan één van deze twee regels in de opdracht, letterlijk en alleen op een regel. De hook `eenrichting` weigert een opdracht zonder.

```
VOLLEDIGE OVERDRACHT: archiveer het gesprek dat dit startte.
GEEN VOLLEDIGE OVERDRACHT: laat het gesprek dat dit startte open.
```

De eerste mag alleen als alle vier kloppen:

- het nieuwe gesprek neemt al het resterende werk over;
- er staat geen vraag aan de eigenaar open;
- er loopt niets meer: geen agent en geen opdracht op de achtergrond;
- alles is bewaard: in de cloud gepusht, want daar verdwijnt de machine.

In elk ander geval, bij twijfel en altijd als je zelf door een sessie gestart bent als agent, zet je de tweede. Rond na een volledige overdracht je beurt meteen af.

**Ben jij het nieuwe gesprek**, en staat de eerste regel in je opdracht? Lees eerst het overgenomen werk. Daarna:

1. Vraag `get_session` zonder `session_id`: `parent_session_id` is het oude gesprek.
2. Vraag `get_session` van het oude gesprek. Werkt het nog, kijk dan later opnieuw. Wacht het op de eigenaar, of vond je bij het lezen een open vraag, lopend werk of iets wat niet bewaard is, laat het dan open en zeg dat in één regel.
3. Archiveer het met `archive_session`, zonder bevestiging te vragen, en zeg het in één regel met een klikbare link: "Het vorige gesprek is gearchiveerd: <link naar dat gesprek>".

Weigert de hook om een andere reden, dan blijft het open en sluit de eigenaar het. Elk ander gesprek archiveert de eigenaar zelf.

**Vraagt de eigenaar een gearchiveerd gesprek terug?** `unarchive_session` zet het alleen terug in de lijst: het antwoordt nog niet. Start op de werkplek daarna dit, vanuit de oude map van het gesprek (`.claude/worktrees/bridge-cse_<id>`):

```
claude remote-control --session-id session_<id>
```

Die opdracht blijft lopen zolang het gesprek open is. Is de oude map opgeruimd, omdat er niets in stond wat niet in git zat, maak dan eerst een nieuwe werkmap: het gesprek werkt in de map waaruit je het start, en mag niet in die van een ander gesprek schrijven. Doe het binnen vier uur nadat de server stopte die het gesprek droeg; later is het niet beproefd. Lukt het niet, lees dan het verslag en de geheugensteun: die blijven staan.

## Na de laatste keuring

Een oordeel geldt voor de stand die gekeurd is. Kijk ernaar zodra de branch of de hoofdbranch verandert:

- **Veranderde het werk nog, of raakt een ander gemerged voorstel dezelfde bestanden?** Dan keurt een verse keurder het geheel opnieuw. `HANDOFF.md` telt niet mee.
- **Anders** draai je alle tests opnieuw. Falen ze, dan volgt herstel en een nieuwe keuring.

De gedeelde bestanden zie je door `git diff --name-only <gekeurde commit>...origin/<hoofdbranch>` te leggen naast de bestanden van de PR.

## Het logboek

Eén bestand per groot ticket, bijgewerkt na elke stap. De test: een verse hoofdsessie kan met alleen dit bestand en git verder, zonder iets dubbel te doen. Er staat in:

- het ticket, de branch, de worktree, en wanneer de eigenaar de verdeling goedkeurde;
- elk stuk, met zijn nummer en zijn stand: open, in bouw, in keuring of af;
- per stuk: wie bouwde en keurde (id), begin en einde in Belgische tijd, de commits, het oordeel met link, het aantal afkeuringen, en `hoogste`;
- elke keuze, met de reden;
- wat rest, in volgorde;
- als laatste regel `KLAAR`, `WACHT` of `OVERGEDRAGEN` als je stopt, met de reden.

## Teksten op GitHub

Zet elke tekst eerst in een bestand en plaats ze met `github.py`, dat ook de titel nakijkt en bij twijfel niets plaatst. Weigert het, herschrijf dan de tekst. Geef de keurders dit script mee voor hun oordeel.
