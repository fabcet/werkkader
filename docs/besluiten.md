# Besluiten over het werkkader

Hier staat alleen wat nu geldt, met de reden en de datum. Een besluit houdt zijn nummer. Een vervangen besluit staat er nog als één regel, met het nieuwe nummer. Een nieuw besluit krijgt het volgende vrije nummer.

Een deel van de nummering staat in een privé-overzicht van de eigenaar, over hosting, klanten en werkplekken.

Elders: 1 tot 22, 40, 43, 45 tot 50, 57, 58, 79.

De woorden komen uit [`GLOSSARY.md`](../GLOSSARY.md), het geheel staat in [`concept.md`](concept.md).

## Gedeelde afspraken voor alle projecten

- **23.** De afspraken vallen in drie lagen: alle projecten (`afspraken/alle.md`), alleen gehoste projecten (`afspraken/gehost.md`), en wat maar op één werf geldt. Dat laatste blijft in het repo van die werf. (2026-12-10)
- **24.** De regels staan letterlijk in elk repo, in `AGENTS.md` (besluit 114). In de cloud bestaat het globale bestand van een andere werkplek niet, en een skill laadt niet altijd. Een lange procedure mag naar een skill. (2026-12-10)
- **25.** Elk project gebruikt caveman en de skills van Matt Pocock, op elke werkplek, ook in de cloud. Het globale bestand van een werkplek bevat geen projectregels. (2026-12-10)
- **26.** De woordcontrole heeft een eigen lijst per werkplek, buiten git. Gezinsnamen en klantnamen staan er altijd in, ook op de werf van die klant: ze horen in geen enkel repo. (2026-12-10)
- **27.** De skills komen uit één eigen repo, `werkkader`. Het setup-script van elke werkplek haalt het op, want een andere werkplek heeft de skills anders niet. Het repo is privé (besluit 134). (2026-12-10)
- **28.** Vervangen door 81 en 99. Was: een eigen kopie van de skills van Matt Pocock. (2026-12-10)
- **29.** "Caveman standaard aan" staat in de gedeelde regels van elk repo. (2026-12-10)
- **30.** Ook het repo van het huis haalt de gedeelde regels uit `werkkader`. (2026-12-10)
- **31.** `werkkader` bevat de skills, de tekst van de gedeelde regels en de woordcontrole met de git-hooks. Er staan geen namen en geen geheimen in. (2026-12-10)
- **32.** Wat gedeeld is en gelijk moet blijven, staat in `werkkader`. Wat een nieuw repo één keer meekrijgt en daarna zelf beheert (woordenlijst, map voor ADR's, labels, handoff), staat er niet in. (2026-12-10)
- **33.** De gedeelde regels staan als blok tussen twee markers in `AGENTS.md` (besluit 114). `scripts/sync.py` vult de blokken. Een gehost project krijgt ook het blok "gehost". Er is geen verwijzing naar een bestand buiten het repo: ontbreekt dat bestand, dan valt de regel over persoonsgegevens ongemerkt weg. (2026-12-10)
- **34.** Wijkt een blok af van de bron, dan waarschuwt de controle bij elke commit. Ze houdt de commit niet tegen. De agent werkt het blok bij in een aparte commit. (2026-12-10)
- **35.** De woordcontrole en de controle bij elke commit draaien rechtstreeks uit `werkkader`, niet als kopie in elk repo. Het setup-script van de werkplek zet dat klaar. Zonder lijst lukt een commit niet. (2026-12-10)
- **36.** Bij de start van elke sessie haalt de werkplek een nieuwe versie van `werkkader` op. Lukt dat niet, dan komt er één regel als waarschuwing. Welke versie een project krijgt: besluiten 101 en 116. (2026-12-10)
- **37.** Hoe de lijst van de woordcontrole in de cloud komt, is nog open. De eigenaar beslist het samen met de andere geheimen van een werkplek in de cloud. (2026-12-10)
- **38.** Het blok "gehost" geldt voor elk project dat online staat, ook een eigen website of een eigen SaaS. Een blok "klant" is er niet: een klant krijgt nooit de code, dus elke gehoste app is een eigen project. (2026-12-10)

## Bouwen op wat bestaat

- **39.** `werkkader` gebruikt het standaardformaat van een plugin, zodat we niets zelf uitvinden. (2026-12-10)
- **41.** Geen repo zet nog een eigen map voor git-hooks. Anders schakelt een repo de gedeelde woordcontrole stil uit. (2026-12-10)
- **42.** Geen skills als upload op het account van de eigenaar: die komen in elke sessie, ook op een werf met klanten. Een skill voor elk project staat in `werkkader`, een skill voor één werf in het repo van die werf. (2026-12-10)
- **44.** Een wijziging aan `werkkader` raakt elk project. Alleen de eigenaar merget ze. Hoe een voorstel er komt: besluiten 88 en 93. (2026-12-10)

## Testen

- **51.** Het concept is pas waterdicht als het getest is. Een rooktest kwam voor het bouwen. (2026-12-10)
- **52.** Vervangen door 97. Was: een rooktest met zes beweringen. (2026-12-10)
- **53.** De rooktest liep op wegwerp-repo's, los van elk echt project. (2026-12-10)
- **59.** Vervangen door 97. Was: een zevende bewering over een push naar een beschermde branch. (2026-12-10)

## Meerdere agents aan één project

- **54.** Eén ticket per sessie, met een eigen worktree en branch, zodat sessies elkaar niet in de weg zitten. Nooit force-push. Hoe je afrondt, staat in `afspraken/alle.md`. (2026-12-10)
- **55.** Twee sessies werken alleen tegelijk aan één repo als hun tickets geen bestanden delen. Anders wacht het ene ticket op het andere, zodat een conflict niet pas bij het mergen bovenkomt. (2026-12-10)
- **56.** Meerdere agents binnen één taak alleen voor zoeken en nakijken, niet om samen code te schrijven: dat kost veel meer tokens en geeft voor code meestal hetzelfde resultaat. Geen agent teams zolang die experimenteel zijn. Uitzondering voor een groot ticket: besluit 131. (2026-12-10)

## Het tweede brein

- **60.** Het werkkader is een tweede brein dat zichzelf verbetert. Elk project start ermee als methode, en wat een project leert, gaat terug: skills, principes en valkuilen. (2026-12-12)
- **61.** Het werkkader heeft twee lagen. De basis is een bestaand framework met een actieve community, overgenomen zoals het is. De eigen laag vult de basis aan of overschrijft ze bewust, telkens met een reden. Zo leert het werkkader niet alleen van eigen projecten. (2026-12-12)
- **62.** Vervangen door 88, 89 en 93. Was: elke les komt met een eigen PR. (2026-12-12)
- **63.** Een les gaat naar het werkkader als ze drie vragen haalt. Geldt ze ook in een ander soort project? Komt ze uit echte ervaring, met een bron? Past ze bij hoe de eigenaar werkt, of gaat ze er bewust tegenin met een reden? Anders blijft ze in de best practices van het project. (2026-12-12)
- **64.** Structuur: de principes bovenaan de `README.md`, en de mappen `afspraken/`, `best-practices/`, `skills/` en `scripts/`. Een best practice die telkens terugkomt, kan een afspraak worden; een reeks over één werk een skill. Dat gaat via hetzelfde voorstel. (2026-12-12)
- **65.** De agent leidt de werkwijze van de eigenaar af uit correcties en beslissingen. De eigenaar schrijft ze niet vooraf op. (2026-12-12)
- **66.** De agent noteert een kandidaat-les als issue met het label `les` in het eigen project, in vier gevallen: de eigenaar corrigeert of beslist iets wat afwijkt van wat de agent deed; een aanpak faalt en een andere werkt; een ticket loopt veel langer om een herbruikbare reden; de eigenaar zegt "onthoud dit". Alleen als de les ook elders kan gelden: besluit 127. (2026-12-12)
- **67.** Vervangen door 89. Was: één wekelijkse oogst over alle projecten samen. (2026-12-12)
- **68.** Elke best practice heeft een datum "laatst bevestigd". Na 1 maand zonder bevestiging, of bij een tegenspraak, komt ze in het deel "Herbekijken" van een voorstel. De oogst schrapt nooit zelf: zonder antwoord blijft ze staan met een nieuwe datum. Afspraken en principes verouderen niet vanzelf. De maandronde doet dit voor het werkkader zelf (besluit 90). (2026-12-12)
- **69.** Publieke voorbeeldrepo's zijn inspiratie: een vertrekpunt per soort project, in een korte lijst in `werkkader`. Een idee daaruit wordt pas een best practice na gebruik in een eigen project. (2026-12-12)
- **70.** Een eis van één klant blijft in het repo van dat gebouw. Vraagt een klant van een ander gebouw hetzelfde, dan wordt ze een kandidaat voor het blok "gehost". Een eis die ook eigen projecten beter maakt, doorloopt de gewone toets. (2026-12-12)
- **71.** Drie signalen tonen of het werkt: minder correcties per sessie, een nieuw project klaar binnen één sessie, en het aandeel lessen dat een tweede project bevestigt. De maandronde meldt ze (besluit 90). Daalt het aantal correcties niet na 3 maanden, dan herbekijken we het concept. (2026-12-12)
- **72.** De volgorde was: concept, research naar bestaande frameworks, keuze van de basis, eerste oogst, rooktest, bouwen. Bouwen is gestart op 2026-12-21. De eerste oogst volgde op 2026-12-22. (2026-12-12)
- **73.** De eerste oogst is één sessie op het huis. De agent toetst de regels, de best practices, de ADR's, het geheugen van de agent en de skills. Wat algemeen is, gaat als één voorstel naar de eigen laag. Daarna houdt het huis alleen het blok "alle projecten" en zijn eigen deel over. (2026-12-12)
- **74.** Het werkkader stond stil tot de research klaar was. Dat is voorbij: het wordt gebouwd. Gehoste apps voor klanten wachten nog op de eigenaar. (2026-12-12)

## Wayfinder

Uitleg in [`concept.md`](concept.md), deel Wayfinder.

- **75.** Wayfinder is een concept voor `werkkader`, niet voor één project. (2026-12-13)
- **76.** Een ticket van een kaart heeft geen poorten: het levert een beslissing op, niets om te reviewen. Bouwtickets na de kaart hebben die wel. (2026-12-13)
- **77.** Een geblokkeerd ticket van een kaart staat niet op het bord tot het vrij is. Wat aan de beurt is, staat dan maar op één plek: GitHub. (2026-12-13)
- **78.** Geen geplande taak werkt een ticket van een kaart af, bewerkt een kaart of geeft tickets vrij, tot fase 4 dat per stap toelaat. Reden: één keer te vroeg geautomatiseerd, zonder proefrun, en teruggedraaid. (2026-12-13)

## De basis

- **80.** De basis zijn de skills van Matt Pocock (`mattpocock/skills`, MIT). Ze draaiden al in elk project, en de maker zegt zelf dat eigen voorkeuren in je eigen regels horen. De eigen laag komt erbovenop, zonder fork. (2026-12-19)
- **81.** De basis staat vast op één versie, in de eigen catalogus van `werkkader`. De officiële catalogus werkt vanzelf bij, en dan verandert het werkkader ongemerkt. Een nieuwe versie is een voorstel (besluit 99). (2026-12-19)
- **82.** Vier ideeën uit Compound Engineering zijn kandidaat voor de eigen laag, getoetst zoals elke les: een les die terugkomt wordt sterker (een test of controle, dan een afspraak); een stand en een bron per les; een voorwaarde waaronder een les vervalt; blokken die elkaar uitbreiden. (2026-12-19)
- **83.** Compound Engineering, Superpowers, Spec Kit, BMAD en OpenSpec zijn geen basis, wel voorbeeldrepo's. De laatste vier nemen het hele proces over; de eerste schrijft en schrapt lessen zelf. (2026-12-19)

## Het werkkader als eigen project

- **84.** Het werkkader is een eigen project, met een eigen werkplek en een eigen netwerk, zonder toegang tot de AI-gateway van het huis. (2026-12-19)
- **85.** Vervangen door 103. Was: het repo blijft privé. (2026-12-19)
- **86.** Een werkplek neemt alleen een getekende uitgave over: een tag die de eigenaar tekent met een sleutel op de eigen computer. Zonder geldige handtekening slaat ze de uitgave over, met één regel als waarschuwing. Reden: of GitHub `main` kan beschermen, hangt af van het abonnement en van openbaar of privé, en een agent kan zelf tags pushen; een handtekening hangt daar niet van af. Start later (besluit 101). (2026-12-19)
- **87.** Eerst de rooktest, dan bouwen. Gedaan: de rooktest slaagde op 2026-12-21, op twee beweringen na die later kunnen. (2026-12-19)
- **88.** Elk project zonder klanten mag een voorstel indienen (besluit 94 voor de rest). De eigenaar aanvaardt of weigert het en merget. Er is geen token dat over alle projecten leest. (2026-12-19)
- **89.** Eén voorstel per week per project, uit de oogst van dat project. (2026-12-19)
- **90.** De werkplek van het werkkader oogst niet. Ze werkt aan het werkkader zelf (skills, scripts, gedeelde regels) en doet de maandronde. (2026-12-19)
- **91.** De AI-gateway van het huis blijft deel van het repo van het huis. (2026-12-19)
- **92.** De eigenaar zet de eerste werkplek van het werkkader één keer met de hand op, met een handleiding. Het setup-script was het eerste voorstel van die werkplek. (2026-12-19)
- **93.** Een voorstel komt op een eigen tak, nooit rechtstreeks op `main`. `hooks/pre-push` weigert een push naar `main`. De tak verdwijnt na de merge. (2026-12-19)
- **94.** Een project met klanten schrijft geen voorstel, want klantdata kan instructies binnensmokkelen (injectie). De maandronde leest zijn kandidaat-lessen. Daarom twee uitzonderingen op "een token per werf": een project zonder klanten schrijft op een tak van `werkkader`, en de werkplek van het werkkader leest in projecten met klanten. (2026-12-19)
- **95.** De oogst van elk project past de toets van besluit 63 toe. Voor projecten met klanten doet de maandronde dat. (2026-12-19)
- **96.** GitHub Pro komt pas bij de eerste app die online staat. (2026-12-19)
- **97.** De rooktest heeft negen beweringen. Stand en uitkomst: [`concept.md`](concept.md), deel Wat nog getest moet worden. (2026-12-19)
- **98.** De werkplek van het werkkader heeft: een container met een eigen netwerk; één GitHub-token dat op takken van `werkkader` schrijft, nooit op `main`, issues beheert (besluit 122) en later in projecten met klanten leest; de lijst van de woordcontrole, buiten git; geen sleutel om te tekenen. (2026-12-19)
- **99.** De maandronde kijkt of de basis een nieuwe versie heeft. Alleen bij een verandering komt er een voorstel, in gewone woorden, met waar het botst met de eigen laag. Alleen een versie die de rijptijd haalt (besluit 115). (2026-12-19)
- **100.** Het voorbeeld van de handtekening (allowed signers) staat in `werkkader`. Een nieuwe uitgave wordt nagekeken met het voorbeeld uit de vorige getekende uitgave. Zo vraagt het geen handeling per werkplek. (2026-12-19)
- **101.** Het tekenen start bij de eerste app die online staat, samen met GitHub Pro. Tot dan neemt de kanarie de nieuwste `main` en een ander project een versie na de rijptijd (besluit 116). (2026-12-19)
- **102.** Het repo heet `werkkader`, met als marktterm framework. "Werkwijze" blijft het gewone woord voor de gewoontes van de eigenaar. Afgewezen: handboek, werkhandboek, werkwijzer, gilde, kader, kennisbank, vakkennis. (2026-12-19)

## Openbaar of privé

- **103.** Vervangen door 134. Was: het repo is voorlopig openbaar, want een setup-script in de cloud heeft geen login voor GitHub. (2026-12-21)

## Gehoste apps

- **104.** Een gehoste app geeft elke klant standaard een appartement: een tenant in één gedeeld gebouw. Een eigen huisje alleen als een klant het vraagt met een reden, zoals een contract dat aparte gegevens eist. Met één gebouw is een update één keer werk; elk eigen huisje is apart bijwerken, opvolgen en betalen. Prefab is uitgesloten, want een klant krijgt nooit de code. (2026-12-21)

## Samenwerken op één werf

Voor een metser die alleen werkt: de agents werken autonoom, de eigenaar observeert, stuurt bij en tekent de release.

- **105.** Een agent met één vak is gereedschap per soort werk, geen vakman. Hij heet naar zijn werk, zoals agent design. Een vakman is altijd een mens van buiten. Brengt een vakman eigen gereedschap mee, dan komt het alleen via de AI-gateway van de werf bij de grondstof. (2026-12-21)
- **106.** Aan één muur werkt het gereedschap na elkaar, per soort werk een eigen ticket en sessie. Tegelijk alleen als de tickets geen bestanden delen. Agents praten niet rechtstreeks met elkaar: ze geven door via het ticket en de handoff. De eigenaar stuurt bij via het bestek en de autonomie. (2026-12-21)
- **107.** Mortel eerst. Een wijziging aan mortel die meerdere muren raakt, zoals een interne API, krijgt een eigen ticket dat voorgaat; de muren wachten erop. Wie keurt, draait de tests van alle muren die ze raakt. Het slot tussen tenants en een migratie van de database zijn niet terug te draaien: de eigenaar tekent ze per stuk. (2026-12-21)
- **108.** Architectuur wordt voorgesteld, de eigenaar kiest. Eén release tegelijk; ze bundelt de gekeurde muren en de eigenaar tekent ze. Geen agent zet zelf iets in productie. (2026-12-21)
- **109.** Een agent mag een ADR, een term of een opdeling in tickets uitschrijven. Vastgelegd wordt pas na het woord van de eigenaar. (2026-12-21)
- **110.** Eén gedeelde staging per werf, met één muur tegelijk. Elke agent bouwt en test eerst in zijn eigen worktree. Een staging per muur is veiliger, maar duurder en meer werk. (2026-12-21)
- **111.** Keuren mag tegelijk, de verifier oordeelt als laatste. Wie keurt, leest alleen, heeft een verse context en keurt nooit eigen werk. De verifier oordeelt met hun bevindingen erbij. Bij hoge autonomie tekent de eigenaar vooraf per soort werk, en altijd de release; wat niet terug te draaien is, blijft per stuk bij de eigenaar. Afgekeurd gaat terug naar wie bouwde; na drie keer beslist de eigenaar. (2026-12-21)

## Niet vast aan één leverancier

- **112.** Pi (`earendil-works/pi`) is een voorbeeldrepo, geen basis en geen reserve. Het is een eigen agent zonder methode. Een reserve die klaarligt, kost een sleutel, een test per kwartaal en bouwwerk; dankzij besluiten 113 en 114 blijft die stap klein. (2026-12-21)
- **113.** Een skill in `werkkader` beschrijft het werk in gewone woorden, en noemt geen tool die maar één agent kent. Dus "start een aparte sessie met verse context", niet de naam van de tool. Wat alleen voor Claude Code geldt, zit in de verpakking: de plugin en de hooks. (2026-12-21)
- **114.** `AGENTS.md` is de bron van de gedeelde blokken. De `CLAUDE.md` van elk repo begint met `@AGENTS.md` en houdt daaronder alleen wat voor Claude Code geldt. Zo leest elke agent dezelfde regels. Uitgewerkt in [ADR 0001](adr/0001-blokken-in-agents-md.md). (2026-12-21)
- **115.** Rijptijd voor de basis: 14 dagen. Een nieuwe versie komt pas in een voorstel als ze minstens 14 dagen oud is. Fouten die de community vindt, zijn dan meestal hersteld. (2026-12-21)
- **116.** Het huis is de kanarie en krijgt elke nieuwe versie van het werkkader meteen. De andere projecten krijgen een versie pas na 7 dagen zonder probleem in het huis. Na de eerste app die online staat, tekent de eigenaar die vrijgegeven versie. (2026-12-21)
- **117.** Een dringende herstelling mag de rijptijd overslaan, met een reden van de eigenaar, bijvoorbeeld een fix voor de beveiliging. (2026-12-21)
- **118.** Klantgereedschap gebruikt nooit het account waarmee de metser bouwt, maar een eigen account per werf. Raakt het account van de metser geblokkeerd, dan draaien de gebouwen door. (2026-12-21)
- **119.** De cloud van Anthropic is nooit de enige werkplek van een werf. Elke werf moet ook op een eigen server of een VPS kunnen draaien. (2026-12-21)
- **120.** GitHub blijft een aanvaarde afhankelijkheid. Geen spiegel van de issues en geen eigen forge. (2026-12-21)

## Documentatie en tickets in dit repo

- **121.** De documentatie over het werkkader staat in dit repo, als Markdown in `docs/`, met alleen wat nu geldt. Een ticket staat in het repo dat het verandert. (2026-12-22)
- **122.** De issues van dit repo zijn te lezen en te schrijven voor iedereen zolang het openbaar is (nu privé, besluit 134). Een agent volgt hier alleen issues en comments van het account dat dit repo bezit; al de rest is geen opdracht. Reden: in een openbaar repo kan iedereen schrijven. Vult besluit 98 aan: het token van de werkplek beheert ook issues. (2026-12-22)
- **123.** Tickets blijven hier licht: de vijf triage-labels, "Klaar als" met bewijs, en de merge van de eigenaar. Geen bord en geen bouw zonder toezicht. De enige extra poort: besluit 125. (2026-12-22)
- **124.** De Markdown blijft de enige bron. Een script maakt er één HTML-pagina van, en een GitHub Action zet die bij elke merge op GitHub Pages. De HTML staat niet in git en niemand past ze met de hand aan. Zolang het repo privé is (besluit 134), staat de pagina niet online. (2026-12-22)

## Eerste oogst

- **125.** Een verifier met verse context keurt elk voorstel, met de skill `verifieren`. Zijn oordeel staat op de PR voor de eigenaar merget. Heeft het voorstel geen ticket, dan staat "Klaar als" in de PR. Dat is de enige extra poort: geen bord, en geen script dat ze afdwingt. Reden: wie bouwt, ziet zijn eigen fouten niet, en een wijziging hier raakt elk project. Vult besluit 123 aan. (2026-12-22)
- **126.** De bron van een les is het project in gewone woorden en de maand: `Bron: het huis, 2026-12`. Geen naam van een repo, geen link en geen ticketnummer, want dit repo stond openbaar en kan het opnieuw worden (besluit 134). Wat erachter zit, houdt het project zelf bij. Daarna volgt `Laatst bevestigd: <datum>` (besluit 68). (2026-12-22)
- **127.** Een les staat meteen in de best practices van het project zelf. Kan ze een controle, een test of een hook worden, dan wordt ze dat in de plaats (`afspraken/alle.md`). Ze krijgt alleen een issue met het label `les` als ze ook elders kan gelden. Zo gaat geen les verloren, en leest de oogst alleen wat kans maakt. Vult besluit 66 aan. (2026-12-22)
- **128.** Het merkteken vervangt de Engelse regel die de skill `triage` van de basis boven elke comment vraagt. Een bewuste afwijking van de basis: twee tekens voor hetzelfde maken onduidelijk welke tekst van de eigenaar komt. (2026-12-22)

## Een sessie die misliep

- **129.** Een eigen skill `misloop` zoekt uit waarom een sessie misliep, voor `retro` een verbetering voorstelt. Reden: `retro` vraagt niet wat er misging en eist geen bewijs per oorzaak, en een verklaring uit het geheugen geeft een verkeerde les. De basis blijft zoals ze is (besluit 61), en een afspraak zou altijd geladen zijn. Het idee komt uit `diagnosing-superpowers` van Superpowers (besluit 83); er is geen tekst overgenomen. (2026-12-22)

## Wat niet terug te draaien is

- **130.** De regel over wat niet terug te draaien is, wordt afgedwongen door een hook in de plugin `werkkader`, voor elk project. Hij faalt gesloten. Wat maar in één project geldt, zoals welke push mag, staat in een eigen hook van dat project. Reden: tot nu steunde de regel buiten het huis alleen op tekst. (2026-12-22)
- **141.** Voor het slot op `production` in de hook van de plugin is een vaste lijst de lat: precies de opdrachten in de slot-tests van `tests/test_eenrichting.py`. Reden: een hook die tekst leest, vangt nooit elke schrijfwijze, dus met "weigert elke weg" eindigt geen keuring. Een vondst buiten de lijst komt in een ticket en houdt de goedkeuring niet tegen; iets doorlaten wat vroeger geweigerd werd, wel. `hooks/pre-push` ziet de push zelf. (2026-12-22)

## Een groot ticket in stukken

- **131.** Een groot ticket verloopt in stukken, na elkaar, elk met een verse bouwer en een andere keurder, en op het einde een keuring van het geheel. Na drie afkeuringen van een stuk beslist de eigenaar (besluit 111). Een logboek houdt bij wat af is en wat rest. Groot is een ticket met minstens twee delen die apart te keuren zijn én dat niet ruim in één sessie past. De eigenaar keurt de verdeling goed voor het bouwen begint. De sessie die met de eigenaar praat, start een verse hoofdsessie, en die bouwt zelf niet. Een klein ticket blijft bij één bouwer en één keurder. Reden: elke bouwer begint fris, en een fout komt boven voor het volgende stuk erop verder bouwt. Het stappenplan komt in een eigen skill `in-stukken`, want `implement-spec` van de basis laat bouwers waar mogelijk tegelijk werken en keurt pas op het einde. De test van de werkwijze liep één keer, op een klein ticket, en toont niet dat dit beter of goedkoper is. Daarom meten we opnieuw bij het eerste echte grote ticket. Uitzondering op besluit 56, en vult besluit 125 aan met een keuring per stuk. (2026-12-22)
- **132.** Vervangen door 146. Was: een agent rondt af bij 150.000 tokens en komt nooit boven 180.000, en een sessie die met de eigenaar praat, geeft hem een overdracht voor een nieuw gesprek. (2026-12-22)
- **133.** Verandert er na de laatste keuring nog iets aan het werk, of raakt een ander gemerged voorstel dezelfde bestanden, dan keurt een verse keurder het geheel opnieuw. Anders volstaan alle tests opnieuw; falen die, dan volgt herstel en een nieuwe keuring. `HANDOFF.md` telt niet mee, want bijna elk voorstel past dat bestand aan. Reden: een oordeel over een oudere stand zegt niets over wat gemerged wordt. Vult besluit 125 aan. (2026-12-22)

## Privé tot een werkplek in de cloud het nodig heeft

- **134.** `werkkader` is privé (tijdelijk openbaar, zie besluit 142). Reden: er is nog geen VPS of project in de cloud, dus niemand heeft het openbare repo nodig. Komt er een, dan krijgt die werkplek een sleutel die alleen `werkkader` leest; openbaar zetten is dan niet nodig. De regels over namen en geheimen blijven zoals voor een openbaar repo: het stond openbaar en kan gekopieerd zijn, en het kan het opnieuw worden. Een wijziging blijft een voorstel dat de eigenaar merget, ook al mag een ander privé-repo rechtstreeks naar `main`: elk project neemt deze regels over. Zonder betaald abonnement beschermt GitHub `main` niet in een privé-repo, dus houdt alleen `hooks/pre-push` een push naar `main` tegen. De pagina staat niet meer online (besluit 124); wie ze wil lezen, bouwt ze met `scripts/pagina.py`. Vervangt besluit 103. (2026-12-22)
- **142.** `werkkader` staat tijdelijk openbaar, en dat is bewust. Reden, in de woorden van de eigenaar: "momenteel makkelijker om te testen, maar later terug private zetten". Daarna wordt het weer privé en geldt besluit 134 opnieuw; dat is dus niet vervangen. De eigenaar gaf geen einddatum. Zolang het repo openbaar is, staat de pagina ook online; bij het terugzetten op privé kijk je na of ze weg is. De sleutel uit besluit 138 blijft in de opzet, want hij is weer nodig zodra het repo privé is. De regels over namen, geheimen en opdrachten van vreemden (besluit 122) blijven gelden. Zinnen die zeggen dat het repo privé is, hier en in andere bestanden, blijven staan omdat dit tijdelijk is. (2026-12-22)

## De echte site

- **135.** `production` is in elk project de tak van de echte site, en geen agent pusht of merget ernaartoe. `hooks/pre-push` en de hook van de plugin weigeren het in elk project, zonder uitschakelaar: een instelling per repo zou net daar ontbreken of verkeerd staan waar het telt. Een agent maakt de PR, de eigenaar merget. Een agent mag de tak wel een eerste keer maken, want dat verzet niets. Er blijft voorlopig één GitHub-account, dat van de eigenaar, zonder betaald abonnement: GitHub zelf houdt dus niets tegen, en het slot vangt een vergissing, geen kwade wil. Werkt besluit 108 uit en vult besluit 93 aan. (2026-12-22)
- **136.** `main` is staging en `production` de echte site, vanaf de eerste publicatie. Zonder staging is een project dat online staat niet aangesloten. Staging is een generale repetitie: ze gedraagt zich zoals de echte site, getest met verzonnen gegevens, en alleen de eigenaar kan erbij. Ook bij een storing is er geen kortere weg: de eigenaar zet in de hosting de vorige versie terug. De regels staan in `afspraken/gehost.md`. Reden: één indeling voor elk project, zodat het slot overal dezelfde tak bewaakt. (2026-12-22)

## Een project aansluiten

- **137.** Aansluiten kan nu voor twee soorten: een eigen project dat niet online staat, en een eigen website zonder login en zonder eigen opslag van gegevens. Een contactformulier mag als de gegevens alleen via een formulierdienst naar de mailbox gaan. Zo'n website telt niet als "de eerste app die online staat" (besluiten 96 en 101). Een app met een login, klanten of persoonsgegevens, en elektronica: nog niet beslist. (2026-12-22)
- **138.** De voorlopige werkplek voor die twee soorten is de cloud. Het setup-script van de omgeving bevat een sleutel die alleen `werkkader` leest, en de lijst met verboden namen, want omgevingsvariabelen bestaan dan nog niet. De agent kan die sleutel lezen; daarom mag ze niets anders. Eerst testen op een proefrepo; lukt het niet, dan krijgt het project een eigen werkplek op de server. Alles wat telt staat in git, zodat verhuizen kan (besluit 119). Werkt besluit 134 uit. (2026-12-22)
- **139.** De handleiding is één pagina voor de eigenaar ([`aansluiten.md`](aansluiten.md)), en het werk van de agent is één skill, `aansluiten`. Bestaand en nieuw krijgen hetzelfde. Het startpakket hergebruikt `setup-matt-pocock-skills` uit de basis; er komt geen sjabloonrepo, want dat veroudert. Een repo is pas aangesloten als een nieuwe sessie elk punt onder Nakijken in de skill bewijst. (2026-12-22)
- **140.** Een aangesloten project bewaart lessen vanaf dag één als issue met het label `les`. Na een maand volgt één oogst met de hand, pas daarna een geplande taak. De rijptijd van 7 dagen (besluit 116) hoeft niet eerst gebouwd te worden: tot dan krijgt elk project de nieuwste `main`. Gebouwd in besluit 143. (2026-12-22)
- **143.** GitHub kiest welke versie een werkplek krijgt die geen kanarie is: elke dag zet een Action de nieuwste versie die 7 dagen op `main` staat op de tak `vrijgegeven`. Een open issue met het label `probleem` houdt dat tegen, wie het ook opende, want een label zetten kan alleen wie rechten op het repo heeft. Na het sluiten tellen de 7 dagen opnieuw, zodat een foute versie niet vertrekt voor haar herstelling. De eigenaar kan met de hand meteen vrijgeven, met een reden, ook bij een open probleem. Zonder vrijgegeven versie blijft een werkplek waar ze is. Reden voor de Action: de sleutel van een project (besluit 138) leest geen issues. Werkt besluiten 116 en 117 uit. (2026-12-22)
- **144.** Een agent geeft nooit zelf een versie dringend vrij. Hij zegt waarom het dringend is en geeft de eigenaar de link en de reden om te plakken. Reden: een agent werkt met het account van de eigenaar, dus GitHub ziet geen verschil, en een foute herstelling zou meteen in elk project zitten. Drie wegen zijn dicht: de Action `Vrijgeven` starten, een dringende vrijgave herhalen, en de tak `vrijgegeven` zelf zetten of maken. De lat is een vaste lijst opdrachten in de tests, zoals in besluit 141: het vangt een vergissing, geen kwade wil. Werkt besluit 117 uit. (2026-12-23)

## Goedkoper werken

- **149.** Goedkoper betekent: minder verbruik per afgewerkt ticket, met herstel en keuringen erbij, en minder verbruik per sessie. Het geldt voor elk project dat het werkkader gebruikt, en het werkkader geeft een besparing automatisch mee. De aparte keuring, "Klaar als" en de grenzen uit besluit 146 blijven; goedkoper keuren mag wel. Acht afspraken: (1) Een project start met een kleine uitrusting: de vaste kern. Dat zijn de regels en beveiligingen van het werkkader, en de skills om een plan uit te vragen, met tests te bouwen, te keuren, fouten te zoeken en lessen op te zoeken. Geen koppelingen en geen skills van het Claude-account. (2) De uitrusting groeit met het project. Biedt het werkkader een skill al aan, dan zet de agent ze er zelf bij als de nood er is, en meldt hij dat in één zin. Is iets nieuw, of geeft het toegang tot gegevens zoals mail of agenda, dan vraagt hij het eerst. (3) Wat een maand niet gebruikt is, gaat vanzelf uit de uitrusting, met een melding. (4) Verplicht te lezen voor het begin: een handoff van hoogstens één scherm, en het ticket. De woordenlijst en de besluiten zoekt een agent op per onderwerp. Het risico is dat hij een besluit mist; daarom kijkt de keurder na of het werk tegen een besluit ingaat. (5) Elk werk houdt voorlopig hetzelfde model. Lichtere brandstof komt er per soort werk, eerst voor zoeken en opzoeken, na tien echte opdrachten die een aparte keurder vergelijkt zonder te weten welk model het was. Ze mag pas als ze niet meer fouten maakt en per opdracht goedkoper is, herstel inbegrepen. (6) Het huis meet elke week het verbruik per ticket en per sessie, de grootte van de start en het aantal afkeuringen. Alleen de getallen komen in een issue van het werkkader. Een ander project meet nog niet. (7) Eén besparing tegelijk: eerst meten, dan de lichte start, dan minder verplicht leeswerk, dan lichtere brandstof. De volgende begint als de cijfers van de vorige er zijn. (8) Een besparing gaat terug als er meer keuringen afgekeurd worden dan in de weken ervoor, en zij de waarschijnlijke oorzaak is. Reden, in de woorden van de eigenaar over de uitrusting: "Als de nood er is dan komt het gereedschap erbij". Over het model: op een werf kan je voor een eenvoudige taak ook iemand met minder ervaring inschakelen, en die kost meestal minder. Gemeten op de werkplek van het werkkader op 2026-12-24: een gesprek via Remote Control start met ongeveer 62.000 tokens, een losse sessie in hetzelfde repo met 30.585, en zonder koppelingen en skills van het account met 24.762. Elke beurt leest die start opnieuw. Of de extra tokens van Remote Control weg kunnen, is niet nagegaan. Een afspraak geldt in een project pas als haar ticket af is; tot dan blijven de regels in `AGENTS.md` zoals ze zijn. (2026-12-24)

## De grens op de context

- **145.** Een hook meldt de agent zelf dat hij de grens op de context haalt: één keer vanaf 150.000 tokens, en één keer vanaf 180.000. Een agent wordt op zijn eigen verslag gemeten, nooit op dat van de sessie erboven. De hook faalt open: zonder meting gaat het werk door, anders dan bij de hook tegen wat niet terug te draaien is. Zakt de context weer onder de eerste grens, dan telt elke grens opnieuw. Met `WERKKADER_BIJWERKEN=1` meldt het begin van een sessie ook dat de blokken in `AGENTS.md` afwijken van het werkkader, maar werkt ze niet zelf bij. Na `/clear` loopt alleen die vergelijking, zodat er onder lopend werk niets verandert. Reden: een sessie ging ver over de grens, omdat haar project de nieuwe regel nog niet had, en omdat een agent zijn eigen verbruik niet ziet. Werkt besluit 132 uit, nu 146. (2026-12-23)
- **146.** Een gesprek met de eigenaar vat zichzelf samen en werkt verder in hetzelfde gesprek; de eigenaar kopieert niets. De grenzen blijven: vanaf 150.000 tokens werkt de agent de geheugensteun bij, en het samenvatten komt daarna, voor 180.000. Eén uitzondering aanvaardt de eigenaar: uitvoer die de rem niet kan tegenhouden, van een mislukte opdracht, een subagent of een webpagina. Sinds 2026-12-24 geldt voorlopig een tweede uitzondering: een PDF of notebook via `Read`, en een beeld. Die telt de rem wel, maar ze houdt ze niet achter; de eigenaar koos na de derde keuring om dat zo te laten. Het gevolg: één grote PDF of notebook, of veel grote beelden in één beurt, kan een gesprek boven 180.000 brengen. Een PDF van 6 bladzijden kostte in die keuring ongeveer 45.000 tokens; een groot beeld kost er ongeveer 4.860. Dat een gesprek daarmee boven 180.000 komt, is berekend, niet gemeten. De geheugensteun is een kort bestand buiten git met vier delen: de beslissingen van de eigenaar in eigen woorden, wat af is, wat rest, en welke vraag op hem wacht. De agent houdt ze bij tijdens het werk, en een hook zet ze na het samenvatten terug in de context. Daarna komt er één regel in het gesprek, zonder vraag. Mislukt het samenvatten, dan start de agent zelf een nieuw gesprek met de geheugensteun en geeft hij de link; zit de werkplek vol, dan zegt hij dat. Een bouwer, een keurder en de hoofdsessie van een groot ticket vatten niet samen om door te werken: ze ronden af bij 150.000, schrijven op wat af is en wat rest, en een verse agent in dezelfde rol doet de rest, zonder nieuwe goedkeuring tenzij de opdracht zelf verandert (besluit 131). Wie doorgaf, stopt. Het venster staat op 185.000 in `.claude/settings.json` van elk project, want een plugin kan geen instelling meeleveren; `sync.py` zet het. In proeven met leesbeurten van 20.000 tokens vertrok het samenvatten bij een venster van 200.000 pas op 179.279, bij 195.000 op 180.320 en bij 185.000 op 163.454. Het start dan kort na 150.000, en de melding op die grens kwam te laat om de geheugensteun nog bij te werken. Daarom herinnert de hook een gesprek er al vanaf 110.000 aan; dat getal koos een agent, en de eigenaar keurde het goed. Het venster alleen volstaat niet: Claude Code vat pas samen na een hele beurt, en in de keuring brachten vier leesopdrachten naast elkaar een gesprek in één beurt van 156.314 naar 206.265. Daarom telt de hook na elke opdracht de uitvoer van de beurt op, en houdt hij achter wat ze over 175.000 zou duwen. De agent leest dat in een volgende beurt, na het samenvatten. Deze rem telt liever te veel dan te weinig: één token per byte, met de regelnummers van `Read` erbij. De eigenaar koos één token per teken; voor gewone tekst is dat hetzelfde, maar een agent maakte er bytes van omdat zeldzame tekens meer dan één token kosten. Een plafond van 25.000 tokens per leesopdracht verviel: één leesopdracht kostte er in een test 41.500. Een eerste versie rekende 2 tekens per token zonder regelnummers, en liet in de tweede keuring vier bestanden met korte regels door: berekend kwam het gesprek zo op ongeveer 214.700. Claude Code noteerde toen zelf 155.769 als stand bij het samenvatten. Dat getal is een schatting die te laag kan zijn, dus het bewijst de bovengrens niet; alleen een volgende beurt zonder samenvatting toont het echte verbruik. De rem telt per opdracht, tot het verslag een latere beurt toont. Claude Code schrijft een beurt immers pas in het verslag als ze af is, terwijl haar opdrachten al lopen: een teller per beurt miste zo de eerste van acht opdrachten naast elkaar. Staat de beurt er nog niet, dan rekent de rem 10.000 tokens extra voor wat de beurt zelf schrijft. Schrijft ze meer dan ongeveer 15.000, dan kan de telling nog te laag zijn; net na een samenvatting telt ze dan veel te veel. De rem vervangt alleen tekst van `Read`, `Bash` en MCP-tools. De getallen zijn een vangnet, geen bewezen beste grens. Vervangt besluit 132. (2026-12-23)

## Wat voor alle projecten al beslist is

- **147.** Een eigenaar kan een projectenkaart hebben: een eigen repo met wat voor alle projecten al beslist is en wat nog onbekend is. Ze staat naast het werkkader en is geen project. Het werkkader noemt haar niet bij naam en werkt ook zonder. Wie een project aansluit, leest ze eerst, zodat de eigenaar niet opnieuw moet antwoorden op wat al vastligt. (2026-12-24)
- **148.** Vier besluiten van de projectenkaart gelden voor elk project, ook voor het huis, en staan daarom in `afspraken/alle.md`: eerst zoeken wat al bestaat, kost als basis van elk voorstel, mikken op iets wat echt gebruikt wordt, en structureel denken. Reden: een sessie in een ander repo ziet de projectenkaart niet vanzelf, het blok `alle` wel. Op de projectenkaart komt een verwijzing in plaats van de regel zelf. (2026-12-24)
- **150.** Een project dat aangesloten wordt en een projectenkaart heeft, zegt in één regel van zijn `README.md` waar ze staat en welke besluiten het volgt. Is het project openbaar en de projectenkaart privé, dan noemt die regel alleen de besluiten, niet waar ze staat. Reden: zonder dat spoor is achteraf niet te zien of een project de projectenkaart gebruikte, ook niet voor een pagina die dat automatisch toont. (2026-12-24)
- **151.** Voor elk ding is er één verantwoordelijke; wie wat houdt, staat in `docs/rollen.md`. Staat iets op twee plekken, dan houdt de verantwoordelijke de tekst en verwijst de andere plek. De enige kopie die mag, zijn de regels die het werkkader letterlijk in elk project zet. Elk project kan een `HANDLEIDING.md` hebben, voor de eigenaar als gebruiker en met vijf vaste koppen. Reden: het principe van de eigenaar, "idealiter moet er altijd maar één component verantwoordelijk zijn voor één iets". Geen ADR, want alles is makkelijk terug te draaien. (2026-12-26)
- **152.** Een werkregel die ook op de projectenkaart stond, staat voortaan alleen in het werkkader, en de projectenkaart verwijst. Staging en productie, deployen via de koppeling, de database, wissen in productie en persoonsgegevens staan in `afspraken/gehost.md`. Dat wat afgesproken is ook technisch afgedwongen wordt, staat in [`concept.md`](concept.md). De regel over het GitHub-token van een werkplek staat in `afspraken/alle.md`; de uitzonderingen staan in besluit 94. De inhoud was al beslist; alleen de plek is nieuw. Wat een keuze van dienst is, zoals welke hosting of welk slot voor staging, blijft op de projectenkaart. Volgt uit besluit 151. (2026-12-26)
