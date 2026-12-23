#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Hoe vol zit het geheugen van een sessie of agent, en is hij klaar? Uit zijn verslag (besluit 146).

    context.py meten <wie>...              één regel per verslag
    context.py wachten <wie> [--gemeld]    wacht tot er iets te doen is, dan één regel
    context.py melden                      voor de hook contextgrens: leest zijn invoer op stdin, meldt elke grens die gehaald is,
                                           en in een gesprek al vanaf 110.000 BIJWERKEN: de geheugensteun

<wie> is `zelf` (de sessie of agent die dit script start), het id van een sessie of agent, of het pad van een verslag.
Schrijf `meten zelf` letterlijk in de opdracht en draai ze in de voorgrond: daaraan herkent het script je eigen verslag.

De regel begint met een woord:
  meten    OK, AFRONDEN (vanaf 150.000) of TE-VOL (vanaf 180.000)
  wachten  KLAAR      de agent gaf zijn werk terug
           AFRONDEN   de grens is gehaald: vraag hem af te ronden en wacht verder met --gemeld
           TE-VOL     de bovengrens is gehaald: laat hem meteen stoppen
           GESTOPT    onderbroken, of een fout van buiten, zoals een gebruikslimiet: het werk is niet af
           STIL       al --stil seconden niets nieuws in het verslag: ga kijken
           BEZIG      --duur is om: start het script opnieuw

