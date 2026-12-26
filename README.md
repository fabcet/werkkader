# werkkader

De gedeelde laag onder elk project: afspraken, best practices, skills en scripts. Een tweede brein dat leert van elk project en zichzelf verbetert.

Waarom en hoe: [`docs/concept.md`](docs/concept.md). De metafoor van de metser: [`docs/metafoor.md`](docs/metafoor.md). Wat beslist is, met de reden: [`docs/besluiten.md`](docs/besluiten.md). Wie waarvoor verantwoordelijk is: [`docs/rollen.md`](docs/rollen.md). De woorden: [`GLOSSARY.md`](GLOSSARY.md).

## Principes

1. **Niet van nul.** Elk project start met het werkkader als methode.
2. **Elk project leert iets.** Wat een project nieuw leert, gaat terug naar het werkkader: een skill, een principe, een valkuil.
3. **Community als basis, eigen laag erbovenop.** De basis zijn de skills van Matt Pocock, vastgezet op één versie. De eigen laag vult aan of overschrijft bewust, telkens met een reden.
4. **Overal hetzelfde gedrag.** Dezelfde regels, dezelfde skills en dezelfde stijl, op elke werkplek.
5. **Eén keer aanpassen.** Een regel of skill staat op één plek. Elk project neemt ze over, zonder kopiëren.
6. **Veilig voor klanten.** Een project dat online staat krijgt strengere regels, en die vallen niet ongemerkt weg.
7. **Bouwen op wat bestaat.** Het formaat van een plugin en de skills van de community, niets zelf uitvinden wat al bestaat.
8. **Pas waterdicht als het getest is.** Een besluit is een aanname tot een test het bevestigt.
9. **Vertrouwen wordt verdiend.** Wie bouwt, keurt zijn eigen werk niet.

Geen namen en geen geheimen in deze repo: ze is nu privé, maar stond openbaar en kan het opnieuw worden (besluit 134).

## Mappen

- `afspraken/`: harde regels, als blok in de `AGENTS.md` van elke repo. Altijd geladen, dus kort. `alle.md` voor elk project, `gehost.md` voor elk project dat online staat.
- `best-practices/`: de lessen, één bestand per onderwerp, met bron en datum "laatst bevestigd". De skill `best-practices` wijst per onderwerp het bestand aan: een nieuw bestand krijgt daar een regel.
- `skills/`: procedures, in gewone woorden, zonder tools die maar één agent kent.
- `scripts/`: wat de afspraken technisch afdwingt, en de leerlus.
- `hooks/`: de git-hooks voor elke repo (zie Hooks bij elke commit en push), en de hooks van de plugin: `hooks.json`, met `eenrichting` (zie Hook tegen wat niet terug te draaien is), `contextgrens` (zie Een groot ticket in stukken) en het bijwerken (zie Werkplek).
- `docs/`: het concept, de metafoor, de besluiten, de rollen en de uitleg om een project aan te sluiten, met de platen in `docs/platen/`.
- `docs/adr/`: beslissingen die moeilijk terug te draaien zijn.

## Catalogus

Deze repo is een catalogus van plugins (`.claude-plugin/marketplace.json`) met de plugin `werkkader` zelf, de basis `mattpocock-skills` en `caveman`. De laatste twee zijn elk vastgezet op één commit; een nieuwe versie is een voorstel.

```sh
claude plugin marketplace add fabcet/werkkader
claude plugin install werkkader@werkkader
claude plugin install mattpocock-skills@werkkader
claude plugin install caveman@werkkader
```

`caveman` staat standaard aan, om tokens te besparen: een hook geeft de skill mee aan het begin van elke sessie. "stop caveman" of "normal mode" zet hem uit voor die sessie. De catalogus neemt alleen de skill `caveman` over. De volledige plugin brengt veel meer skills mee, en hooks die zonder `node` niets doen.

De plugin `werkkader` heeft bewust geen `version` in `plugin.json`: dan is elke commit een versie. Met een vast nummer slaat `claude plugin update` nieuwe commits over.

## Een project aansluiten

De eigenaar volgt [`docs/aansluiten.md`](docs/aansluiten.md), de agent de skill `aansluiten`. Getest met twee repo's die niet online staan, nog niet met een website.

