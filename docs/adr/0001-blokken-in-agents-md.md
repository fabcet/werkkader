# 1. De afspraken staan als blokken tussen markers in AGENTS.md

Datum: 2026-12-21

## Context

Elk project moet dezelfde regels volgen, ook in een sessie in de cloud waar geen globaal bestand en niet altijd een skill laadt. Een verwijzing naar een bestand buiten de repo valt ongemerkt weg als dat bestand ontbreekt, en dan valt ook een regel als "geen persoonsgegevens" weg. Claude Code leest `AGENTS.md` alleen als er geen `CLAUDE.md` is; met `@AGENTS.md` in `CLAUDE.md` laadt het beide. Andere agents lezen `AGENTS.md`.

## Beslissing

De tekst van de afspraken staat letterlijk in de `AGENTS.md` van elke repo, als blok tussen twee markers:

```
<!-- werkkader:begin alle -->
...
<!-- werkkader:end alle -->
```

De bron is `afspraken/<naam>.md` in `werkkader`. `scripts/sync.py` vult de blokken en zet `@AGENTS.md` als eerste regel van `CLAUDE.md`. Onder die regel staat alleen wat voor Claude Code geldt. Een repo kiest zelf welke blokken hij heeft: `alle` altijd, `gehost` als hij online staat. Tekst buiten de markers is van de repo zelf en blijft ongemoeid. Wijkt een blok af van de bron, dan waarschuwt de controle bij elke commit; ze houdt de commit niet tegen.

## Gevolgen

- De regels gelden ook zonder werkkader op de werkplek, want ze staan in de repo.
- Elke agent leest dezelfde regels, niet alleen Claude Code.
- Een blok bewerken in een repo zelf heeft geen zin: de volgende sync zet het terug. Een wijziging komt als voorstel op `werkkader`.
- Een verandering van dit schema raakt elke repo. Daarom dit ADR.

## Afgewezen

- Een verwijzing naar een bestand buiten de repo: valt ongemerkt weg.
- De blokken in `CLAUDE.md` zelf: andere agents lezen ze dan niet.
- Alleen een skill: laadt niet altijd.
