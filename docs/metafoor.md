# De metafoor van de metser

Een agent is gereedschap, zoals een rubberen hamer, een truweel of een mortelkuip. Een skill is vakmanschap: ze beschrijft hoe je werkt. De metser is de eigenaar, met het werkkader als vakmanschap. Hij biedt een dienst aan: een gebouw zetten met al zijn gereedschap. Dat is het hoofdproduct. Gereedschap dat ook buiten de eigen werven werkt, kan hij los verkopen als bijproduct.

De definities staan in [`GLOSSARY.md`](../GLOSSARY.md). Deze pagina toont hoe de termen samenhangen, met voorbeelden.

De plaat gebruikt een verzonnen voorbeeld: **Spaak**, een product voor fietsenmakers. Een werkbon-agent zet een aanvraag om in een werkbon, een voorraad-agent kijkt na of de onderdelen er zijn, en een ophaal-agent verwittigt de klant als de fiets klaar is. Voor de eigenaar is de fietsenmaker klant. Op zijn eigen werf, waar hij met Spaak werkt, is hij zelf de metser.

![Plaat van de metafoor met het verzonnen voorbeeld Spaak: bovenaan de werf waar de eigenaar Spaak bouwt, daaronder de werf van een fietsenmaker die Spaak gebruikt, onderaan hoe agents op één werf na elkaar werken.](platen/metafoor.svg)

## De termen

Het platform (zoals Airbnb) en de praktijk-app (voor huisartsen) zijn ook verzonnen: het zijn archetypes om de termen aan te toetsen. Het huis is een echt slim huis.