`scripts/cloud-start.sh` zet een werkplek in de cloud klaar: de git-hooks, `uv`, gitleaks en de plugins. Het setup-script uit `docs/aansluiten.md` haalt eerst de clone op en start het. De catalogus is die clone zelf, zodat er maar één login nodig is. De laatste regel van `/tmp/werkkader-setup.log` zegt of alles er staat, of wat er mist.

## Blokken in een repo

`scripts/sync.py` schrijft de afspraken als blokken in de `AGENTS.md` van een repo, zet `@AGENTS.md` bovenaan de `CLAUDE.md`, en zet `autoCompactWindow` in `.claude/settings.json`: daarmee vat een gesprek zichzelf op tijd samen. Andere instellingen blijven staan. Zie `docs/adr/0001-blokken-in-agents-md.md`.

```sh
uv run --no-project --python 3.12 python scripts/sync.py <repo>          # schrijft de blokken, zet @AGENTS.md bovenaan CLAUDE.md
uv run --no-project --python 3.12 python scripts/sync.py --check <repo>  # meldt een verschil, schrijft niets
```

Een repo kiest zijn blokken met de markers:

```
<!-- werkkader:begin alle -->
<!-- werkkader:end alle -->
```

## Hooks bij elke commit en push

`hooks/` draait rechtstreeks uit het werkkader, niet als kopie per repo. Een werkplek zet ze één keer voor elke repo:

```sh
git config --global core.hooksPath <werkkader>/hooks
```

- `pre-commit`: weigert geheimen (gitleaks) en verboden woorden in wat toegevoegd wordt, en waarschuwt als de blokken in `AGENTS.md` verouderd zijn. Die waarschuwing houdt de commit niet tegen.
- `commit-msg`: weigert verboden woorden in het commitbericht.
- `pre-push`: weigert een push naar `main`. In een privé-repo mag die wel: zet daar `git config werkkader.pushNaarMain true`. Hij weigert ook elke push naar `production` en `vrijgegeven`, in elke repo en zonder uitschakelaar.

Een verboden woord wordt geweigerd als los woord, en toegelaten binnen een id (`person.<naam>`). Voorbeelden: `tests/woordcontrole-voorbeelden.json`. De uitvoer noemt het woord nooit.

De lijsten staan buiten git, per werkplek, in `~/.config/werkkader/woorden` (of `$WERKKADER_WOORDEN`), één woord per regel:

- `alle`: verplicht, geldt in elke repo. Ontbreekt de lijst, dan lukt geen commit.
- `<repo>`: optioneel, geldt alleen in de repo met die naam (uit de url van `origin`). Zo weigert `werkkader` meer dan een ander project.

## Hook tegen wat niet terug te draaien is

De plugin `werkkader` kijkt elke opdracht van een agent na voor ze loopt (`hooks/eenrichting.py`). Hij weigert, en de eigenaar voert het zelf uit:

- op GitHub: verwijderen, publiceren, mergen, en geheimen zetten of tonen;
- een push die geschiedenis overschrijft of een tak wist;
- een push naar `production`, een merge via de API of een koppeling, en een push die de git-hooks overslaat (zie Slot op `production`);
- een versie van het werkkader dringend vrijgeven, of de tak `vrijgegeven` zetten of maken (zie Rijptijd);
- een tak maken met `gh api .../git/refs --input <bestand>`, welke tak ook: de hook ziet niet wat er in het bestand staat. Met `-f ref=refs/heads/<tak> -f sha=<commit>` mag een gewone tak wel;
- `rm` buiten de map van de sessie en `/tmp`;
- een gesprek archiveren, behalve het gesprek waaruit dit gesprek gestart is en dat alles overdroeg (zie hieronder);
- verwijderen via een koppeling, en versturen of wijzigen via Gmail, Google Agenda, n8n of Canva;
- een comment zonder het merkteken, ook via een review of `gh api`;
- een agent met de naam `verifier` die iets wijzigt.

