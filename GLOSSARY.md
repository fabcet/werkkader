# Woordenlijst van het werkkader

Het werkkader is de gedeelde laag onder elk project: principes, afspraken, best practices, skills en scripts (framework). Deze lijst legt de woorden vast. Elke metafoorterm heeft een marktterm, hier en in de tabel van `docs/metafoor.md`. Uitleg en voorbeelden van de metafoor: [`docs/metafoor.md`](docs/metafoor.md). Een besluit met een nummer: [`docs/besluiten.md`](docs/besluiten.md).

Een nieuwe term buiten de metafoor komt voor **Metser**: `tests/test_metafoor.py` leest alles vanaf daar als metafoor.

## Het werkkader

**Basis**: Het bestaande framework van een actieve community waarop het werkkader rust: de skills van Matt Pocock, vastgezet op één versie. Overgenomen zoals het is (besluiten 61, 80, 81).
_Avoid_: upstream (alleen voor de bron van de updates)

**Eigen laag**: Wat het werkkader boven op de basis legt: de werkwijze van de eigenaar. Vult de basis aan of overschrijft ze bewust, telkens met een reden (besluit 61).
_Avoid_: persoonlijke laag, overlay

**Leerlus**: Hoe een les uit een project een best practice in de eigen laag wordt: opmerken, toetsen, oogsten, aanvaarden door de eigenaar, doorgroeien en vergeten.
_Avoid_: feedbacklus

**Misloop**: Een sessie die niet deed wat de eigenaar verwachtte. De skill `misloop` zoekt de oorzaak in het verslag van die sessie, met een vindplaats per bevinding; `retro` stelt daarna de verbetering voor (besluit 129).
_Avoid_: incident, bug (dat is een fout in de code)

**Kandidaat-les**: Een issue met het label `les` in het eigen project: iets wat de agent leerde uit een correctie, een mislukte aanpak, een ticket dat veel langer liep, of "onthoud dit". Alleen als de les ook elders kan gelden. Wacht op de oogst (besluiten 66 en 127).
_Avoid_: lesson learned, notitie

**Oogst**: De wekelijkse taak in één project zonder klanten. Ze keurt de kandidaat-lessen van dat project met de toets van drie vragen (besluit 63) en bundelt ze tot één voorstel. Schrapt nooit zelf. Een project met klanten oogst niet: dat doet de maandronde (besluiten 89, 94).
_Avoid_: harvest, retro (dat is de terugblik op één sessie)

**Voorstel**: Eén bundel wijzigingen op het werkkader, op een eigen tak. De eigenaar aanvaardt of weigert het en merget; de tak verdwijnt na de merge (besluiten 88, 93).
_Avoid_: PR (de vorm op GitHub, niet de bundel)

**Maandronde**: Het maandelijkse werk van de werkplek van het werkkader: de kandidaat-lessen van projecten met klanten keuren, lessen zoeken die twee projecten delen, en nagaan of de basis een nieuwe versie heeft. Geeft alleen bij iets nieuws een voorstel (besluiten 90, 94, 99).
_Avoid_: maandoogst

**Getekende uitgave**: Een versie van het werkkader die de eigenaar ondertekend heeft met een sleutel op de eigen computer. Vanaf de eerste app die online staat, neemt een werkplek alleen een getekende uitgave over (besluiten 86, 101).
_Avoid_: release (zonder handtekening), tag

**Kanarie**: Het project dat elke nieuwe versie van het werkkader als eerste krijgt, zodat een fout opvalt voor ze een ander project raakt: het huis (besluit 116).
_Avoid_: testproject, pilot

**Rijptijd**: Hoe oud een nieuwe versie moet zijn voor ze verder mag: 14 dagen voor een versie van de basis, 7 dagen zonder probleem in de kanarie voor een versie van het werkkader. Een dringende herstelling mag ze overslaan, met een reden (besluiten 115 tot 117).
_Avoid_: quarantaine, cooldown

