#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Woordcontrole: weigert een verboden woord als los woord, laat het toe binnen een id.

    printf '%s\\n' "<tekst>" | VERBODEN_WOORDEN=<lijst>[:<lijst>...] scripts/woordcontrole.py

Leest de tekst op stdin en de woorden uit elke lijst in $VERBODEN_WOORDEN (gescheiden door `:`).
Elke lijst moet leesbaar zijn. Exitcode 0 zonder treffer, 1 met een treffer, 2 als de controle niet
lukt (geen lijst, geen geldig woord, leesfout). Faalt gesloten. Op stderr staat alleen een aantal,
nooit een woord: deze uitvoer kan in een log of bij de API belanden.

Een los woord: niet voorafgegaan door een letter, cijfer, `_` of `.`, niet gevolgd door een letter,
cijfer of `_`. Zo blijft `person.<naam>` toegelaten. Voorbeelden: tests/woordcontrole-voorbeelden.json.
"""

import os
import re
import sys


def geldige_woorden(regels: list[str]) -> list[str]:
    """Alleen regels met een letter en zonder stuurtekens (zoals een pijltjestoets) tellen als verboden woord."""
    woorden = (regel.strip() for regel in regels)
    return [w for w in woorden if w.isprintable() and any(c.isalpha() for c in w)]


def _patroon(woorden: list[str]) -> re.Pattern | None:
    woorden = sorted(set(woorden), key=len, reverse=True)
    if not woorden:
        return None
    alternatief = "|".join(re.escape(w) for w in woorden)
    return re.compile(rf"(?<![\w.])(?:{alternatief})(?!\w)", re.IGNORECASE)


def treffers(tekst: str, woorden: list[str]) -> int:
    """Aantal regels van `tekst` met een verboden woord."""
    patroon = _patroon(woorden)
    if patroon is None:
        return 0
    return sum(1 for regel in tekst.splitlines() if patroon.search(regel))


def main() -> int:
    lijsten = [p for p in os.environ.get("VERBODEN_WOORDEN", "").split(os.pathsep) if p]
    if not lijsten:
        print("woordcontrole: geen lijst ($VERBODEN_WOORDEN is leeg).", file=sys.stderr)
        return 2
    regels: list[str] = []
    try:
        for lijst in lijsten:
            with open(lijst, encoding="utf-8") as f:
                regels += f.read().splitlines()
        tekst = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    except (OSError, UnicodeDecodeError) as fout:
        print(f"woordcontrole: lijst of tekst niet leesbaar ({type(fout).__name__}).", file=sys.stderr)
        return 2
    woorden = geldige_woorden(regels)
    weggelaten = sum(1 for r in regels if r.strip()) - len(woorden)
    if weggelaten:
        print(f"woordcontrole: {weggelaten} regel(s) in de lijst weggelaten (geen letter of een stuurteken).",
              file=sys.stderr)
    if not woorden:
        print("woordcontrole: geen geldig woord in de lijst.", file=sys.stderr)
        return 2
    n = treffers(tekst, woorden)
    if n:
        print(f"woordcontrole: verboden woord in {n} regel(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
