Regels voor elk project dat online staat. Uit `werkkader`, blok "gehost". Niet hier aanpassen: een wijziging komt als voorstel op `werkkader`.

- `main` is staging, `production` is de echte site, vanaf de eerste publicatie. Is dat in dit project nog niet zo, push dan niets naar `main` en meld het.
- Elke wijziging gaat eerst naar staging, ook een dringende herstelling. Naar de echte site gaat ze met een PR van `main` naar `production` die zegt wat er verandert. Alleen de eigenaar merget. Zolang die PR openstaat, zet je niets op staging.
- Test op staging met verzonnen gegevens: ze gedraagt zich zoals de echte site en verstuurt dus echt.
- Productie lees je alleen via een AI-gateway die filtert en alleen leest. Is er geen, dan lees je alleen de openbare pagina's; een log bekijkt de eigenaar.
- Geen persoonsgegevens.
