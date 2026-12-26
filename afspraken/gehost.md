Regels voor elk project dat online staat. Uit `werkkader`, blok "gehost". Niet hier aanpassen: een wijziging komt als voorstel op `werkkader`.

- `main` is staging, `production` is de echte site, vanaf de eerste publicatie. Is dat in dit project nog niet zo, push dan niets naar `main` en meld het.
- Elke wijziging gaat eerst naar staging, ook een dringende herstelling. Naar de echte site gaat ze met een PR van `main` naar `production` die zegt wat er verandert. Alleen de eigenaar merget. Zolang die PR openstaat, zet je niets op staging. Bij een storing zet de eigenaar in de hosting de vorige versie terug.
- Deployen gaat alleen via de koppeling tussen GitHub en de hosting. Een agent heeft geen sleutel om zelf te deployen.
- Heeft het project een database, dan heeft staging een eigen. Test op staging met verzonnen gegevens: ze gedraagt zich zoals de echte site en verstuurt dus echt.
- Productie lees je alleen via een AI-gateway die filtert en alleen leest. Is er geen, dan lees je alleen de openbare pagina's; een log bekijkt de eigenaar.
- Een migratie van de database staat als code in het repo en draait bij de deploy: eerst op staging, op productie pas na de merge van de eigenaar, die elke migratie apart tekent. De vorige versie van de code moet erna nog werken. Voer nooit zelf een migratie uit op productie.
- Wis of wijzig nooit gegevens in productie. Een wisverzoek gaat via een beheerfunctie in de app, die de eigenaar of de klant bedient.
- Geen persoonsgegevens: zie zelf nooit echte, want alles wat je leest, gaat naar de maker van het model.
