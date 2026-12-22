# Handoff

Stand op 2026-12-22. Open werk staat in de [issues](https://github.com/fabcet/werkkader/issues).

- **Clone van werkkader bijwerken bij sessiestart** (issues 14, 21, 22): laatste stap in `scripts/bijwerken.sh`, tests in `tests/test_werkplek.py`, uitleg in `README.md` onder Werkplek. Tak `voorstel/clone-bijwerken`, wacht op de merge van de eigenaar. Daarna trekt de eigenaar de clone één laatste keer met de hand bij (issue 14).
- **Proef met één sessie die in stukken laat bouwen en keuren** (issue 19): liep op issue 14. Het verslag en het advies staan als comment op issue 19; de eigenaar kiest overnemen, aanpassen of stoppen.
- **Hook tegen wat niet terug te draaien is**: `hooks/eenrichting.py`, besluit 130, gemerget. Bekend vals positief: een `;` vast achter het pad na `--body-file` maakt het bestand onleesbaar voor de hook.
- **Skill `misloop`** (issue 20): `skills/misloop/SKILL.md`, besluit 129, gemerget. De vorm van een verslag kan met een nieuwe versie van Claude Code veranderen: kijk `skills/misloop/claude-code.md` dan na.
- `retro` uit de basis start alleen als de eigenaar ze typt. `misloop` geeft daarom een regel om te kopiëren.
