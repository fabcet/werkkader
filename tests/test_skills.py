"""skills/ en best-practices/: elk bestand is bereikbaar, elke les heeft een bron, geen tool van één agent."""
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
LESSEN = sorted((REPO / "best-practices").glob("*.md"))
SKILLS = sorted((REPO / "skills").glob("*/SKILL.md"))
WIJZER = REPO / "skills" / "best-practices" / "SKILL.md"
# Tools die alleen Claude Code kent (besluit 113). `Read`, `Write` en `Edit` alleen als los woord met hoofdletter.
TOOLS = re.compile(
    r"\b(Claude Code|subagents?|Bash|Read|Write|Edit|MultiEdit|Grep|Glob|Agent|Task|Skill-tool|WebFetch|WebSearch"
    r"|AskUserQuestion|TodoWrite|NotebookEdit|mcp__\w+|subagent_type|allowed-tools)\b"
)


def test_de_wijzer_en_de_map_zijn_gelijk():
    paden = re.findall(r"`(\.\./[^`]+)`", WIJZER.read_text(encoding="utf-8"))
    assert LESSEN
    assert sorted((WIJZER.parent / p).resolve() for p in paden) == LESSEN


def test_elke_les_heeft_een_bron_en_een_datum():
    vorm = re.compile(r"Bron: [^.,#/]+, \d{4}-\d{2}\. Laatst bevestigd: \d{4}-\d{2}-\d{2}\.$")
    for bestand in LESSEN:
        lessen = [r for r in bestand.read_text(encoding="utf-8").splitlines() if r.startswith("- ")]
        assert lessen, bestand.name
        for les in lessen:
            assert vorm.search(les), f"{bestand.name}: {les[:60]}"


def test_elke_skill_heeft_haar_naam_en_een_beschrijving():
    assert SKILLS
    for skill in SKILLS:
        kop = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", skill.read_text(encoding="utf-8"))
        assert kop and kop.group(1) == skill.parent.name, skill


def test_een_skill_noemt_geen_tool_van_een_agent():
    for skill in SKILLS:
        assert not TOOLS.findall(skill.read_text(encoding="utf-8")), skill


def test_elk_bestand_naast_een_skill_is_bereikbaar():
    for skill in SKILLS:
        links = set(re.findall(r"\]\(([^)]+)\)", skill.read_text(encoding="utf-8")))
        naast = {str(p.relative_to(skill.parent)) for p in skill.parent.rglob("*") if p.is_file()} - {"SKILL.md"}
        assert links == naast, skill
