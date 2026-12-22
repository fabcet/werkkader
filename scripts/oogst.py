#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""De wekelijkse oogst van één project zonder klanten: van kandidaat-les tot voorstel (besluiten 63, 88, 89, 93).

    oogst.py lijst <project>                                      de kandidaat-lessen van de vorige week, als JSON
    oogst.py voorstel <project> --oordelen <json> --tekst <md>    bundelt ze op voorstel/<project>/<jaar>-w<week>

<project> is de map van het repo. Het oogst alleen met `git config werkkader.oogst "<project in gewone woorden>"`,
bijvoorbeeld "het huis": dat is ook de bron van elke les (besluit 126). Een project met klanten zet dit nooit
(besluit 94). --week 2026-w50 haalt een gemiste week in.

De vorm van de oordelen staat bovenaan leerlus.py. Pusht alleen een nieuwe tak, nooit main. De tekst voor de PR komt in
--tekst; wat in het project blijft, staat alleen op stdout. Exitcode 2 bij een fout, dan is er geen tak.
"""
import dataclasses
import datetime
import json
import re
import sys

import leerlus


def week(tekst, vandaag):
    """(naam, maandag, maandag erna). Standaard de vorige week: die is volledig."""
    if tekst:
        m = re.fullmatch(r"(\d{4})-w(\d{2})", tekst)
        try:
            maandag = datetime.date.fromisocalendar(int(m[1]), int(m[2]), 1)
        except (TypeError, ValueError) as fout:
            raise leerlus.Fout(f"geen week: {tekst} (verwacht bijvoorbeeld 2026-w50)") from fout
    else:
        maandag = vandaag - datetime.timedelta(days=vandaag.weekday() + 7)
    jaar, nr, _ = maandag.isocalendar()
    return f"{jaar}-w{nr:02}", maandag, maandag + datetime.timedelta(days=7)


def bron_van(project):
    try:
        return leerlus.draai("git", "config", "--get", "werkkader.oogst", map_=project).strip()
    except leerlus.Fout as fout:
        raise leerlus.Fout("dit project oogst niet: git config werkkader.oogst ontbreekt") from fout


def werk(args):
    bron = bron_van(args.project)
    periode, van, tot = week(args.week, args.vandaag)
    repo = leerlus.gh("repo", "view", "--json", "nameWithOwner", map_=args.project)["nameWithOwner"]
    if repo.lower() in (r.lower() for r, _ in leerlus.klantprojecten()):
        raise leerlus.Fout("een project met klanten oogst niet: dat doet de maandronde (besluit 94)")
    lijst = leerlus.kandidaten(repo, bron, van, tot)
    if args.wat == "lijst":
        print(json.dumps({"periode": periode, "lessen": [dataclasses.asdict(k) for k in lijst]},
                         ensure_ascii=False, indent=2))
        return
    gehaald, gebleven = leerlus.toets(lijst, leerlus.lees_oordelen(args.oordelen)["lessen"])
    tak = f"voorstel/{leerlus.slug(bron)}/{periode}"
    with leerlus.werkboom(args.werkkader) as map_:
        delen = leerlus.verwerk_lessen(map_, gehaald, args.vandaag)
        if gebleven:
            delen["Blijft in het project"] = [f"- Aantal lessen dat de toets niet haalde: {len(gebleven)}."]
        gelukt = leerlus.dien_in(map_, tak, f"Oogst van {bron}, {periode}", delen, args.tekst, [repo])
    leerlus.toon_gebleven(gebleven)
    print(f"voorstel: {tak}" if gelukt else "geen voorstel: niets nieuws deze week")


if __name__ == "__main__":
    p = leerlus.parser(__doc__)
    p.add_argument("project")
    p.add_argument("--week")
    leerlus.opties(p)
    sys.exit(leerlus.start(p, werk))
