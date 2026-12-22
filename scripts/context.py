#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Hoe vol zit het geheugen van een sessie of agent, en is hij klaar? Uit zijn verslag (besluit 132).

    context.py meten <wie>...              één regel per verslag
    context.py wachten <wie> [--gemeld]    wacht tot er iets te doen is, dan één regel

<wie> is `zelf` (deze sessie), het id van een sessie of agent, of het pad van een verslag.

De regel begint met een woord:
  meten    OK, AFRONDEN (vanaf 150.000) of TE-VOL (vanaf 180.000)
  wachten  KLAAR      de agent gaf zijn werk terug
           AFRONDEN   de grens is gehaald: vraag hem af te ronden en wacht verder met --gemeld
           TE-VOL     de bovengrens is gehaald: laat hem meteen stoppen
           GESTOPT    een fout van buiten, zoals een gebruikslimiet: het werk is niet af
           STIL       al --stil seconden niets nieuws in het verslag: ga kijken
           BEZIG      --duur is om: start het script opnieuw

`hoogste` is de zwaarste beurt: de invoer, ook uit de cache, plus de uitvoer. `som` telt elke beurt op en dus de
cache telkens opnieuw: dat is geen kost. Exitcode 0 met een antwoord, 2 als er niets te meten valt.
De vorm van een verslag: skills/misloop/claude-code.md.
"""

import argparse
import json
import os
import pathlib
import sys
import time

AFRONDEN = 150_000
MAXIMUM = 180_000
VELDEN = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
# Een agent in de achtergrond eindigt meestal hiermee, en niet met end_turn.
TERUGGAVE = "SubagentHandback"


class Fout(Exception):
    pass


def zoek(wie: str) -> pathlib.Path:
    """Het pad van een verslag. Een pad mag nog ontbreken: een agent die net start, heeft er nog geen."""
    if wie == "zelf":
        wie = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        if not wie:
            raise Fout("het id van deze sessie is niet gekend: geef het pad van het verslag")
    if "/" in wie or "." in wie:
        return pathlib.Path(wie)
    thuis = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude")
    gevonden = [p for p in (thuis / "projects").rglob("*.jsonl") if p.stem in (wie, f"agent-{wie}")]
    if not gevonden:
        raise Fout(f"geen verslag voor {wie}")
    # Met Remote Control schrijft het programma elk verslag twee keer, met hetzelfde id.
    return max(gevonden, key=lambda p: p.stat().st_mtime)


def lees(pad: pathlib.Path) -> list[dict]:
    """De regels van het verslag. Een halve regel telt niet: het programma schrijft misschien nog."""
    regels = []
    with open(pad, encoding="utf-8", errors="replace") as f:
        for regel in f:
            try:
                d = json.loads(regel)
            except ValueError:
                continue
            if isinstance(d, dict):
                regels.append(d)
    return regels


def beurten(regels: list[dict]) -> list[int]:
    """Tokens per beurt. Een beurt staat op meerdere regels met hetzelfde id en telt één keer."""
    per_id: dict[str, int] = {}
    for nr, d in enumerate(regels):
        bericht = d.get("message")
        gebruik = bericht.get("usage") if isinstance(bericht, dict) else None
        if not isinstance(gebruik, dict):
            continue
        tokens = sum(gebruik.get(v) or 0 for v in VELDEN)
        if tokens:
            sleutel = bericht.get("id") or f"regel {nr}"
            per_id[sleutel] = max(per_id.get(sleutel, 0), tokens)
    return list(per_id.values())


def _blokken(d: dict, soort: str) -> list[dict]:
    inhoud = d["message"].get("content")
    return [b for b in inhoud if isinstance(b, dict) and b.get("type") == soort] if isinstance(inhoud, list) else []


def einde(regels: list[dict]) -> str | None:
    """KLAAR, GESTOPT of None (nog bezig). Alleen de laatste regel van het gesprek telt: krijgt een agent na zijn
    einde een nieuw bericht, dan werkt hij weer."""
    gesprek = [d for d in regels if d.get("type") in ("user", "assistant") and isinstance(d.get("message"), dict)]
    if not gesprek:
        return None
    laatste = gesprek[-1]
    if laatste["type"] == "assistant":
        if laatste.get("isApiErrorMessage"):
            return "GESTOPT"
        reden = laatste["message"].get("stop_reason")
        return "KLAAR" if reden == "end_turn" else "GESTOPT" if reden in ("max_tokens", "refusal") else None
    teruggaven = {b.get("id") for d in gesprek if d["type"] == "assistant"
                  for b in _blokken(d, "tool_use") if b.get("name") == TERUGGAVE}
    gelukt = [b for b in _blokken(laatste, "tool_result") if b.get("tool_use_id") in teruggaven and not b.get("is_error")]
    return "KLAAR" if gelukt else None


def stand(hoogste: int, args) -> str:
    return "TE-VOL" if hoogste >= args.maximum else "AFRONDEN" if hoogste >= args.afronden else "OK"


def regel(woord: str, pad: pathlib.Path, per_beurt: list[int]) -> str:
    return f"{woord} {pad.stem} hoogste={max(per_beurt, default=0)} som={sum(per_beurt)} beurten={len(per_beurt)}"


def meten(args) -> int:
    code = 0
    for wie in args.wie:
        try:
            pad = zoek(wie)
            per_beurt = beurten(lees(pad))
            if not per_beurt:
                raise Fout(f"geen enkele beurt in {pad}")
        except (OSError, Fout) as fout:
            print(f"context: niet gemeten: {fout}", file=sys.stderr)
            code = 2
            continue
        print(regel(stand(max(per_beurt), args), pad, per_beurt))
    return code


def wachten(args) -> int:
    start = time.time()
    pad = None
    while True:
        try:
            pad = pad or zoek(args.wie)
            regels, gewijzigd = lees(pad), pad.stat().st_mtime
        except (OSError, Fout) as fout:
            # Net gestart: het verslag kan nog komen. Blijft het weg, dan is dat stilte.
            regels, gewijzigd, reden = [], start, fout
        else:
            reden = None
        per_beurt = beurten(regels)
        vol = stand(max(per_beurt, default=0), args)
        woord = einde(regels)
        if not woord and (vol == "TE-VOL" or vol == "AFRONDEN" and not args.gemeld):
            woord = vol
        if not woord and time.time() - max(gewijzigd, start if reden else 0) >= args.stil:
            woord = "STIL"
        if not woord and time.time() - start >= args.duur:
            woord = "BEZIG"
        if woord:
            if reden:
                print(f"context: geen verslag: {reden}", file=sys.stderr)
            print(regel(woord, pad or pathlib.Path(args.wie), per_beurt))
            return 2 if reden else 0
        time.sleep(args.tussen)


def main() -> int:
    grenzen = argparse.ArgumentParser(add_help=False)
    grenzen.add_argument("--afronden", type=int, default=AFRONDEN)
    grenzen.add_argument("--maximum", type=int, default=MAXIMUM)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    m = sub.add_parser("meten", parents=[grenzen])
    m.add_argument("wie", nargs="+")
    m.set_defaults(doe=meten)
    w = sub.add_parser("wachten", parents=[grenzen])
    w.add_argument("wie")
    w.add_argument("--gemeld", action="store_true", help="de agent weet al dat hij moet afronden")
    w.add_argument("--stil", type=float, default=600)
    w.add_argument("--duur", type=float, default=540, help="onder de 10 minuten die een opdracht mag duren")
    w.add_argument("--tussen", type=float, default=5)
    w.set_defaults(doe=wachten)
    args = p.parse_args()
    return args.doe(args)


if __name__ == "__main__":
    sys.exit(main())
