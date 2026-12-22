# Containers

- **Mount een map, geen los bestand.** Git schrijft bij een merge een nieuw bestand. Een container met een los gemount bestand houdt het oude vast. Bron: het huis, 2026-12. Laatst bevestigd: 2026-12-22.
- **Wat nginx serveert, leest de worker, niet root.** Een `include` leest de master als root. Een `alias` of `root` leest de worker: zo'n bestand moet leesbaar zijn voor de gebruiker van de worker. Een test die nginx als één gebruiker draait, ziet het verschil niet. Bron: het huis, 2026-12. Laatst bevestigd: 2026-12-22.
- **Een eigen Docker-netwerk sluit het thuisnetwerk niet af.** De container bereikt de router en de andere toestellen gewoon. Echt dicht vraagt een intern netwerk (`internal: true`) zonder adres op de host (`com.docker.network.bridge.inhibit_ipv4: "true"`), en een doorgeefpost voor internet: een tweede container die alleen openbare adressen doorlaat. Bron: het huis, 2026-12. Laatst bevestigd: 2026-12-22.
- **Test een afsluiting ook via het eigen internetadres.** Vanbinnen kan de router daarop antwoorden, terwijl elk privé-adres dicht is. Tel een 401 of 403 als "bereikbaar": het toestel antwoordde. Bron: het huis, 2026-12. Laatst bevestigd: 2026-12-22.
