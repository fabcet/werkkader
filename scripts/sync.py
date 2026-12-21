#!/usr/bin/env python3
"""Vult de blokken tussen markers in AGENTS.md met de tekst uit afspraken/.

Gebruik: sync.py <repo>          schrijft de blokken en zet @AGENTS.md bovenaan CLAUDE.md
         sync.py --check <repo>  meldt een verschil, exit 1, schrijft niets
Exit 2: <repo> is geen map. Exit 1 zonder --check: een blok zonder bestand in afspraken/.
Marker: <!-- werkkader:begin NAAM --> ... <!-- werkkader:end NAAM -->
Zie docs/adr/0001-blokken-in-agents-md.md.
"""
import pathlib
import re
import sys

BRON = pathlib.Path(__file__).resolve().parent.parent / "afspraken"
PATROON = re.compile(
    r"(<!-- werkkader:begin (?P<naam>[\w-]+) -->\n)(?P<inhoud>.*?)(<!-- werkkader:end (?P=naam) -->)",
    re.S,
)
VERWIJZING = "@AGENTS.md\n"
LEEG = "<!-- werkkader:begin alle -->\n<!-- werkkader:end alle -->\n"


class OnbekendBlok(Exception):
    pass


def lees(pad, anders):
    return pad.read_text(encoding="utf-8") if pad.exists() else anders


def nieuwe_agents(tekst, verschil):
    def vervang(m):
        bron = BRON / f"{m['naam']}.md"
        if not bron.exists():
            raise OnbekendBlok(m["naam"])
        nieuw = bron.read_text(encoding="utf-8")
        if nieuw != m["inhoud"]:
            verschil.append(f"blok '{m['naam']}' in AGENTS.md")
        return m.group(1) + nieuw + m.group(4)

    return PATROON.sub(vervang, tekst)


def nieuwe_claude(tekst, verschil):
    if tekst.startswith(VERWIJZING):
        return tekst
    verschil.append("@AGENTS.md bovenaan CLAUDE.md")
    # Een verwijzing lager in het bestand gaat weg, met de lege regel erna: ze komt bovenaan.
    rest = re.sub(r"^@AGENTS\.md\n\n?", "", tekst, flags=re.M)
    return VERWIJZING + ("\n" + rest if rest else "")


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    repo = pathlib.Path(args[0] if args else ".")
    if not repo.is_dir():
        print(f"werkkader: {repo} is geen map.", file=sys.stderr)
        return 2
    agents, claude = repo / "AGENTS.md", repo / "CLAUDE.md"
    verschil = []
    if not agents.exists():
        verschil.append("AGENTS.md ontbreekt")
    oud_agents = lees(agents, LEEG)
    oud_claude = lees(claude, "")
    try:
        nieuw_agents = nieuwe_agents(oud_agents, verschil)
    except OnbekendBlok as fout:
        print(f"werkkader: onbekend blok '{fout}' in {agents}: geen afspraken/{fout}.md.", file=sys.stderr)
        return 1
    nieuw_claude = nieuwe_claude(oud_claude, verschil)

    if check:
        for v in verschil:
            print(f"werkkader: {v} in {repo} wijkt af van werkkader. Draai sync.py.", file=sys.stderr)
        return 1 if verschil else 0
    if nieuw_agents != oud_agents or not agents.exists():
        agents.write_text(nieuw_agents, encoding="utf-8")
    if nieuw_claude != oud_claude or not claude.exists():
        claude.write_text(nieuw_claude, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
