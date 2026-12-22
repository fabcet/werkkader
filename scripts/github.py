#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Zet een tekst op GitHub, maar pas na de woordcontrole over de tekst, de titel en de labels.

    github.py issue create  --titel <titel> --tekst <bestand> [--label <label>]... [--parent <nummer>]
    github.py issue comment <nummer> --tekst <bestand>
    github.py issue edit    <nummer> [--titel <titel>] [--tekst <bestand>]
    github.py pr create     --titel <titel> --tekst <bestand> [--base <tak>] [--head <tak>] [--draft]
    github.py pr comment    <nummer> --tekst <bestand>
    github.py pr edit       <nummer> [--titel <titel>] [--tekst <bestand>]

Draai het in het repo waar de tekst komt: de controle neemt de lijst van dat repo mee. Lukt de controle niet, dan gaat
er niets naar GitHub. Een issue en een comment hebben het merkteken nodig (GLOSSARY.md); de hook van de plugin leest
alleen een gewone `gh`, dus dit script kijkt het zelf na.

Exitcode 0 als het op GitHub staat, 1 als het script weigert, anders die van gh.
"""

import argparse
import pathlib
import subprocess
import sys

HOOKS = pathlib.Path(__file__).resolve().parent.parent / "hooks"
MERKTEKEN = "> *Door Claude, in een sessie.*"


def weiger(reden: str) -> int:
    print(f"github: {reden}. Er is niets geplaatst.", file=sys.stderr)
    return 1


def schoon(tekst: str) -> bool:
    """Dezelfde controle als bij een commit, met dezelfde lijsten. Alleen exitcode 0 telt als schoon."""
    opdracht = 'hooks=$1; . "$hooks/woorden.sh" && woordcontrole "tekst voor GitHub"'
    try:
        uit = subprocess.run(["sh", "-c", opdracht, "sh", str(HOOKS)], input=tekst.encode("utf-8"), timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return uit.returncode == 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("soort", choices=["issue", "pr"])
    p.add_argument("wat", choices=["create", "comment", "edit"])
    p.add_argument("nummer", nargs="?", type=int)
    p.add_argument("--titel")
    p.add_argument("--tekst", type=pathlib.Path)
    p.add_argument("--label", action="append", default=[])
    p.add_argument("--parent", type=int, help="maakt een sub-issue onder dit issue")
    p.add_argument("--base")
    p.add_argument("--head")
    p.add_argument("--draft", action="store_true")
    a = p.parse_args()

    if (a.nummer is None) != (a.wat == "create"):
        return weiger("een nummer hoort bij comment en edit, niet bij create")
    if a.wat == "create" and not (a.titel and a.tekst) or a.wat == "comment" and not a.tekst:
        return weiger("de titel of de tekst ontbreekt")
    if a.wat == "comment" and a.titel or a.wat == "edit" and not (a.titel or a.tekst):
        return weiger("geef bij edit een titel of een tekst, en bij comment alleen een tekst")
    if (a.label or a.parent is not None) and (a.soort, a.wat) != ("issue", "create"):
        return weiger("label en parent kunnen alleen bij issue create")
    if (a.base or a.head or a.draft) and (a.soort, a.wat) != ("pr", "create"):
        return weiger("base, head en draft kunnen alleen bij pr create")

    tekst = None
    if a.tekst:
        try:
            tekst = a.tekst.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as fout:
            return weiger(f"de tekst is niet leesbaar ({type(fout).__name__})")
        if not tekst.strip():
            return weiger("de tekst is leeg")
        if (a.soort == "issue" or a.wat == "comment") and MERKTEKEN not in tekst.splitlines():
            return weiger(f"het merkteken ontbreekt: zet onderaan de regel '{MERKTEKEN}'")

    los = [w for w in (a.titel, a.base, a.head, *a.label) if w]
    if not schoon("\n".join([*los, tekst or ""])):
        return weiger("de woordcontrole vond een verboden woord of lukte niet")

    opdracht = ["gh", a.soort, a.wat] + ([str(a.nummer)] if a.nummer is not None else [])
    for optie, waarde in [("title", a.titel), ("parent", a.parent), ("base", a.base), ("head", a.head), *(("label", w) for w in a.label)]:
        if waarde:
            opdracht.append(f"--{optie}={waarde}")
    if a.draft:
        opdracht.append("--draft")
    if tekst is not None:
        # Via stdin: zo gaat precies de tekst mee die nagekeken is, ook als het bestand intussen verandert.
        opdracht.append("--body-file=-")
    try:
        return subprocess.run(opdracht, input=(tekst or "").encode("utf-8")).returncode
    except OSError as fout:
        return weiger(f"gh start niet ({type(fout).__name__})")


if __name__ == "__main__":
    sys.exit(main())
