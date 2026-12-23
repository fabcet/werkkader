#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""De geheugensteun van een gesprek: wat na het samenvatten nog letterlijk moet kloppen (besluit 146).

Voor de hook hooks/geheugensteun.sh: leest zijn invoer op stdin en schrijft wat de agent te zien krijgt op stdout.
  SessionStart           het pad van de geheugensteun, en wat erin hoort
  SessionStart compact   de geheugensteun zelf, met de vraag om verder te werken
  PreCompact             wat de samenvatting letterlijk moet bewaren
Het bestand staat buiten git: ~/.local/state/werkkader/geheugensteun/<id van de sessie>.md. Alleen de agent schrijft erin.
Faalt open: zonder bruikbare invoer zwijgt het script, en het gesprek gaat door.
"""
import json
import os
import pathlib
import re
import sys

DELEN = ("de beslissingen van de eigenaar in eigen woorden, wat af is, wat rest, en welke vraag op de eigenaar wacht")
# Claude Code zet uitvoer boven 10.000 tekens in een bestand en toont alleen het begin.
MAXIMUM = 9_000

BEGIN = """Geheugensteun van dit gesprek: {pad}
Praat je met de eigenaar, houd ze dan bij tijdens het werk, met de tool Write of Edit: {delen}. Kort en letterlijk, zonder \
sleutels. Haalt het gesprek de grens op de context, dan vat het zichzelf samen en krijg je dit bestand terug. Een bouwer of \
keurder van een groot ticket gebruikt ze niet: die draagt over."""

NA = """Dit gesprek is net samengevat. Zeg dat in één regel, zonder vraag, en werk meteen verder aan wat rest. Wacht niet op \
de eigenaar, behalve voor wat zonder zijn antwoord niet kan. Een eerdere melding BIJWERKEN, AFRONDEN of TE-VOL van de hook contextgrens \
is hiermee voorbij: start daarvoor geen nieuwe sessie. Een bouwer of keurder van een groot ticket draagt wel over."""

INHOUD = """
De geheugensteun ({pad}) gaat voor op de samenvatting waar ze verschillen. Haal eruit wat intussen beantwoord of af is:

{inhoud}"""

TE_LANG = """
Lees {pad} voor je verder werkt: de geheugensteun is te lang om hier te tonen. Ze gaat voor op de samenvatting. Maak ze korter."""

LEEG = """
Er is nog geen geheugensteun. Praat je met de eigenaar, schrijf ze dan nu uit de samenvatting in {pad}: {delen}."""

SAMENVATTING = """Bewaar in de samenvatting letterlijk, in de woorden van het gesprek zelf: de beslissingen van de eigenaar, \
wat af is, wat rest, en elke vraag die nog op een antwoord van de eigenaar wacht. Zeg van een open vraag dat ze open is. \
Neem ook het pad over van de geheugensteun: {pad}"""


def pad_van(sessie: str) -> pathlib.Path:
    if not re.fullmatch(r"[\w-]+", sessie):
        raise ValueError("geen id van een sessie")
    staat = os.environ.get("XDG_STATE_HOME") or pathlib.Path.home() / ".local" / "state"
    return pathlib.Path(staat) / "werkkader" / "geheugensteun" / f"{sessie}.md"


def tekst(invoer: dict) -> str:
    pad = pad_van(invoer["session_id"])
    if invoer["hook_event_name"] == "PreCompact":
        return SAMENVATTING.format(pad=pad)
    pad.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if invoer["source"] != "compact":
        return BEGIN.format(pad=pad, delen=DELEN)
    inhoud = pad.read_text(encoding="utf-8") if pad.exists() else ""
    if not inhoud.strip():
        return NA + LEEG.format(pad=pad, delen=DELEN)
    if len(inhoud) > MAXIMUM - len(NA) - len(INHOUD):
        return NA + TE_LANG.format(pad=pad)
    return NA + INHOUD.format(pad=pad, inhoud=inhoud)


if __name__ == "__main__":
    try:
        print(tekst(json.load(sys.stdin)))
    except Exception as fout:
        print(f"geheugensteun: overgeslagen: {fout!r}", file=sys.stderr)