| Term | Betekenis | In Spaak | In het huis | In een platform | In een praktijk-app |
|---|---|---|---|---|---|
| Metser | Wie met gereedschap en vakmanschap op een werf een product bouwt (developer, engineer) | de eigenaar | de eigenaar, ook bewoner en opdrachtgever | een ploeg van metsers, in dienst van het platform | de eigenaar, voor zijn eigen SaaS |
| Opdrachtgever | Wie het bestek kiest en eigenaar is van het gebouw (product owner) | de eigenaar | de eigenaar | het platform, werkgever van de ploeg | de eigenaar; de praktijk is klant en krijgt nooit de code |
| Ploeg | De metsers op één werf, alleen mensen (team) | geen: één metser | geen: één metser | tien metsers met vijftig agents: tien metsers | geen: één metser |
| Vakman | Een mens van buiten de ploeg die één soort werk doet, keurt of eisen oplegt; tekent niet (specialist, contractor) | geen | geen | een vakman security of design, of een contributor uit een community | een pentester die keurt, een jurist die eisen voor de AVG oplegt |
| Vakmanschap | Kennis die meegaat van werf naar werf (engineering practices, playbook) | het werkkader | het werkkader | de werkwijze die de ploeg deelt | het werkkader, met het blok "gehost" |
| Werf | Eén project met zijn eigen context; volgt het gebouw, niet het repo (project) | Spaak | het huis | het platform, over alle repo's heen | de SaaS voor praktijken, ook na een verhuis van de werkplek |
| Werfdossier | Wat op één werf beslist, benoemd of in kaart gebracht is; blijft daar (project docs) | de ADR's, de woordenlijst en de scope van Spaak | ADR's, woordenlijst, lijst van toestellen, en werkregels die alleen daar gelden | één werfdossier voor alle repo's | ADR's over de brandstof, de subverwerkers en het plafond voor autonomie |
| Gereedschap | Wat iets doet voor iemand; wie het dient, bepaalt de soort (tooling, tool) | bouw-agent, scripts, werkbon-agent | bouw-agent, scripts, spraakassistent | de agents van de ploeg, de fraude-agent | bouw-agent, verifier, verslag-agent |
| Bouwgereedschap | Gereedschap dat alleen de metser dient (developer tooling, coding agents, CI) | bouw-agent, scripts, verifier, werkplek, AI-gateway | bouw-agent, geplande taken, verifier, controlescripts | de bouw-agents van elke metser, ook autonoom, zoals een metselrobot | bouw-agent en verifier op staging met namaak |
| Autonomie | Hoe ver gereedschap een soort werk mag doen zonder de hand van de metser (agent autonomy) | de voorraad-agent bestelt zelf, of na akkoord van de fietsenmaker | de bouw-agent krijgt per soort werk meer ruimte | de fraude-agent blokkeert zelf, of legt voor aan een mens | plafond per werf: wat persoonsgegevens of een migratie raakt, tekent de metser per muur |
| AI-gateway | Bouwgereedschap dat beslist wat een agent op één werf ziet of doet (AI gateway, LLM proxy) | één voor de werf, bij de metser | een proxy die alleen doorlaat wat mag | persoonsgegevens van gasten komen er niet of gefilterd door | filtert persoonsgegevens uit de productielogs, leest alleen |
| Klantgereedschap | Wat de metser bouwt en levert aan een klant of bewoner (product feature, AI feature) | werkbon-, voorraad- en ophaal-agent | een spraakassistent voor het gezin | fraude-agent, API voor hotels | verslag-agent, online afspraken |
| Tenant | Afgesloten deel voor één klant, op de grond van de metser (tenant; multi-tenant of single-tenant) | de zaak van één fietsenmaker, als appartement | geen: één gezin | één per verhuurder of hotelketen, als appartement | één per praktijk, ook met drie artsen op twee locaties |
| Prefab | Kopie van het gebouw op de grond van de klant, die over elke update beslist (self-hosted, on-premises) | geen | geen | geen | geen |
| Etalage | Wat een klant uit zijn tenant toont aan wie erbuiten staat (public profile, storefront) | openingsuren en de stand van een herstelling | geen: geen tenants | foto's, prijzen en beschikbaarheid | openingsuren, artsen en vrije uren |
| Bewoner | Wie een gebouw gebruikt zonder erop te bouwen (end user) | geen: Spaak is gereedschap, geen woning | het gezin | de gast, die ook klant is van een verhuurder | de patiënt met een login, ook klant van de praktijk |
| Brandstof | Wat het gereedschap laat draaien (model, LLM, inference) | het model, betaald in tokens | het model, betaald in tokens | het model, ook als de verhuurder de tokens betaalt | voor de verslag-agent een model dat de opdrachtgever kiest, met eisen voor de AVG |
| Bestek | De context: wat, hoe groot, waar, wanneer klaar (spec, requirements) | ticket "elke herstelling op een werkbon" met "Klaar als" | ticket met "Klaar als", de handoff | ticket met "Klaar als", ook voor een A/B-test | ticket met "Klaar als", zonder persoonsgegevens |
| Grondstof | Aangeleverd en verwerkt, niet zelf gemaakt: de bakstenen (dependencies, third-party services, input data) | voorraad van onderdelen, agenda, sms-dienst | het domoticaplatform, toestellen, integraties | foto's en prijzen van verhuurders, betaaldienst, kaarten | gegevens van patiënten, afgeschermd; hosting en database |
| Mortel | Zelf gemaakt, verbindt de grondstoffen, blijft in het product (glue code, integration code) | lijmcode tussen de agents, wachtrij, status van een herstelling | automatiseringen, scripts | interne API tussen aanbod en zoeken, scheiding tussen tenants | scheiding tussen tenants, rechten van arts en balie, migraties |
| Muur | Een afgewerkt deel dat op zichzelf werkt (feature, module) | module werkbonnen, voorraad, ophalen | een deel zoals audio of verlichting | zoeken, boeken, betalen | agenda, dossier, verslagen |
| Proef | Een tijdelijk deel; een meting beslist of het blijft (experiment, A/B-test) | geen | een automatisering die twee weken op proef draait | een A/B-test | een nieuwe herinnering bij een deel van de praktijken, gemeten op gemiste afspraken |
| Werkplaats | Waar de metser het bouwgereedschap voor één werf bouwt (platform engineering) | waar de AI-gateway voor Spaak gebouwd wordt | waar de proxy en de scripts gebouwd worden | waar de AI-gateway van het platform gebouwd wordt | waar de AI-gateway van de app gebouwd wordt |
| Gebouw | Het hele product van een werf (product, system) | Spaak | het slimme huis | website, app en API samen | de SaaS voor praktijken |
| Klant | Wie een gebouw als gereedschap gebruikt voor zijn eigen werk (customer) | de fietsenmaker | geen: de eigenaar is zelf opdrachtgever | de verhuurder en het hotel | de praktijk; de eerste is design partner |
| Werkplek | Bouwgereedschap dat het bouwgereedschap van één werf afschermt (development environment) | een eigen container of omgeving | een eigen container | één per metser van de ploeg, met dezelfde instellingen uit het repo | één; verhuist voor de eerste echte gegevens, de werf blijft dezelfde |
| Staging | Tweede opstelling met namaak, waar gekeurd wordt voor er getekend wordt (staging environment) | staging met een verzonnen fietsenmaker | geen | staging, naast proeven in productie | staging met verzonnen patiënten |
| Namaak | Verzonnen grondstof, nooit in productie (test data, fixtures) | een verzonnen voorraad | geen | verzonnen verhuurders en gasten | verzonnen patiënten en consulten |
| Tekenen | Een mens aanvaardt werk van gereedschap voor het verder gaat (sign-off) | de eigenaar merget naar productie; de fietsenmaker aanvaardt een bestelling voor ze vertrekt | de eigenaar zet een wijziging zelf in het huis | een metser van de ploeg merget | de eigenaar merget naar productie; de arts aanvaardt elk verslag |

