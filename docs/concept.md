# Het werkkader: visie en concept

Eén manier van werken voor elk project. De principes staan bovenaan de [`README.md`](../README.md), de besluiten met hun reden in [`besluiten.md`](besluiten.md), de woorden in [`GLOSSARY.md`](../GLOSSARY.md). Een getal tussen haakjes is een besluit.

**Stand op 2026-12-22.** Gebouwd: de catalogus van plugins, de blokken in `AGENTS.md`, de woordcontrole met de git-hooks, de hook tegen wat niet terug te draaien is, de eigen werkplek die zichzelf bijwerkt, en de eerste oogst: afspraken, best practices en twee skills uit het huis, de skill `misloop`, de skill `in-stukken` met haar scripts, en de scripts en de skill voor de leerlus en de maandronde. Nog niet: een geplande oogst in een project, de drie signalen in de maandronde (71), en de getekende uitgave.

## Visie

Documenteren dient om kennis door te geven, zodat ze later een referentie is voor nieuw werk. Een nieuw project is een blanco blad, maar wat erop komt, draagt kennis over. Het werkkader is daarom een tweede brein dat sneller evolueert dan een notitieboek: het leert van elk project en verbetert zichzelf.

Wat de principes in de praktijk betekenen:

- **Overal hetzelfde gedrag, vanaf elk toestel.** Een eigen server, een VPS, een Windows-computer of de cloud: waar de sessie draait, verandert niets aan hoe de agent werkt. Het gaat over gedrag, niet over inloggegevens.
- **De methode blijft, de vraag past erin.** De vragen van een klant passen de methode bij, niet omgekeerd.
- **Klein bouwen.** Alleen wat nog niet bestaat, bouwen we zelf.

## Hoe het op een werf raakt

![Schema van links naar rechts: het repo werkkader, de plugin, het setup-script, de werkplek en de sessie. Onderaan het repo van het project, met zijn eigen AGENTS.md.](platen/onderdelen.svg)

1. **Repo `werkkader`**: de enige bron. Privé (134).
2. **Plugin**: de verpakking van dit repo, zodat Claude Code het kan inladen. Het repo is een catalogus: de plugin `werkkader` zelf, de basis en `caveman`, de laatste twee vastgezet op één versie (81).
3. **Setup-script**: zet een werkplek één keer klaar. Bijwerken gebeurt daarna bij de start van elke sessie (36).
4. **Werkplek**: de afgeschermde plek waar de agent voor één werf werkt.
5. **Sessie**: laadt de regels van het project en de plugin.

Hoe elk stuk werkt, staat in de [`README.md`](../README.md).

## Lagen