**Vrijgegeven versie**: De nieuwste versie van het werkkader die naar elk project mag, omdat ze de rijptijd haalde of omdat de eigenaar ze dringend vrijgaf. Het huis kan al verder staan (besluit 143).
_Avoid_: getekende uitgave (die is ondertekend), laatste versie (dat is die van de kanarie)

**Uitrusting**: De skills en koppelingen die een sessie in één project vanaf de start meekrijgt. Begint klein met de vaste kern, groeit als de nood er is, en krimpt als iets een maand niet gebruikt is (besluit 149).
_Avoid_: gereedschap (een skill is vakmanschap), werkplaats (daar wordt bouwgereedschap gebouwd)

**Merkteken**: De regel `> *Door Claude, in een sessie.*` onder elk issue en elke comment van een agent. Nodig omdat een agent met het account van de eigenaar schrijft. Vervangt de Engelse regel van de skill `triage` (besluit 128).
_Avoid_: handtekening (dat is die van een getekende uitgave)

**Stuk**: Een deel van een groot ticket dat apart te bouwen en te keuren is, met een eigen "Klaar als". Op GitHub een sub-issue (besluit 131).
_Avoid_: muur (een afgewerkt deel van het product; één muur kan uit meerdere stukken bestaan)

**Hoofdsessie**: De sessie die de stukken van een groot ticket laat bouwen en keuren, en zelf niet bouwt (besluit 131).
_Avoid_: de sessie waarin de eigenaar praat en de verdeling goedkeurt

**Logboek**: Het verslag van één groot ticket, met per stuk de commits, het oordeel en de keuzes, waaruit een verse sessie verder kan (besluiten 131 en 146).
_Avoid_: handoff (de stand van het hele project, kort)

**Geheugensteun**: Een kort bestand buiten git dat bij één gesprek met de eigenaar hoort: zijn beslissingen in eigen woorden, wat af is, wat rest, en welke vraag op hem wacht. De agent houdt het bij en krijgt het terug nadat het gesprek zichzelf samenvatte (besluit 146).
_Avoid_: logboek (dat hoort bij een groot ticket), handoff, samenvatting (die maakt Claude Code zelf)

**Rem**: Wat grote uitvoer achterhoudt voor ze een gesprek of agent in één beurt voorbij de bovengrens van 180.000 tokens duwt. De agent leest die uitvoer later, in delen (besluit 146).
_Avoid_: contextgrens (de rem bewaakt ze), slot (dat weigert een opdracht; de rem laat ze uitvoeren)

**Projectenkaart**: Een eigen repo van de eigenaar met wat voor alle projecten al beslist is, wat nog onbekend is en welk project het uitzoekt. Staat naast het werkkader: dat zegt hoe er gewerkt wordt, de projectenkaart wat er al vastligt. Geen project en geen werf, want er wordt niets gebouwd. Niet elke eigenaar heeft er een (besluit 147).
_Avoid_: de kaart (dat is die van de skill `wayfinder`), werfdossier (dat geldt op één werf)

**Handleiding**: Het bestand `HANDLEIDING.md` van één project, voor de eigenaar als gebruiker, in gewone woorden en met vijf vaste koppen. Zegt hoe je het project gebruikt, niet hoe het gebouwd is. Het project zelf houdt ze bij (besluit 151, `docs/rollen.md`).
_Avoid_: README (de technische uitleg), `docs/aansluiten.md` (de uitleg om een project aan te sluiten op het werkkader; besluit 139 noemt die nog "de handleiding")

## De metafoor van de metser

**Metser**: Wie met gereedschap en vakmanschap op een werf een product bouwt. Een rol, geen persoon. De metser kiest het bestek en tekent de oplevering. Een agent is nooit de metser, ook niet als hij zelf een muur zet. Wie een product alleen gebruikt, zoals een dokter met een praktijk-app, is klant en geen metser. Bouwt een klant er op zijn eigen werf iets mee, dan is hij daar de metser. Persoonsgegevens ziet de metser alleen op schriftelijke vraag van de klant, via een beheerfunctie in het gebouw, nooit met zijn bouwgereedschap.
_Avoid_: de agent als metser
_Marktterm_: developer, engineer