## Het werkkader in de metafoor

Het werkkader is geen werf, want het heeft geen gebouw. Het is het vakmanschap van de metser: `afspraken/`, `best-practices/` en `skills/`. Alleen `scripts/` en `hooks/` zijn bouwgereedschap. Per werf komt er bouwgereedschap bij dat hier niet staat: de werkplek en de AI-gateway. De ADR's en de woordenlijst van een project zijn werfdossier en blijven op die werf.

## Gereedschap of mortel

Gereedschap doet iets voor iemand; mortel verbindt grondstoffen. Een script dat een koppeling in het huis herstelt, is mortel. Een proxy die beslist wat een agent mag zien, is bouwgereedschap, ook als een deel ervan in het gebouw draait: ze dient alleen de metser. Een spraakassistent is klantgereedschap, want ze dient het gezin. Een externe betaaldienst is grondstof, ook al doet ze iets: de metser maakt ze niet zelf.

Een gezin gebruikt het huis niet als gereedschap, zoals een fietsenmaker Spaak gebruikt, maar woont erin. Daarom zijn het bewoners.

## Een platform als werf

- **Eén gebouw, één werf.** Website, app en API zijn ingangen. Wie het prijsscherm bouwt, moet de ADR van wie betalingen bouwt kunnen lezen, ook over de grens van een repo heen.
- **De ploeg is mensen.** Een agent die autonoom een muur zet, blijft gereedschap van een metser, zoals een metselrobot.
- **Autonomie per soort werk.** Muur zetten, voegen en keuren hebben elk hun eigen autonomie. Bij hoge autonomie tekent de metser vooraf per soort werk.
- **De gast heeft twee rollen**: bewoner van het platform en klant van een verhuurder. De verhuurder gebruikt het platform als gereedschap, met een tenant en een etalage.
- **Een A/B-test is een proef.** Alleen wat blijft, wordt een muur.

## Een praktijk-app als werf

- **De praktijk is klant.** Een dokter geeft zorg en bouwt geen product. De eigenaar blijft opdrachtgever.
- **Persoonsgegevens zijn afgeschermde grondstof.** Het product verwerkt ze, het bouwgereedschap ziet ze nooit. Bouwen en keuren gebeurt op staging met namaak.
- **De metser tekent de release**, met de merge naar productie. Dat is terug te draaien zolang elke migratie de vorige code laat werken. De praktijk tekent geen release, maar kiest per tenant of een nieuwe functie aangaat (feature flag).
- **De arts tekent elk verslag** van de verslag-agent. Dat uitzetten kan alleen met een ADR van de opdrachtgever.
- **Een les verlaat de werf** alleen als ze niets over de klant verraadt.

## AI-gateway, tenant en werkplek

Drie grenzen die je makkelijk verwart:

| Grens | Scheidt | Is van |
|---|---|---|
| AI-gateway | een agent van wat hij niet mag zien of doen | de metser |
| Tenant | de ene klant van de andere, in het product | het gebouw |
| Werkplek | de ene werf van de andere | de metser |

Een SaaS met veel klanten krijgt geen werkplek per klant: de tenants scheiden de klanten.

## Appartement, eigen huisje of prefab

| Vorm | Waar staat het? | Wie beslist over een update? |
|---|---|---|
| Appartement | één gebouw, gedeeld door alle klanten, op de grond van de metser | de metser, voor iedereen tegelijk; een nieuwe functie kan per tenant uit blijven (feature flag) |
| Eigen huisje | een aparte kopie per klant, op de grond van de metser | de metser, per klant als hij wil |
| Prefab | een kopie op de grond van de klant | de klant |

Standaard een appartement. Een eigen huisje alleen als een klant het met een reden vraagt. Prefab niet, want een klant krijgt nooit de code (besluit 104).

## Wat je deelt

- **Het bestek** met wie bouwt, en elk stuk gereedschap krijgt alleen het deel voor zijn eigen werk. Het bestek kiest ook het gereedschap: voor een werkbon alleen de werkbon-agent.
- **De geschiedenis van de bouw niet** met wie keurt: de verifier kijkt naar de muur, niet naar hoe de metser erover dacht.
- **Context nooit** van de ene werf naar de andere, en wat privé is met niemand.