![Schema in drie lagen: bovenaan het repo werkkader met zijn mappen, in het midden de werkplekken die het ophalen, onderaan de repo's met hun blokken in AGENTS.md.](platen/lagen.svg)

- **Basis en eigen laag** (61). De basis zijn de skills van Matt Pocock, overgenomen zoals ze zijn. De eigen laag vult aan of overschrijft bewust, telkens met een reden.
- **Van altijd geladen naar zelden geladen** (64). `afspraken/` staat in elk repo en is dus kort. Een skill laadt als de taak erom vraagt, een best practice als het onderwerp speelt: de skill `best-practices` wijst het bestand aan.
- **Letterlijk in elk repo** (24, 114). De gedeelde regels staan als blok in `AGENTS.md`, zodat ze ook gelden als een werkplek het setup-script mist.
- **Bewaking** (34, 35, 151). Het uitgangspunt: wat afgesproken is, wordt technisch afgedwongen. Een verouderd blok geeft een waarschuwing. Een verboden naam of een geheim houdt de commit tegen.

## Wie schrijft waar

![Schema: links de werkplekken, elk met een eigen netwerk, rechts GitHub. De werkplek van het huis en die van het werkkader schrijven op een tak van werkkader, nooit op main. De eigenaar merget en tekent. De werkplek van een project met klanten schrijft alleen in zijn eigen repo.](platen/wie-schrijft-waar.svg)

Het werkkader is een eigen project met een eigen werkplek en een eigen netwerk (84). Die werkplek werkt aan het werkkader zelf en doet de maandronde (90). Een wijziging komt als voorstel op een eigen tak, en alleen de eigenaar merget (93), want ze raakt elk project.

**Waarom tekenen.** Een agent met schrijfrecht kan een tag zetten. Alleen een handtekening met een sleutel die geen enkele werkplek heeft, bewijst dat de eigenaar een versie vrijgaf. Dat begint bij de eerste app die online staat (86, 101). Tot dan krijgt het huis elke versie meteen, als kanarie, en een ander project ze na 7 dagen zonder probleem (116).

## De leerlus

![Schema van de leerlus: opmerken in elk project, wekelijkse oogst, voorstel op een eigen tak, aanvaarden door de eigenaar, uitgave, en overnemen door elke werkplek. Een project met klanten loopt via de maandronde.](platen/leerlus.svg)

Zo wordt een les uit een project een best practice in de eigen laag. De basis doorloopt de lus niet: daar is de community de bron.

1. **Opmerken** (65, 66, 127). De agent zet een les meteen in de best practices van het eigen project. Kan ze ook elders gelden, dan noteert hij ze ook als kandidaat-les: een issue met het label `les`. Dat gebeurt in vier gevallen: een correctie of afwijkende beslissing van de eigenaar, een aanpak die faalt en een andere die werkt, een ticket dat veel langer loopt om een herbruikbare reden, of "onthoud dit". Een handoff telt niet. Liep een sessie mis, dan zoekt de skill `misloop` eerst de oorzaak in het verslag van die sessie (129).
2. **Toetsen** (63). Drie vragen: geldt ze ook in een ander soort project, komt ze uit echte ervaring met een bron, en past ze bij hoe de eigenaar werkt, of gaat ze er bewust tegenin met een reden? Anders blijft ze in het project.
3. **Oogsten** (89, 95). Elke week bundelt een project zonder klanten zijn lessen tot één voorstel, met per les de bron (126).
4. **Maandronde** (90, 94, 99). Een project met klanten schrijft geen voorstel, want klantdata kan de agent instructies geven. De werkplek van het werkkader leest en keurt zijn lessen, zoekt lessen die twee projecten delen, en kijkt of de basis een nieuwe versie heeft die 14 dagen oud is (115). De skill `oogst` beschrijft beide rondes.
5. **Aanvaarden** (44, 93). Alleen de eigenaar aanvaardt of weigert een voorstel, en merget.
6. **Doorgroeien** (64). Een best practice die telkens terugkomt, wordt een afspraak. Een reeks over één werk wordt een skill.
7. **Vergeten** (68). Een best practice die 1 maand niet bevestigd is, komt in "Herbekijken". Schrappen doet alleen de eigenaar.

**Klanten** (70). Een eis van één klant blijft in het repo van dat gebouw, tot een klant van een ander gebouw hetzelfde vraagt.

**Voorbeeldrepo's** (69). Publieke repo's zijn een vertrekpunt. Een idee eruit wordt pas een best practice na gebruik in een eigen project.

## Meerdere agents aan één project

| Niveau | Hoe | Waarom |
|---|---|---|
| Sessies tegelijk aan één repo | Eén ticket per sessie, eigen worktree en branch (54) | Sessies zitten elkaar niet in de weg |
| Afstemming tussen sessies | Issues en blokkeringen op GitHub, plus de handoff (106) | Agents stemmen slecht af met elkaar; de stand staat daarom buiten de agents |
| Wanneer parallel | Alleen als tickets geen bestanden delen (55) | Een conflict komt dan niet pas bij het mergen boven |
| Agents per soort werk aan één muur | Na elkaar, elk een eigen ticket; mortel eerst; keuren mag tegelijk, de verifier als laatste (105 tot 111) | De eigenaar observeert en tekent de release |
| Een groot ticket | In stukken na elkaar, elk met een verse bouwer en een andere keurder (131) | Elke bouwer begint fris, en een fout komt vroeg boven |
| Meerdere agents in één taak | Alleen voor zoeken en nakijken (56), behalve bij een groot ticket | Kost veel meer tokens en geeft voor code meestal hetzelfde |
| Agents zonder toezicht | In een wegwerpcontainer | Een fout blijft in de container |

### Een groot ticket in stukken

Een agent heeft een geheugen dat vol raakt. Hoe voller, hoe makkelijker hij iets vergeet. Een groot ticket gaat daarom in stukken: voor elk stuk een nieuwe agent die bouwt, en een andere die het nakijkt voor het volgende stuk begint.

![Schema: een klein ticket gaat naar één bouwer en één keurder. Een groot ticket gaat in stukken: de eigenaar keurt de verdeling goed, elk stuk wordt gebouwd en door een andere agent gekeurd, daarna wordt het geheel gekeurd en merget de eigenaar. Onderaan hetzelfde met een badkamer.](platen/in-stukken.svg)

- **Wat de eigenaar doet:** ja zeggen tegen de verdeling, en op het einde mergen. Daartussen komt er alleen een vraag als de opdracht zelf verandert, bij iets wat niet terug te draaien is, of na drie afkeuringen van een stuk.
- **Een klein ticket** blijft bij één bouwer en één keurder. Elke extra agent leest eerst alle regels opnieuw, en dat loont niet voor klein werk.
- **Raakt een agent vol**, dan schrijft hij in het logboek wat af is en wat rest, en gaat een verse agent verder (146).
- **Raakt een gesprek met de eigenaar vol**, dan vat het zichzelf samen en werkt het verder. De geheugensteun bewaart wat letterlijk moet blijven kloppen (146).
- **Verandert er na de laatste keuring nog iets aan het werk**, of raakt een ander voorstel dezelfde bestanden, dan wordt het geheel opnieuw gekeurd. Anders draaien alleen de tests opnieuw (133).

Stand op 2026-12-22: de skill `in-stukken` beschrijft de stappen, `scripts/context.py` meet het geheugen, en een hook meldt een agent zelf dat hij vol raakt (145). De werkwijze is één keer getest, op een klein ticket. Bij het eerste echte grote ticket meten we opnieuw.

## Verifiëren en groeiend vertrouwen

Dit geldt voor elk project. De regels staan in `afspraken/alle.md`, de stappen in de skill `verifieren`. De teller van het vertrouwen heeft alleen het huis.

- **Een verifier keurt, niet de bouwer.** Een aparte agent met verse context draait de tests opnieuw, verzamelt zelf het bewijs en zet zijn oordeel. Zo kan de bouw ook zonder toezicht goed werk leveren.
- **Klaar betekent bewezen.** Voor het bouwen ligt vast wat klaar is, met een bewijs per punt. De verifier maakt dat niet strenger en niet losser.
- **Vertrouwen groeit per soort werk.** Een oplevering is schoon als de verifier ze bij de eerste poging goedkeurt en er binnen 7 dagen niets misgaat. Na 10 schone opleveringen op rij kan de bouw meer: eerst zelf een ticket sluiten na een goedkeuring, als er niets meer voor de eigenaar openstaat, daarna meer werk per keer. Wat altijd bij de eigenaar blijft, verandert nooit.
- **Stijgen is een keuze, zakken gaat vanzelf.** De eigenaar bevestigt elke stap omhoog. Een ingreep zet het soort werk een stap lager en de teller op nul. Drie afkeuringen, of een actie die niet terug te draaien is, zet het terug naar het begin.
- **Eén bron.** De teller komt uit de oordelen op de tickets, nooit uit wat de bouw over zichzelf zegt. Meer vertrouwen schrapt de verifier nooit.

## Wayfinder: beslissen voor bouwen

Een concept, nog zonder tickets (75). Wayfinder brengt onzekerheden en beslissingen in kaart als een kaart met tickets, voor er gebouwd wordt. Betrouwbaarheid gaat boven automatisering: niets automatiseren wat nog niet bewezen is.

**Ontwerpprincipes**

- **A. Geen tweede bord.** Wayfinder beheert beslissingen, het bord beheert uitvoering. Niets twee keer bijhouden.
- **B. Beslissen voor uitvoeren.** Een ticket van een kaart beantwoordt een vraag of legt een keuze vast. Daarna komen gewone tickets.
- **C. Duidelijk wie aan zet is.** Per ticket: wie, welke actie, wat nodig is om verder te gaan, en of het geblokkeerd is. Een agent beslist niet in plaats van de eigenaar.
- **D. Terug te vinden.** Elke beslissing staat op haar ticket, met context en gevolgen, en als één regel op de kaart.
- **E. Eenvoud eerst.** Geen nieuw label, toestand of taak zonder aantoonbaar probleem.

**Toetsingskader** (WF-01 tot WF-22)

1. Elk ticket van een kaart bevat een concrete vraag, onzekerheid of beslissing.
2. Elke kaart heeft een duidelijk einddoel en toont wat nu aan de beurt is.
3. Wayfinder dupliceert geen gewone ontwikkeltaken.
4. Een blokkade valt pas weg als de vereiste beslissing af is.
5. Beslissingen staan op het ticket en op de kaart.
6. Bestaande beslissingen en onderzoek worden hergebruikt waar ze passen.
7. Wayfinder start alleen uitdrukkelijk.
8. Gewone uitvoeringstickets volgen de bestaande werkwijze.
9. Elk ticket heeft hoogstens één actieve toestand.
10. Elk actief ticket heeft een duidelijke verantwoordelijke.
11. Een agent doet niets waarvoor toestemming van een mens nodig is.
12. Geplande taken blijven binnen hun bevoegdheden.
13. Een mislukte actie verandert de toestand niet onterecht.
14. Een blokkade zegt wat nodig is om verder te gaan.
15. Tickets en kaarten sluiten alleen als de afsluitcriteria gehaald zijn.
16. De werkwijze blijft beheersbaar, zonder onnodige complexiteit.
17. Een mogelijk verouderde beslissing wordt opnieuw bekeken als de context verandert.
18. Controles op samenhang tonen ontbrekende of tegenstrijdige informatie.
19. Automatische wijzigingen zijn traceerbaar.
20. De eigenaar kan tickets blokkeren, uitstellen, heropenen en de verantwoordelijke wijzigen.
21. Een automatische controle claimt niet meer zekerheid dan ze biedt.
22. De kern van de werkwijze blijft onafhankelijk van een project.

**Geleerd uit de eerste kaart**

- Werkt: sub-issues en blokkeerlinks van GitHub, één regel per beslissing op de kaart, en één toestand per ticket, afgedwongen door een script met tests.
- Claimen door een ticket toe te wijzen zegt niets als de eigenaar en de agent één account delen (WF-10).
- Een geblokkeerd ticket dat op het bord staat, lijkt aan de beurt (WF-14).
- Een ticket vrijgeven was alleen een instructie, zonder controle (WF-04, WF-18).
- Een beslissing had geen vast formaat en kon op vier plaatsen landen (WF-05, principe A).
- Een geplande taak die tickets afwerkte zonder proefrun is teruggedraaid (78).

**Plan.** Elke fase wordt nagegaan voor de volgende begint.

| Fase | Wat | Klaar als |
|---|---|---|
| 1. Fundament | Eén plek die zegt hoe een kaart werkt: claimen met een toestand, wie wat mag, een geblokkeerd ticket blijft van het bord (77), een vast formaat voor een beslissing | Een nieuwe sessie vindt alles op één plek, en het formaat is getoetst op een echte kaart |
| 2. Controles die alleen melden | Een script dat leest en meldt: een geblokkeerd ticket met een toestand, een vrij ticket zonder, een gesloten ticket zonder regel op de kaart, een kaart zonder einddoel. Het zegt ook wat het niet nagaat | Tests met verzonnen kaarten, en de uitvoer op een echte kaart klopt |
| 3. Beperkte automatisering | Na minstens één kaart die met de hand en met de controle van fase 2 liep: open beslissingen signaleren, en een ticket vrijgeven voorstellen als comment. De eigenaar of de sessie zet de toestand | De criteria hieronder zijn gehaald voor elk deel |
| 4. Uitbreiding | Pas na aantoonbaar betrouwbare werking, elk apart gegrild en beproefd: automatische overgangen, tickets vrijgeven, onderzoek als geplande taak, verouderde beslissingen opsporen | Per uitbreiding een proef met een einddatum en een evaluatie |

**Een proces wordt pas geautomatiseerd als** de werking beschreven is, invoer en uitvoer voorspelbaar zijn, de foutscenario's gekend zijn, een fout te zien is en beheersbaar blijft, de eigenaar de actie kan nagaan en waar mogelijk terugdraaien, en er genoeg ervaring met de hand is.

**Wat niet**: geen herbouw van de werkwijze zonder noodzaak, geen complexiteit voor situaties die nog niet bestaan, geen automatische beslissing op onvolledige context, geen automatische sluiting op een oppervlakkige controle, geen dubbele administratie tussen kaart en bord, en geen bredere bevoegdheden voor agents zonder reden.

## Wat nog getest moet worden

Een besluit is een aanname tot een test het bevestigt (51). De rooktest liep op wegwerp-repo's, van 2026-12-10 tot 2026-12-21.

| Nr | Bewering | Stand |
|---|---|---|
| 1 | Een eigen map voor git-hooks in een repo schakelt de gedeelde hook uit | geslaagd: het lek bestaat, daarom besluit 41 |
| 2 | Een sessie in de cloud laadt de regels en skills van het repo, niet het globale bestand van een andere werkplek | geslaagd |
| 3 | Uploads op het account komen in elke sessie in de cloud | geslaagd: daarom besluit 42 |
| 4 | Een setup-script in de cloud kan het repo ophalen en de skills klaarzetten | **half**: openbaar lukt, privé niet, want er is geen login voor GitHub. Een werkplek in de cloud krijgt daarom een sleutel (134) |
| 5 | Een privé-repo werkt als catalogus op een eigen server | geslaagd |
| 6 | Het sync-script vult de blokken en de hook waarschuwt bij een verschil | geslaagd |
| 7 | Een werkplek neemt alleen een getekende uitgave over, en weigert er ook een met een vervangen voorbeeld van de handtekening | **open**: wacht op de eerste app die online staat (101) |
| 8 | Een cloudsessie gebruikt de vastgezette versie van de basis | geslaagd |
| 9 | Hooks uit een plugin draaien in een cloudsessie | geslaagd |

Verder nog te bewijzen:

- **De verhuis van een werkplek** van een eigen server naar een VPS of de cloud, binnen een uur, met een GitHub-token en een netwerk per werf.
- **De kanarie en de rijptijd** (115, 116, 143): gebouwd en getest met een nagebootste GitHub; er is nog geen tweede project.
- **Een groot ticket in stukken** (131): of het beter of goedkoper is dan één sessie, en hoe het loopt na een afkeuring.
- **De leerlus zelf** (71). Drie signalen: minder correcties per sessie, een nieuw project klaar binnen één sessie, en lessen die een tweede project bevestigt. Daalt het aantal correcties niet na 3 maanden, dan herbekijken we het concept.
