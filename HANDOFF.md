# Handoff

Stand op 2026-12-22. Open werk staat in de [issues](https://github.com/fabcet/werkkader/issues).

- **Gaten in de hook tegen wat niet terug te draaien is** ([issue 26](https://github.com/fabcet/werkkader/issues/26)): hersteld op tak `voorstel/hook-monitor` (`hooks/eenrichting.py`, `hooks/hooks.json`), wacht op de merge van de eigenaar. Een project met een eigen hook zet `Monitor` en `PowerShell` ook in zijn eigen `matcher` (zie `README.md`). Nog open: opdrachten die een skill bij het laden uitvoert, komen niet langs deze hook (event `PreSkillShellCommand` van Claude Code).
- **Een groot ticket in stukken** ([issue 19](https://github.com/fabcet/werkkader/issues/19)): de eigenaar koos overnemen, met aanpassingen. Besluiten 131 tot 133, drie termen in `GLOSSARY.md`, uitleg en plaat in `docs/concept.md`. De skill `in-stukken` en de scripts zijn [issue 27](https://github.com/fabcet/werkkader/issues/27). Tot dan geldt de grens uit besluit 132 nog niet.
- **Vals alarm over de clone** bij gelijktijdige starts: [issue 28](https://github.com/fabcet/werkkader/issues/28).
- **Clone bijwerken bij sessiestart** ([issue 14](https://github.com/fabcet/werkkader/issues/14)): gemerged. Een echte sessiestart met de nieuwe plugin is nog niet nagekeken; daarna mag de eigenaar het sluiten.
- **Skill `misloop`** (issue 20): `skills/misloop/SKILL.md`, besluit 129. De vorm van een verslag kan met een nieuwe versie van Claude Code veranderen: kijk `skills/misloop/claude-code.md` dan na.
- **Leerlus en maandronde** ([issue 11](https://github.com/fabcet/werkkader/issues/11)): `scripts/leerlus.py`, `scripts/oogst.py`, `scripts/maandronde.py`, skill `skills/oogst/SKILL.md`. Tak `voorstel/leerlus`, wacht op de merge van de eigenaar. De geplande taak "Maandronde van het werkkader" loopt vanaf 2027-01-02 en stopt met een melding zolang de skill niet op `main` staat. Nog te doen, elk in het eigen project: de geplande oogst van het huis, met `git config werkkader.oogst "het huis"`. De drie signalen van besluit 71 meldt de maandronde nog niet.
- `retro` uit de basis start alleen als de eigenaar ze typt. `misloop` geeft daarom een regel om te kopiëren.
