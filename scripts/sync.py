#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Vult de blokken tussen markers in AGENTS.md met de tekst uit afspraken/, en zet in .claude/settings.json wanneer een
gesprek zichzelf samenvat (besluit 146).

Gebruik: sync.py <repo>          schrijft de blokken, @AGENTS.md bovenaan CLAUDE.md en het venster in .claude/settings.json
         sync.py --check <repo>  meldt een verschil, exit 1, schrijft niets
Exit 2: <repo> is geen map. Exit 1 zonder --check: een blok zonder bestand in afspraken/, of onleesbare instellingen.
Marker: <!-- werkkader:begin NAAM --> ... <!-- werkkader:end NAAM -->
Zie docs/adr/0001-blokken-in-agents-md.md.
"""
import json
import pathlib
import re
import sys

BRON = pathlib.Path(__file__).resolve().parent.parent / "afspraken"
PATROON = re.compile(
    r"(?P<begin><!-- werkkader:begin (?P<naam>[\w-]+) -->\n)(?P<inhoud>.*?)(?P<eind><!-- werkkader:end (?P=naam) -->)",
    re.S,
)
LEEG = "<!-- werkkader:begin alle -->\n<!-- werkkader:end alle -->\n"
VERWIJZING = "@AGENTS.md"
# Het samenvatten start ongeveer 33.000 tokens onder dit venster, dus rond 162.000. Gemeten: scripts/context.py.
VENSTER = 195_000


class OnbekendBlok(Exception):
    pass


def lees(pad, anders):
    return pad.read_text(encoding="utf-8") if pad.exists() else anders


def nieuwe_agents(tekst):
    """(nieuwe tekst, verschillen)."""
    verschillen = []

    def vervang(m):
        bron = BRON / f"{m['naam']}.md"
        if not bron.exists():
            raise OnbekendBlok(m["naam"])
        nieuw = bron.read_text(encoding="utf-8")
        if nieuw != m["inhoud"]:
            verschillen.append(f"blok '{m['naam']}' in AGENTS.md")
        return m["begin"] + nieuw + m["eind"]

    return PATROON.sub(vervang, tekst), verschillen


def nieuwe_claude(tekst):
    """(nieuwe tekst, verschillen). Alleen de eerste regel telt; de rest blijft ongemoeid."""
    if tekst.splitlines()[:1] == [VERWIJZING]:
        return tekst, []
    return VERWIJZING + "\n" + ("\n" + tekst if tekst else ""), ["@AGENTS.md bovenaan CLAUDE.md"]


def nieuwe_instellingen(tekst):
    """(nieuwe tekst, verschillen). Andere sleutels blijven staan. ValueError: geen JSON-object."""
    data = json.loads(tekst or "{}")
    if not isinstance(data, dict):
        raise ValueError("geen JSON-object")
    if data.get("autoCompactWindow") == VENSTER:
        return tekst, []
    data["autoCompactWindow"] = VENSTER
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n", ["autoCompactWindow in .claude/settings.json"]


def schrijf(pad, oud, nieuw):
    if nieuw != oud or not pad.exists():
        pad.parent.mkdir(exist_ok=True)
        pad.write_text(nieuw, encoding="utf-8")


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    repo = pathlib.Path(args[0] if args else ".")
    if not repo.is_dir():
        print(f"werkkader: {repo} is geen map.", file=sys.stderr)
        return 2
    agents, claude, instellingen = repo / "AGENTS.md", repo / "CLAUDE.md", repo / ".claude" / "settings.json"
    oud_agents = lees(agents, LEEG)
    oud_claude = lees(claude, "")
    oud_instellingen = lees(instellingen, "")
    try:
        nieuw_agents, verschillen = nieuwe_agents(oud_agents)
    except OnbekendBlok as fout:
        print(f"werkkader: onbekend blok '{fout}' in {agents}: geen afspraken/{fout}.md.", file=sys.stderr)
        return 1
    try:
        nieuw_instellingen, verschillen_instellingen = nieuwe_instellingen(oud_instellingen)
    except ValueError as fout:
        print(f"werkkader: {instellingen} is niet te lezen: {fout}.", file=sys.stderr)
        return 1
    nieuw_claude, verschillen_claude = nieuwe_claude(oud_claude)
    verschillen += verschillen_claude + verschillen_instellingen
    if not agents.exists():
        verschillen.insert(0, "AGENTS.md ontbreekt")

    if check:
        for v in verschillen:
            print(f"werkkader: {v} in {repo} wijkt af van werkkader. Draai sync.py.", file=sys.stderr)
        return 1 if verschillen else 0
    schrijf(agents, oud_agents, nieuw_agents)
    schrijf(claude, oud_claude, nieuw_claude)
    schrijf(instellingen, oud_instellingen, nieuw_instellingen)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
