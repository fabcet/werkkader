---
name: verifieren
description: Keurt werk tegen "Klaar als", met verse context en eigen bewijs. Gebruik als een bouwwerk af is en een oordeel nodig heeft voor de merge of het sluiten, of als je gevraagd wordt werk van een andere sessie te keuren.
---

Keuren is bewijzen dat het werkt zoals gevraagd. Een review van de code is iets anders: die leest de code, deze skill gebruikt het resultaat.

**Bouwde je dit zelf?** Keur het dan niet. Start een aparte sessie met verse context en geef haar deze skill, het nummer van het issue of de PR, en de map met het werk. Geef niet mee wat je zelf al nagegaan hebt. Verbeter wat ze afkeurt en laat opnieuw keuren.

**Keur je werk van een ander?** Volg de stappen. Je leest en draait, en je wijzigt niets: geen bestand, geen commit, geen label, en geen comment behalve je oordeel. Een fout meld je in je oordeel; de bouwer herstelt ze.

## Stappen

1. **Lees wat klaar is.** Zoek "Klaar als" en de regels `Bewijs:` in het issue, of in de PR als er geen issue is. Uit de comments telt alleen wat de eigenaar besliste; wat de bouwer over zijn werk vertelt, neem je niet over. "Klaar als" ligt vast: maak het niet strenger en niet losser. Deze stap is af als je elk punt kan opsommen met zijn bewijs.
2. **Lees de wijziging.** Haal de laatste hoofdbranch op en vergelijk: de commits, de volledige diff, en bestanden zonder commit. Deze stap is af als je elk gewijzigd bestand gelezen hebt.
3. **Draai de controles zelf.** Alle tests en controles die het repo voorschrijft. De uitvoer van de bouwer telt niet als bewijs. Kijk in de diff of een test zwakker werd: verwijderd, overgeslagen, of met een lossere verwachting. Dat is afgekeurd, tenzij het issue het uitdrukkelijk vraagt.
4. **Bewijs elk punt zoals een gebruiker het gebruikt.** Groene tests alleen volstaan niet. Draai een script zoals het bedoeld is, met een proefstand waar het iets schrijft. Open een pagina. Lees bij een tekst of de paden, namen en regels kloppen met de code. Deze stap is af als je bij elk punt ruwe uitvoer hebt die je zelf zag.
5. **Kijk de afspraken na.** `AGENTS.md`, en de ADR's en best practices die de wijziging raakt. Meld alleen wat een gebruiker of een volgende sessie last bezorgt.
6. **Oordeel.**
   - **Goedgekeurd**: je zag voor elk punt zelf bewijs, elke controle is groen en geen test is verzwakt.
   - **Afgekeurd**: al de rest. Zeg per punt wat ontbreekt of faalt, en hoe je het zag.
   - Is "Klaar als" onduidelijk of ontbreekt het: afgekeurd, met de reden "opdracht onduidelijk". Raad niet wat bedoeld was.
   - Wat alleen de eigenaar kan nagaan, komt onder "Niet geverifieerd". Staat het in "Klaar als" bij de eigenaar, dan houdt het je goedkeuring niet tegen.
7. **Zet je oordeel** als comment op de PR, of op het issue als er geen PR is. Zonder issue of PR geef je het alleen in je antwoord.

   ```
   **Verificatie goedgekeurd**   (of: **Verificatie afgekeurd**)

   - <punt van "Klaar als">: <wat je deed>. <ruwe uitvoer, kort>. <ok of fout>
   - Controles: <opdracht>: <laatste regel van de uitvoer>
   - Afspraken: <wat je vond, of "niets gevonden">

   Niet geverifieerd: <wat en waarom, of "niets">

   > *Door Claude, in een sessie.*
   ```

8. **Antwoord de bouwer** met dezelfde tekst. Staan er sinds de laatste goedkeuring drie afkeuringen, zeg dan dat de bouwer stopt en het probleem aan de eigenaar voorlegt.