**Opdrachtgever**: Wie het bestek kiest en eigenaar is van het gebouw. Bij een platform is dat de werkgever van de ploeg. Wie betaalt, bepaalt de rol niet: een klant die voor de bouw betaalt, blijft klant en krijgt nooit de code.
_Avoid_: klant (die gebruikt het gebouw)
_Marktterm_: product owner

**Ploeg**: De metsers op één werf, alleen mensen. Elke agent is gereedschap van een metser van de ploeg: tien metsers met vijftig agents zijn tien metsers.
_Avoid_: aannemer
_Marktterm_: team

**Vakman**: Een mens van buiten de ploeg die op een werf één soort werk doet, met zijn eigen vak. Zeg erbij welk: vakman security, vakman design. Ook wie keurt (een audit, een pentest) of eisen oplegt (een jurist, een DPO). Krijgt alleen het deel van het bestek voor zijn eigen werk, kiest het bestek niet en tekent niet. Een agent is nooit een vakman: een agent die één soort werk doet, is gereedschap en heet naar dat werk. Gereedschap dat een vakman meebrengt, komt alleen via de AI-gateway van de werf bij de grondstof (besluit 105).
_Avoid_: gastmetser, onderaannemer, freelancer (zegt hoe hij betaald wordt, niet wat hij doet)
_Marktterm_: specialist, contractor, external contributor; die keurt: auditor, pentester; die eisen oplegt: consultant, DPO

**Autonomie**: Hoe ver gereedschap een soort werk mag doen zonder de hand van de metser. Een eigenschap van gereedschap, geen rol. Geldt per soort werk, zoals muur zetten, voegen of keuren. Wordt verdiend met opleveringen zonder ingreep, gegeven door de metser, en zakt vanzelf na een fout. Gereedschap kent ze zichzelf nooit toe en keurt nooit zijn eigen werk. Hoe hoog ook, dit blijft bij een mens: tekenen, wat niet terug te draaien is, en het bestek kiezen. Bij klantgereedschap bouwt de metser de knop en zet de klant hem, behalve waar de opdrachtgever het tekenen verplicht. De opdrachtgever kan per werf een plafond zetten, als ADR in het werfdossier.
_Avoid_: zelfstandigheid
_Marktterm_: agent autonomy

**Gereedschap**: Wat iets doet voor iemand: een agent, een script, een AI-gateway. Wie het dient, bepaalt de soort: dient het alleen de metser, dan is het bouwgereedschap; dient het ook een klant of bewoner, dan is het klantgereedschap. Een skill is geen gereedschap maar vakmanschap: ze beschrijft hoe je werkt. Een agent is altijd gereedschap, nooit grondstof; het model eronder is brandstof. Niet elk werk vraagt al het gereedschap: het bestek kiest wat meegaat. Los verkocht is het een bijproduct.
_Avoid_: grondstof
_Marktterm_: tooling, tool

**Bouwgereedschap**: Het gereedschap van de metser om een gebouw te zetten: de bouw-agent, de verifier, de scripts uit het werkkader. Per werf komen er de werkplek en de AI-gateway bij. Blijft bij de metser, ook als het in het gebouw draait. Ziet nooit echte persoonsgegevens: het werkt op staging met namaak, en leest productie alleen via de AI-gateway.
_Avoid_: interne tools, steiger
_Marktterm_: developer tooling, coding agents, CI

**Klantgereedschap**: Gereedschap dat de metser bouwt en aan een klant of bewoner levert, zoals een agent in een SaaS of een API voor partners. Mag persoonsgegevens verwerken als dat zijn werk is. Voor de metser (een deel van) een gebouw, voor de klant gereedschap.
_Avoid_: product-agent
_Marktterm_: product feature, AI feature