Een nieuw gesprek archiveert het gesprek dat het volledig overneemt (besluit 153). Wie een gesprek start met `create_session` en een opdracht, zet er één van twee vaste regels in: volledige overdracht of niet. Zonder die keuze weigert de hook en toont hij de voorwaarden. `archive_session` mag daarna alleen als dit allemaal in het verslag van het nieuwe gesprek staat: `get_session` zegt dat het uit dat gesprek gestart is, de eerste opdracht verklaart de volledige overdracht, en het oude gesprek ligt stil en wacht niet op de eigenaar. Een subagent mag het nooit. De hook controleert niet zelf of alles bewaard is: dat verklaart het oude gesprek. De werkwijze staat in de skill `in-stukken`, ook hoe je een gearchiveerd gesprek terughaalt: dat vraagt een extra opdracht op de werkplek.

Bij twijfel weigert hij: ook zonder Python, bij een fout in de controle of als het bestand ontbreekt. Hij leest alleen de tekst van een opdracht: hij vangt een vergissing, geen kwade wil.

Wat maar in één project geldt, komt in een eigen hook van dat project. De strengste beslissing telt. Een vaste afspraak: zet een verifier zijn oordeel met een script, dan heet dat `oordeel.sh <nummer> <oordeel>` en leest het de tekst op stdin. De hook leest die tekst dan niet als opdracht. Een vals positief los je op in `hooks/eenrichting.py`, met een test erbij.

Een agent voert een opdracht in de shell niet alleen met `Bash` uit, maar ook met `Monitor` en `PowerShell`. Zet ze alle drie in de `matcher` van de eigen hook, `Bash|Monitor|PowerShell`, en laat het script ze alle drie nakijken: de opdracht staat telkens in `tool_input.command`. `Monitor` op een WebSocket heeft geen `command` en mag door.

## Slot op `production`

In een project dat online staat, is `production` de tak van de echte site. Alleen de eigenaar zet er iets op, met een merge op GitHub (besluit 135). Twee hooks houden de agent tegen, in elk project en zonder uitschakelaar:

- `hooks/pre-push` ziet waar een push echt heen gaat, ook als de opdracht de tak niet noemt. Hij werkt alleen als `core.hooksPath` gezet is.
- De hook van de plugin leest de opdracht en de aanroep van een koppeling: een push naar `production`, een merge, een bestand dat rechtstreeks op `production` komt, een push met `--no-verify`, een andere `core.hooksPath` voor die ene push, en `git config` dat `core.hooksPath` wist, leegmaakt of op een map in het project zelf zet. Ook een workflow starten op `production`, of de tak bijwerken met `merge-upstream`, weigert hij.

Voor de hook van de plugin is een vaste lijst de lat: precies de opdrachten in de slot-tests van `tests/test_eenrichting.py` (besluit 141). Een hook die tekst leest, vangt nooit elke schrijfwijze. Een vondst buiten die lijst komt in een ticket en houdt een goedkeuring niet tegen: `hooks/pre-push` ziet de push zelf nog.

Wat wel mag: een PR naar `production` maken, en de tak een eerste keer maken op GitHub (`gh api repos/<eigenaar>/<repo>/git/refs`). GitHub weigert dat als de tak al bestaat, dus het verzet nooit iets.

Dit vangt een vergissing. GitHub zelf houdt niets tegen: de agent werkt met het account van de eigenaar, en in een privé-repo vraagt een beschermde tak een betaald abonnement.

## Werkplek

`scripts/werkplek-start.sh` start een werkplek: het installeert de plugins die ontbreken, zet `core.hooksPath` en start Remote Control vanuit het repo. Zonder `~/.werkplek-klaar` of zonder `.git` in het repo meldt het `werkplek: setup niet klaar` en wacht het.

- `WERKPLEK_REPO`: het repo (standaard de clone waar het script staat).
- `WERKPLEK_NAAM`: de naam in de app (standaard de mapnaam van het repo).
- `WERKPLEK_CAPACITEIT`: hoeveel sessies tegelijk (standaard 4).

Met `WERKKADER_BIJWERKEN=1` werkt de plugin bij aan het begin van elke sessie (`scripts/bijwerken.sh`): de worktree naar de laatste `origin/main` (alleen fast-forward), dan de clone van werkkader, en als laatste de catalogus en de plugins. Heeft de sessie eigen commits, dan blijft de worktree staan en werkt de hook alleen de rest bij. Een nieuwe versie van een plugin geldt vanaf de volgende sessie. Mislukt een stap, dan geeft de hook één regel, slaat hij de volgende stappen over en gaat de sessie door.