`hoogste` is de zwaarste beurt: de invoer, ook uit de cache, plus de uitvoer. `som` telt elke beurt op en dus de
cache telkens opnieuw: dat is geen kost. `melden` kijkt alleen naar de laatste beurt: na een
samenvatting is de context weer kleiner. Exitcode 0 met een antwoord, 2 als er niets te meten valt.
De vorm van een verslag: skills/misloop/claude-code.md.
"""

import argparse
import json
import os
import pathlib
import re
import sys
import tempfile
import time

import geheugensteun

# Het samenvatten start al kort na 150.000 (scripts/sync.py). In een proef las een gesprek 20.000 tokens per beurt: de
# melding op 150.000 kwam dan te laat om de geheugensteun nog bij te werken.
BIJWERKEN = 110_000
# Zo lang wacht de hook op de laatste beurt in het verslag. hooks/hooks.json geeft hem 10 seconden.
WACHT_OP_BEURT = 3.0
AFRONDEN = 150_000
MAXIMUM = 180_000
VELDEN = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
# Een agent in de achtergrond eindigt meestal hiermee, en niet met end_turn.
TERUGGAVE = "SubagentHandback"
ONDERBROKEN = "[Request interrupted by user"
HERKOMST = (" Deze melding komt van de hook contextgrens van het werkkader, op vraag van de eigenaar. De grens geldt voor "
            "elke sessie en elke agent, ook als je opdracht ze niet noemt.")
MELDING = {
    "AFRONDEN": "je context staat op {nu} tokens, de grens om af te ronden is {afronden}. Maak alleen af wat halfweg "
                "is en begin niets nieuws. Bewaar je werk, schrijf op wat af is en wat rest, en draag over aan een "
                "verse sessie of agent. Kom nooit boven {maximum}." + HERKOMST,
    "TE-VOL": "je context staat op {nu} tokens, boven de bovengrens van {maximum}. Stop nu: bewaar je werk, schrijf "
              "op wat rest en draag over. Begin niets meer." + HERKOMST,
}
# Een sessie kan een gesprek met de eigenaar zijn, of een bouwer, keurder of hoofdsessie. Dat weet alleen zijzelf.
MELDING_SESSIE = {
    "BIJWERKEN": "je context staat op {nu} tokens. Praat je met de eigenaar: werk nu, voor al de rest, de geheugensteun bij "
                 "in {pad}: " + geheugensteun.DELEN + ". Werk daarna gewoon door en meld dit niet. Voor een bouwer, een "
                 "keurder of de hoofdsessie van een groot ticket verandert er niets." + HERKOMST,
    "AFRONDEN": "je context staat op {nu} tokens, vanaf {afronden} hoort alles bewaard te zijn. Praat je met de eigenaar: "
                "werk nu, voor al de rest, de geheugensteun bij in {pad}: " + geheugensteun.DELEN + ". Bewaar ook je "
                "werk, en werk daarna gewoon door: het gesprek vat zichzelf straks samen, voor {maximum}. Draag niet over "
                "en vraag de eigenaar niets. Ben je een bouwer, een keurder of de hoofdsessie van een groot ticket: maak "
                "alleen af wat halfweg is, schrijf op wat af is en wat rest, en draag over aan een verse." + HERKOMST,
    "TE-VOL": "je context staat op {nu} tokens, boven de bovengrens van {maximum}: het gesprek is niet samengevat. Begin "
              "niets meer en bewaar je werk. Praat je met de eigenaar: werk de geheugensteun bij in {pad}, start zelf een "
              "nieuw gesprek met de tool create_session, met de inhoud van de geheugensteun en het pad van je worktree "
              "in de opdracht, en geef de eigenaar de link in één regel. Kijk daarna met get_session: blijft het op "
              "PENDING staan, dan zit de werkplek vol. Zeg dan dat het nieuwe gesprek vanzelf begint zodra de eigenaar "
              "een gesprek afsluit dat klaar is. Lukt create_session niet, zeg dat dan, met de geheugensteun klaar om te "
              "kopiëren. Werk er na de overdracht niet meer aan. Ben je een bouwer, een keurder of de hoofdsessie van een "
              "groot ticket: stop nu, schrijf op wat rest en draag over." + HERKOMST,
}
ZELF = re.compile(r"\b(?:meten|wachten)\b[^\n]*\bzelf\b")


class Fout(Exception):
    pass


def zoek(wie: str) -> pathlib.Path:
    """Het pad van een verslag. Een pad mag nog ontbreken: een agent die net start, heeft er nog geen."""
    if wie == "zelf":
        wie = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        if not wie:
            raise Fout("het id van deze sessie is niet gekend: geef het pad van het verslag")
        wie = eigen(wie)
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
    if any(str(b.get("text", "")).startswith(ONDERBROKEN) for b in _blokken(laatste, "text")):
        return "GESTOPT"
    teruggaven = {b.get("id") for d in gesprek if d["type"] == "assistant"
                  for b in _blokken(d, "tool_use") if b.get("name") == TERUGGAVE}
    gelukt = [b for b in _blokken(laatste, "tool_result") if b.get("tool_use_id") in teruggaven and not b.get("is_error")]
    return "KLAAR" if gelukt else None


def vraagt_zelf(regels: list[dict]) -> bool:
    """Loopt in de laatste beurt van dit verslag een opdracht die `zelf` vraagt, nog zonder uitvoer?"""
    gesprek = [d for d in regels if d.get("type") in ("user", "assistant") and isinstance(d.get("message"), dict)]
    laatste = next((d["message"].get("id") for d in reversed(gesprek) if d["type"] == "assistant"), None)
    klaar = {b.get("tool_use_id") for d in gesprek if d["type"] == "user" for b in _blokken(d, "tool_result")}
    return any(b.get("id") not in klaar and ZELF.search(str((b.get("input") or {}).get("command", "")))
               for d in gesprek if d["type"] == "assistant" and d["message"].get("id") == laatste
               for b in _blokken(d, "tool_use"))


def verslagen_van_agents(hoofd: pathlib.Path, sessie: str) -> list[pathlib.Path]:
    """Een verslag kan ook in de map remote-control van de sessie staan: zoek de agents vanaf het project."""
    project = next((p for p in hoofd.parents if p.parent.name == "projects"), hoofd.parent)
    return list((project / sessie).rglob("agent-*.jsonl"))


def eigen(sessie: str) -> str:
    """Het id van wie dit script start. Een agent krijgt in zijn omgeving het id van de sessie boven hem, dus dat id
    alleen volstaat niet. Zonder agents is het de sessie; anders wie nu `zelf` vraagt. Staat die vraag nog niet in een
    verslag, zoals met een tweede opdracht in hetzelfde bericht, dan is het de enige die nog werkt. Niet zeker: een fout."""
    agents = {p.stem.removeprefix("agent-") for p in verslagen_van_agents(zoek(sessie), sessie)}
    if not agents:
        return sessie
    for poging in range(6):
        if poging:
            time.sleep(0.5)
        verslagen = {w: lees(zoek(w)) for w in (sessie, *sorted(agents))}
        vragers = [w for w, regels in verslagen.items() if vraagt_zelf(regels)]
        if len(vragers) == 1:
            return vragers[0]
    # Pas na het wachten: een agent die net start, heeft misschien nog geen verslag.
    bezig = [w for w, regels in verslagen.items() if not einde(regels)]
    if not vragers and len(bezig) == 1:
        return bezig[0]
    raise Fout("niet zeker welk verslag van jou is: draai `context.py meten zelf` letterlijk en in de voorgrond, "
               "of geef je eigen id")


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


def wacht_op_beurt(pad: pathlib.Path, invoer: dict) -> None:
    """Het programma schrijft het verslag met vertraging: wacht tot de beurt van deze opdrachten erin staat.

    Zonder dat meet de hook de vorige beurt, en die kan 20.000 tokens lager liggen. Komt ze niet, dan telt wat er staat.
    """
    if not (opdrachten := invoer.get("tool_calls")):
        return
    laatste = opdrachten[-1]["tool_use_id"].encode()
    einde_wacht = time.monotonic() + WACHT_OP_BEURT
    while b"\n" not in pad.read_bytes().partition(laatste)[2] and time.monotonic() < einde_wacht:
        time.sleep(0.05)


def melden(args) -> int:
    """Faalt open: wat er ook misloopt, de agent merkt er niets van en werkt door."""
    try:
        invoer = json.load(sys.stdin)
        pad = pathlib.Path(invoer["transcript_path"])
        # In een agent is dat het verslag van de sessie erboven. Zijn eigen verslag niet gevonden: nooit de sessie meten.
        if agent := invoer.get("agent_id"):
            eigen_verslag = [p for p in verslagen_van_agents(pad, invoer["session_id"]) if p.stem == f"agent-{agent}"]
            pad = max(eigen_verslag, key=lambda p: p.stat().st_mtime)
        wacht_op_beurt(pad, invoer)
        nu = beurten(lees(pad))[-1]  # geen enkele beurt: niet gemeten
        melding = MELDING if agent else MELDING_SESSIE
        woord = stand(nu, args)
        if woord == "OK" and not agent and nu >= args.bijwerken:
            woord = "BIJWERKEN"
        gemeld = {w: pathlib.Path(tempfile.gettempdir()) / f"werkkader-context-{os.getuid()}-{pad.stem}-{w}" for w in melding}
        if woord in ("OK", "BIJWERKEN"):
            # Ook na een samenvatting: groeit de context opnieuw, dan telt elke grens opnieuw.
            for w, bestand in gemeld.items():
                if w != woord:
                    bestand.unlink(missing_ok=True)
        if woord == "OK":
            return 0
        try:
            gemeld[woord].touch(exist_ok=False)
        except FileExistsError:
            return 0
        tekst = f"{woord}: " + melding[woord].format(nu=nu, afronden=args.afronden, maximum=args.maximum,
                                                     pad=geheugensteun.pad_van(invoer["session_id"]))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": tekst}}))
    except Exception as fout:
        print(f"context: niet gemeten: {fout!r}", file=sys.stderr)
    return 0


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
    h = sub.add_parser("melden", parents=[grenzen])
    h.add_argument("--bijwerken", type=int, default=BIJWERKEN)
    h.set_defaults(doe=melden)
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
