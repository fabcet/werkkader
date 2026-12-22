#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""De maandronde op de werkplek van het werkkader (besluiten 68, 90, 94, 99, 113, 115).

    maandronde.py lijst                                    wat er deze maand te doen is, als JSON
    maandronde.py voorstel --oordelen <json> --tekst <md>  bundelt alles op voorstel/maandronde/<jaar>-<maand>

Lijst geeft: de kandidaat-lessen van projecten met klanten uit de vorige maand, een nieuwe versie van de basis die de
rijptijd haalt, de best practices voor "Herbekijken", de skills die een tool noemen die maar één agent kent, en de
bestaande lessen (om te zien wat twee projecten delen). --maand 2026-11 haalt een gemiste maand in.

De projecten met klanten staan buiten git, in ~/.config/werkkader/klantprojecten (of $WERKKADER_KLANTPROJECTEN), één
per regel: `eigenaar/repo = een praktijk`. Rechts staat de bron zoals ze openbaar wordt. Zonder bestand zijn er geen.

De vorm van de oordelen staat bovenaan leerlus.py. Is er een nieuwe basis, dan staat er ook "basis": wat er verandert
en waar het botst met de eigen laag, in gewone woorden. Pusht alleen een nieuwe tak, nooit main. Exitcode 2 bij een fout.
"""
import dataclasses
import datetime
import json
import os
import pathlib
import re
import sys

import leerlus

RIJPTIJD = 14  # dagen, besluit 115
HERBEKIJKEN = 31  # dagen, 1 maand: besluit 68
BASIS = "mattpocock-skills"
CATALOGUS = ".claude-plugin/marketplace.json"
# Tools die alleen Claude Code kent (besluit 113). `Read`, `Write` en `Edit` alleen als los woord met hoofdletter.
TOOLS = re.compile(
    r"\b(Claude Code|subagents?|Bash|Read|Write|Edit|MultiEdit|Grep|Glob|Agent|Task|Skill-tool|WebFetch|WebSearch"
    r"|AskUserQuestion|TodoWrite|NotebookEdit|mcp__\w+|subagent_type|allowed-tools)\b"
)


def maand(tekst, vandaag):
    """(naam, eerste dag, eerste dag van de maand erna). Standaard de vorige maand: die is volledig."""
    if tekst:
        try:
            van = datetime.date.fromisoformat(f"{tekst}-01")
        except ValueError as fout:
            raise leerlus.Fout(f"geen maand: {tekst} (verwacht bijvoorbeeld 2026-11)") from fout
    else:
        van = (vandaag.replace(day=1) - datetime.timedelta(days=1)).replace(day=1)
    return f"{van:%Y-%m}", van, (van + datetime.timedelta(days=31)).replace(day=1)


def klantprojecten():
    pad = pathlib.Path(os.environ.get("WERKKADER_KLANTPROJECTEN")
                       or pathlib.Path.home() / ".config/werkkader/klantprojecten")
    if not pad.exists():
        return []
    uit = []
    for nr, regel in enumerate(pad.read_text(encoding="utf-8").splitlines(), 1):
        if not regel.strip() or regel.startswith("#"):
            continue
        m = re.fullmatch(r"\s*([\w.-]+/[\w.-]+)\s*=\s*(.+?)\s*", regel)
        if not m:
            raise leerlus.Fout(f"klantprojecten, regel {nr}: verwacht `eigenaar/repo = een praktijk`")
        uit.append(m.groups())
    return uit


def versie(tag):
    m = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(map(int, m.groups())) if m else None


def nieuwe_basis(map_, vandaag):
    """De hoogste versie die nieuwer is dan de vastgezette en de rijptijd haalt, of None."""
    tekst = (map_ / CATALOGUS).read_text(encoding="utf-8")
    plugin = next(p for p in json.loads(tekst)["plugins"] if p["name"] == BASIS)
    repo = re.fullmatch(r"https://github\.com/(.+?)(?:\.git)?", plugin["source"]["url"])[1]
    nu = re.search(r"(v\d+\.\d+\.\d+) \(\d{4}-\d{2}-\d{2}\)", plugin["description"])
    if not nu:
        raise leerlus.Fout(f"{CATALOGUS}: de versie van {BASIS} staat niet als `v1.2.3 (jjjj-mm-dd)` in description")
    rijp = vandaag - datetime.timedelta(days=RIJPTIJD)
    kandidaten = []
    for r in leerlus.gh("api", f"repos/{repo}/releases?per_page=100"):
        v = versie(r["tag_name"])
        if v and v > versie(nu[1]) and not r["draft"] and not r["prerelease"]:
            datum = leerlus.datum_in_belgie(r["published_at"])
            if datum <= rijp:
                kandidaten.append((v, r["tag_name"], datum))
    for _, tag, datum in sorted(kandidaten, reverse=True):
        commit = leerlus.gh("api", f"repos/{repo}/commits/{tag}")
        # Een tag kan na de uitgave naar een nieuwe commit verhuizen: ook de commit moet rijp zijn.
        if leerlus.datum_in_belgie(commit["commit"]["committer"]["date"]) <= rijp:
            return {"oud": nu[1], "nieuw": tag, "datum": str(datum), "oude_sha": plugin["source"]["sha"],
                    "sha": commit["sha"], "vergelijk": f"https://github.com/{repo}/compare/{nu[1]}...{tag}",
                    "oude_vermelding": nu[0]}
    return None


def zet_basis(map_, basis):
    pad = map_ / CATALOGUS
    tekst = pad.read_text(encoding="utf-8")
    pad.write_text(tekst.replace(basis["oude_sha"], basis["sha"])
                   .replace(basis["oude_vermelding"], f"{basis['nieuw']} ({basis['datum']})"), encoding="utf-8")


def skills_met_tool(map_):
    uit = {}
    for skill in sorted((map_ / "skills").glob("*/SKILL.md")):
        if gevonden := sorted(set(TOOLS.findall(skill.read_text(encoding="utf-8")))):
            uit[skill.parent.name] = gevonden
    return uit


def te_herbekijken(map_, vandaag):
    return [les for les in leerlus.lees_lessen(map_) if (vandaag - les.datum).days >= HERBEKIJKEN]


def werk(args):
    periode, van, tot = maand(args.maand, args.vandaag)
    lijst = [k for repo, bron in klantprojecten() for k in leerlus.kandidaten(repo, bron, van, tot)]
    with leerlus.werkboom(args.werkkader) as map_:
        basis, skills = nieuwe_basis(map_, args.vandaag), skills_met_tool(map_)
        if args.wat == "lijst":
            print(json.dumps({
                "periode": periode, "lessen": [dataclasses.asdict(k) for k in lijst], "basis": basis, "skills": skills,
                "herbekijken": [les.titel for les in te_herbekijken(map_, args.vandaag)],
                "bestaand": [{"titel": les.titel, "bron": les.bron} for les in leerlus.lees_lessen(map_)],
            }, ensure_ascii=False, indent=2))
            return
        oordelen = leerlus.lees_oordelen(args.oordelen)
        gehaald, gebleven = leerlus.toets(lijst, oordelen["lessen"])
        delen = leerlus.verwerk_lessen(map_, gehaald, args.vandaag)
        if basis:
            uitleg = oordelen.get("basis")
            if not isinstance(uitleg, str) or not uitleg.strip():
                raise leerlus.Fout(f'nieuwe basis {basis["nieuw"]}: zet in "basis" wat er verandert en waar het botst')
            zet_basis(map_, basis)
            delen["Nieuwe versie van de basis"] = [
                f"Van {basis['oud']} naar {basis['nieuw']} ({basis['datum']}): {basis['vergelijk']}", "", uitleg.strip()]
        # Na de lessen: wat deze maand bevestigd is, hoeft niemand te herbekijken.
        oud = te_herbekijken(map_, args.vandaag)
        if oud:
            delen["Herbekijken"] = [
                "Een maand niet bevestigd. Wil je er een weg, zeg het op de PR. Zonder antwoord blijft ze staan, met "
                "een nieuwe datum.", "", *(f"- **{les.titel}** In `best-practices/{les.bestand.name}`, laatst "
                                           f"bevestigd op {les.datum}." for les in oud)]
        for les in oud:
            leerlus.bevestig(les, args.vandaag)
        if skills:
            delen["Skills met een tool van één agent"] = [f"- `{s}`: {', '.join(t)}." for s, t in skills.items()]
        tak = f"voorstel/maandronde/{periode}"
        gelukt = leerlus.dien_in(map_, tak, f"Maandronde {periode}", delen, args.tekst)
    leerlus.toon_gebleven(gebleven)
    for skill, tools in skills.items():
        print(f"skill {skill} noemt een tool van één agent: {', '.join(tools)}")
    print(f"voorstel: {tak}" if gelukt else "geen voorstel: niets nieuws deze maand")


if __name__ == "__main__":
    p = leerlus.parser(__doc__)
    p.add_argument("--maand")
    leerlus.opties(p)
    sys.exit(leerlus.start(p, werk))