**Werf**: Eén project met zijn eigen context. Volgt het gebouw, niet het repo: een platform over honderd repo's is één werf. Context gaat nooit van de ene werf naar de andere. Verhuist de werkplek, dan blijft de werf dezelfde. Het werkkader is geen werf, want het heeft geen gebouw, al is het een eigen project (besluit 84).
_Avoid_: site, klant, repo (als grens van een werf)
_Marktterm_: project

**Grondstof**: Wat de metser aangeleverd krijgt en in het product verwerkt, maar niet zelf maakt: bibliotheken, API's, toestellen, gegevens van de klant. Ook een externe dienst, zoals betalingen, al doet ze iets. Wat grondstof is, hangt af van de werf: foto's van een verhuurder zijn grondstof voor het platform en eigen werk voor de verhuurder. Persoonsgegevens zijn afgeschermde grondstof: het product verwerkt ze, het bouwgereedschap ziet ze nooit. De bakstenen van de metafoor.
_Avoid_: bouwsteen, de agent als grondstof
_Marktterm_: dependencies, third-party services, input data

**Mortel**: Wat de metser zelf maakt om grondstoffen te verbinden, en dat in het product blijft: lijmcode, automatiseringen, een interne API, de scheiding tussen tenants. Doet niets voor iemand, ze verbindt.
_Avoid_: afspraken (dat is vakmanschap)
_Marktterm_: glue code, integration code

**Vakmanschap**: De kennis die de metser van werf naar werf meeneemt: afspraken, best practices, skills en de beschrijvingen van agents. Wat in het werkkader staat, behalve de scripts: die zijn bouwgereedschap. Zit nooit in het product. Wat maar op één werf geldt, is werfdossier.
_Avoid_: mortel, ADR's en woordenlijst van een werf
_Marktterm_: engineering practices, playbook

**Werfdossier**: Wat op één werf beslist, benoemd of in kaart gebracht is: de ADR's, de woordenlijst, de scope, en de werkregels en skills die maar daar gelden. Gaat niet mee naar een volgende werf. Tickets en de handoff zijn bestek, geen werfdossier. Een les eruit kan via de leerlus vakmanschap worden, alleen als ze niets over de klant verraadt.
_Avoid_: vakmanschap, documentatie
_Marktterm_: project docs: ADR's, domain glossary

**AI-gateway**: Bouwgereedschap dat tussen het gereedschap en de grondstof van één werf staat en beslist wat een agent mag zien of doen, zoals een proxy die persoonsgegevens uit de productielogs filtert en alleen leest. Waakt over het bouwgereedschap, zoals de tenant over het klantgereedschap.
_Avoid_: tenant, proxy (als losse term)
_Marktterm_: AI gateway, LLM proxy

**Tenant**: Het afgesloten deel voor één klant van een gebouw, op de grond van de metser. Eén per klant, ook voor een praktijk op twee locaties. Op twee manieren: een appartement in één gedeeld gebouw, waar de scheiding mortel is, of een eigen huisje, een aparte kopie per klant. Standaard een appartement (besluit 104). Staat de kopie op de grond van de klant, dan is het prefab.
_Avoid_: AI-gateway, klantcontainer
_Marktterm_: tenant; appartement: multi-tenant; eigen huisje: single-tenant, dedicated instance

**Prefab**: Een kopie van het gebouw op de grond van de klant: on-premise of in zijn eigen cloudaccount. De klant beslist over elke update. Komt op de werven van de eigenaar niet voor, want een klant krijgt nooit de code.
_Avoid_: tenant, eigen huisje (dat staat op de grond van de metser)
_Marktterm_: self-hosted, on-premises, customer-hosted

**Etalage**: Het deel van een tenant dat de klant bewust toont aan wie erbuiten staat, zoals foto's en prijzen voor gasten, of de openingsuren van een praktijk. Online boeken is meer dan tonen: dat is klantgereedschap in de etalage.
_Marktterm_: public profile, storefront