Op het einde, ook na een mislukte stap, vergelijkt de hook de blokken in `AGENTS.md` van het project met het werkkader (besluit 145): met de clone als die er is, anders met de plugin. Wijkt een blok af, dan zegt één regel dat, met de opdracht om het bij te werken. Het blok kan ook nieuwer zijn dan het werkkader op die werkplek (zie Rijptijd): kijk dat eerst na. Ontbreekt het venster voor het samenvatten in `.claude/settings.json`, dan vraagt een aparte regel de agent om het zelf te zetten. De hook wijzigt zelf niets, en zwijgt als hij niet kan vergelijken, zoals zonder `uv`. Na `/clear` loopt alleen deze vergelijking: de worktree, de clone en de plugins blijven dan zoals ze zijn. Een nieuwe regel die nog niet op de werkplek staat, meldt ze dus pas na de start van een volgende sessie.

De clone van werkkader is de map boven `core.hooksPath`: daaruit draaien de git-hooks. Staat ze op `main`, dan zet de hook ze op de laatste `origin/main` (de kanarie) of op `origin/vrijgegeven` (elke andere werkplek, zie Rijptijd), alleen fast-forward en nooit met een reset, stash of force. Bestanden buiten git blijven staan. Staat ze op een andere branch, heeft ze eigen commits terwijl die tak verder staat, of mislukt het ophalen of bijwerken, dan blijft ze zoals ze was. De ene regel noemt dan de reden en de commit van de clone. Zonder `core.hooksPath`, of als die niet naar een clone van werkkader wijst, slaat de kanarie deze stap stil over. Een andere werkplek laat dan ook de plugins staan, met één regel.

## Rijptijd

De kanarie krijgt elke nieuwe `main` meteen, elke andere werkplek pas de vrijgegeven versie (besluiten 116, 117 en 143). De Action `Vrijgeven` (`scripts/vrijgeven.py`) zet elke dag de nieuwste versie die 7 dagen op `main` staat op de tak `vrijgegeven`. Die tak gaat alleen vooruit. Een werkplek die geen kanarie is, zet haar clone op die tak en gebruikt de clone als catalogus, zodat de plugins dezelfde versie hebben. Is er nog geen vrijgegeven versie, dan blijft ze waar ze is, met één regel. Alleen een eerste installatie begint dan met de nieuwste `main`; in de cloud zegt de log dat.