**Muur**: Een afgewerkt deel van het product dat op zichzelf werkt.
_Marktterm_: feature, module

**Proef**: Een tijdelijk deel van het gebouw dat een vraag uit het bestek beantwoordt. Een meting beslist; alleen wat blijft, wordt een muur. Staat in productie, anders dan staging.
_Avoid_: muur (voor een experiment)
_Marktterm_: experiment, A/B-test

**Werkplaats**: Waar de metser het bouwgereedschap voor één werf bouwt en slijpt.
_Avoid_: muur, werkplek
_Marktterm_: platform engineering

**Gebouw**: Het hele product van een werf. Een website, een app en een API van één platform zijn ingangen van één gebouw.
_Avoid_: huis (dat is het echte huis)
_Marktterm_: product, system

**Bewoner**: Wie een gebouw gebruikt zonder erop te bouwen en zonder er zijn eigen werk mee te doen: het gezin in een slim huis, de gast van een platform, de patiënt met een login. Een bewoner kan tegelijk klant zijn van een klant. De bewoner keurt door te gebruiken.
_Avoid_: gebruiker, tenant
_Marktterm_: end user

**Bestek**: De context voor het werk: wat er moet komen, hoe groot, waar en wanneer het klaar is. Het ticket met "Klaar als" en de handoff. Altijd delen met wie bouwt, telkens alleen het deel voor zijn eigen werk. Wie keurt, krijgt het bestek en niet de geschiedenis van de bouw.
_Avoid_: context (als losse term), briefing
_Marktterm_: spec, requirements, ticket met acceptance criteria

**Brandstof**: Het model dat het gereedschap laat draaien, betaald in tokens. Geen grondstof: het blijft niet in het product. De brandstof van klantgereedschap kiest de opdrachtgever, met eisen als eigenschappen: regio, bewaartermijn, verwerkersovereenkomst, geen training. Buiten de EU alleen met gegevens die in de EU gepseudonimiseerd zijn. Ze loopt via een eigen account per werf (besluit 118).
_Avoid_: stroom (voor het model)
_Marktterm_: model, LLM, inference

**Klant**: Wie een gebouw gebruikt als gereedschap voor zijn eigen werk, met een eigen tenant. De eerste klant vormt het bestek mee zonder het te kiezen. Krijgt nooit de code. Bij een website zonder login heeft een klant geen tenant.
_Avoid_: gebruiker, opdrachtgever, klantproject en maatwerk (zeg gehoste app of SaaS)
_Marktterm_: customer; de eerste: design partner, launching customer

**Werkplek**: Het bouwgereedschap dat de rest van het bouwgereedschap van één werf afschermt: de plek waar sessies, skills, AI-gateway en tokens van die werf draaien. Eén per metser per werf. Ook het werkkader heeft er een, al is het geen werf.
_Avoid_: werkplaats (daar wordt bouwgereedschap gebouwd), klantcontainer
_Marktterm_: development environment, workspace

**Staging**: Een tweede opstelling van het gebouw, met namaak, waar gekeurd wordt voor er getekend wordt. Bewoners komen er nooit; als mens alleen de metser.
_Avoid_: proefopstelling, proef, testomgeving
_Marktterm_: staging environment

**Namaak**: Verzonnen grondstof om mee te bouwen en te keuren, zoals een verzonnen patiënt. Komt nooit in productie.
_Avoid_: dummy, mortel
_Marktterm_: test data, fixtures, seed data

**Tekenen**: Een mens aanvaardt werk van gereedschap voor het verder gaat. Bij een gehost gebouw tekent de metser de release met de merge naar productie. Bij klantgereedschap tekent wie het dient, zoals een arts die een verslag aanvaardt. De klant tekent geen release; hij beslist per tenant of een nieuwe functie voor hem aangaat. Gereedschap tekent nooit.
_Avoid_: goedkeuren (dat is het oordeel van wie keurt)
_Marktterm_: sign-off, release approval, human-in-the-loop approval