- **Kanarie:** `git config --global werkkader.kanarie true`, één keer op die werkplek. Zonder instelling is een werkplek geen kanarie. De werkplek van het werkkader zelf, waar de sessie in de clone werkt, volgt vanzelf `main`.
- **Een probleem:** een open issue in dit repo met het label `probleem` houdt nieuwe versies tegen voor elke werkplek behalve de kanarie, wie het ook opende. Na het sluiten tellen de 7 dagen opnieuw. Een versie die al vrijgegeven was voor het probleem gemeld werd, bereikt nog werkplekken die daarna starten. Alleen een nieuwere versie vervangt ze, bijvoorbeeld een dringende herstelling.
- **Een dringende herstelling:** de eigenaar opent op GitHub [Actions, Vrijgeven](https://github.com/fabcet/werkkader/actions/workflows/vrijgeven.yml), kiest **Run workflow**, laat de tak op `main` staan en vult een reden in, zonder namen. De nieuwste `main` komt dan meteen vrij, ook met een open probleem. De reden blijft staan in een tag: `git tag -n99 -l 'dringend/*'`. Mislukte ze, start ze dan opnieuw met **Run workflow**: **Re-run** geeft niets vrij.
- **Een agent geeft nooit zelf dringend vrij** (besluit 144). Hij zegt waarom het dringend is en geeft de eigenaar de link en de reden om te plakken. De hook van de plugin weigert het starten van de Action, `hooks/pre-push` een push naar `vrijgegeven`, en de Action zelf een herhaling. Zoals bij het slot op `production` zijn de opdrachten in de tests de lat, en vangt dit een vergissing, geen kwade wil.

Kan de Action de issues niet lezen of de tak niet zetten, dan faalt ze en komt er niets vrij. Is het repo openbaar en 60 dagen zonder activiteit, dan zet GitHub de geplande taak uit. Er komt dan niets meer vrij, tot de eigenaar ze op de pagina van de Action weer aanzet.

## Leerlus

Een kandidaat-les is een issue met het label `les` in het eigen project. De skill `oogst` keurt ze en maakt er een voorstel van, met twee scripts:

```sh
uv run --no-project --python 3.12 python scripts/oogst.py lijst <project>   # elke week, in een project zonder klanten
uv run --no-project --python 3.12 python scripts/maandronde.py lijst        # elke maand, op de werkplek van het werkkader
```

- Met `voorstel` in plaats van `lijst` bundelt het script de gekeurde lessen op een nieuwe tak. Het pusht nooit naar `main` en nooit over een bestaande tak. De woordcontrole gaat eerst over de tekst, ook met de eigen lijst van het project: zonder lijst geen voorstel. Een les met een link, een repo of een ticketnummer weigert het.
- Een project oogst pas na `git config werkkader.oogst "<project in gewone woorden>"`. Een project met klanten zet dat nooit.
- Alleen issues van de eigenaar van het repo tellen.
- De maandronde leest de projecten met klanten uit `~/.config/werkkader/klantprojecten` (of `$WERKKADER_KLANTPROJECTEN`), buiten git, met per regel `eigenaar/repo = een praktijk`. Zonder bestand zijn er geen.
- De maandronde stelt een nieuwe versie van de basis voor na de rijptijd, zet een best practice die een maand niet bevestigd is in "Herbekijken" met een nieuwe datum, en meldt een skill die een tool noemt die maar één agent kent.

De maandronde loopt als geplande taak op de werkplek van het werkkader, op de tweede dag van elke maand. De geplande taak van een oogst hoort in het project zelf.

## Een groot ticket in stukken

De skill `in-stukken` beschrijft de stappen (besluiten 131, 133 en 146). Ze steunt op twee scripts, die ook los bruikbaar zijn:

```sh
uv run --no-project --python 3.12 python scripts/context.py meten zelf      # hoe vol zit deze sessie of agent: OK, AFRONDEN of TE-VOL
uv run --no-project --python 3.12 python scripts/context.py wachten <id>    # wacht tot een agent klaar is, de grens haalt of stilvalt
uv run --no-project --python 3.12 python scripts/github.py issue comment <nummer> --tekst <bestand>
```

- `context.py` leest het verslag van Claude Code. De vorm daarvan ligt niet officieel vast (`skills/misloop/claude-code.md`): valt er niets te meten, dan zegt het dat, met exitcode 2.
- De hook `contextgrens` van de plugin (`hooks/contextgrens.sh`, besluit 145) meet na elke beurt met opdrachten en meldt de agent zelf de grens: één keer `AFRONDEN` vanaf 150.000 tokens en één keer `TE-VOL` vanaf 180.000. Een gesprek krijgt al vanaf 110.000 één keer `BIJWERKEN`: werk de geheugensteun bij. Een agent wordt op zijn eigen verslag gemeten, en alleen de laatste beurt telt. Claude Code schrijft het verslag met vertraging: de hook wacht hoogstens 3 seconden tot die beurt erin staat. Zakt de context weer onder de eerste grens, zoals na een samenvatting, dan meldt hij elke grens opnieuw. Kan de hook niet meten, dan zwijgt hij en gaat het werk door. Wat al gemeld is, staat als leeg bestand `werkkader-context-*` in de tijdelijke map.
- Dezelfde hook is ook een rem (`context.py begrenzen`, besluit 146). Claude Code vat pas samen na een hele beurt, dus kunnen enkele grote opdrachten naast elkaar een gesprek of agent in één beurt voorbij 180.000 brengen. De rem telt na elke opdracht de uitvoer van de beurt op, geschat op 1 token per byte (voor gewone tekst: per teken) met de regelnummers van `Read` erbij, en vervangt wat ze over 175.000 zou duwen door een korte uitleg. De uitleg zegt hoe de agent ze later leest: alleen, en als dat niet past in delen, met een aantal regels of bytes dat er wel door kan. Van `Bash` en MCP-tools staat de volledige uitvoer in `werkkader-uitvoer-*` in de tijdelijke map, alleen leesbaar voor de eigen gebruiker en nooit vanzelf gewist. Uitvoer tot 4.000 tekens komt altijd door als er in de beurt nog niets anders door kwam, uitvoer tot 500 tekens altijd. Uitvoer van een mislukte opdracht en van andere tools kan de rem niet vervangen. Een PDF of notebook via `Read` en een beeld laat ze voorlopig ook door, op beslissing van de eigenaar. Ze telt ze wel, een beeld vast als 5.000 tokens (een groot beeld via `Read` kostte er in een meting ongeveer 4.860). Eén grote PDF of notebook, of veel grote beelden in één beurt, kan een gesprek dus boven 180.000 brengen (een PDF van 6 bladzijden kostte ongeveer 45.000 tokens; boven 180.000 is berekend, niet gemeten). Claude Code schrijft een beurt pas in het verslag als ze af is, terwijl haar opdrachten al lopen. Daarom telt de rem per opdracht, tot het verslag een latere beurt toont. Staat de beurt er na 3 seconden nog niet in, dan telt ze 10.000 tokens extra voor wat de beurt zelf schrijft. Bekende grenzen: schrijft een beurt met veel opdrachten zelf meer dan ongeveer 15.000 tokens, zoals een heel groot `Write` naast leesopdrachten, dan kan de telling te laag zijn. Loopt het verslag achter net na een samenvatting, dan telt ze de stand van ervoor en houdt ze te veel achter; de agent leest dat dan een beurt later. Ook de rem laat alles door als hij niet kan meten.
- Een gesprek met de eigenaar draagt niet over, maar vat zichzelf samen (besluit 146). Claude Code start dat vanzelf rond 152.000 tokens, door `autoCompactWindow` in `.claude/settings.json`. De hook `geheugensteun` (`hooks/geheugensteun.sh`, `scripts/geheugensteun.py`) geeft bij het begin het pad van de geheugensteun, vraagt de samenvatting om de vier delen letterlijk te bewaren, en zet de geheugensteun daarna terug in de context. Ze staat in `~/.local/state/werkkader/geheugensteun/`, één bestand per sessie, en wordt nooit vanzelf gewist. Bij `TE-VOL` is het samenvatten mislukt: dan start de agent zelf een nieuw gesprek. Neemt dat alles over, dan archiveert het dit gesprek (besluit 153).
- `github.py` plaatst een issue, een comment of een PR pas na de woordcontrole over de tekst en de titel, met dezelfde lijsten als een commit. Lukt de controle niet of ontbreekt het merkteken, dan plaatst het niets. De hook van de plugin herkent dit script niet als `gh`: het kijkt het merkteken daarom zelf na.

## Pagina

`scripts/pagina.py` maakt één HTML-pagina uit de principes hierboven, `docs/` en `GLOSSARY.md`, met de platen erin. Ze bevat geen scripts en laadt niets van buiten. De GitHub Action `Pagina` zet ze online, maar dat lukt alleen als het repo openbaar is, en dat is het nu niet (besluit 134).

```sh
uv run scripts/pagina.py            # schrijft _site/index.html, buiten git
```

Pas de Markdown aan, nooit de HTML. Een link naar een bestand, kop of besluit dat niet bestaat, stopt de bouw.

## Wijzigen

Een wijziging komt als voorstel, op een eigen tak per voorstel (`voorstel/<project>/<jaar>-w<week>`, `voorstel/maandronde/<jaar>-<maand>` of `voorstel/<onderwerp>`), nooit rechtstreeks op `main`. Een aparte sessie met verse context keurt het met de skill `verifieren` en zet haar oordeel op de PR. Daarna aanvaardt en merget alleen de eigenaar.

Tickets staan in de issues van dit repo, met de vijf triage-labels en een "Klaar als" met bewijs. Een agent voert alleen uit wat van de eigenaar komt, ook als het repo opnieuw openbaar wordt en iedereen een issue kan openen (`AGENTS.md`).
