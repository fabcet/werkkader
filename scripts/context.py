#!/usr/bin/env -S uv run --no-project --python 3.12 python
"""Hoe vol zit het geheugen van een sessie of agent, en is hij klaar? Uit zijn verslag (besluit 146).

    context.py meten <wie>...              één regel per verslag
    context.py wachten <wie> [--gemeld]    wacht tot er iets te doen is, dan één regel
    context.py melden                      voor de hook contextgrens: leest zijn invoer op stdin, meldt elke grens die gehaald is,
                                           en in een gesprek al vanaf 110.000 BIJWERKEN: de geheugensteun
    context.py begrenzen                   voor dezelfde hook na elke opdracht: houdt grote uitvoer achter die de beurt over
                                           175.000 zou duwen, en zegt de agent hoe hij ze later leest. Een PDF of
                                           notebook via Read en een beeld komen voorlopig altijd door
                                           (besluit 146)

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

`hoogste` is de zwaarste beurt: de invoer, ook uit de cache, plus de uitvoer. `meten` telt ook de stand mee waarop een
gesprek samengevat werd, zoals Claude Code ze noteert. Dat is een schatting die te laag kan zijn: in een keuring 155.769,
terwijl het gesprek berekend op ongeveer 214.700 stond. Is er samengevat, dan zegt de regel dat erbij, en bewijst `hoogste`
niet dat het gesprek onder een grens bleef. Het echte getal toont alleen een volgende beurt zonder samenvatting. `som` telt
elke beurt op en dus de cache telkens opnieuw: dat is geen kost. `melden` kijkt alleen naar de laatste beurt: na een
samenvatting is de context weer kleiner. Exitcode 0 met een antwoord, 2 als er niets te meten valt.
De vorm van een verslag: skills/misloop/claude-code.md.
"""

import argparse
import fcntl
import json
import math
import os
import pathlib
import re
import sys
import tempfile
import time
import uuid

import geheugensteun

# Het samenvatten start al kort na 150.000 (scripts/sync.py). In een proef las een gesprek 20.000 tokens per beurt: de
# melding op 150.000 kwam dan te laat om de geheugensteun nog bij te werken.
BIJWERKEN = 110_000
# Zo lang wacht de hook op de laatste beurt in het verslag. hooks/hooks.json geeft hem 10 seconden.
WACHT_OP_BEURT = 3.0
# Claude Code vat pas samen na een hele beurt, en een beurt kan veel opdrachten naast elkaar doen: in de keuring ging een
# gesprek zo van 156.314 naar 206.265. Boven deze stand houdt `begrenzen` uitvoer achter. 5.000 onder de bovengrens, voor
# wat de hook niet meetelt.
RUIMTE_TOT = 175_000
# De rem telt liever te veel: één token per byte in UTF-8, met de regelnummers die `Read` erbij zet. Voor gewone tekst is dat
# één token per teken. Gemeten met regelnummers: 2,2 tekens per token voor gewone tekst, 1,4 voor korte regels, en voor
# spijkerschrift ongeveer één token per byte. Een plafond per leesopdracht is er niet: de beschrijving van `Read` noemt 25.000 tokens,
# maar één leesopdracht zonder `allow_large` kostte er 41.500.
# Zo korte uitvoer komt altijd door als er in de beurt nog niets anders door kwam: ook een vol gesprek moet zijn geheugensteun
# lezen en een opvolger kunnen starten. Naast andere uitvoer telt ze gewoon mee, want tien keer kort is samen groot.
KORT = 4_000
# Nog korter is de uitleg die in de plaats zou komen niet.
HEEL_KORT = 500
# Zoveel kleiner dan de ruimte is het deel dat de rem aanraadt: tegen de volgende beurt groeide de context door de uitleg en
# het antwoord. Bleek dat te weinig, dan komt een nieuw, kleiner getal, tot een deel onder KORT valt en altijd doorkomt.
MARGE = 1_000
# Zet Claude Code uitvoer zelf in een bestand, dan toont het alleen het begin en het pad: gemeten hoogstens 2.351 bytes.
BEGIN = 2_500
# Een opdracht in Bash toont hoogstens 30.000 tekens, de rest zet Claude Code in een bestand.
HOOGSTENS_BASH = 25_000
# Een beeld telt in tokens niet zoals zijn tekens. Claude Code verkleint een groot beeld: gemeten via `Read` kost het dan
# ongeveer 4.860 tokens, met de regel over de afmetingen erbij.
BEELD = 5_000
# Claude Code schrijft een beurt pas in het verslag als ze helemaal af is, maar start de opdrachten al terwijl ze nog loopt.
# Gemeten: acht leesopdrachten in één beurt, de eerste 6 seconden voor de beurt op schijf stond. Tot dan schat de rem.
# Wat zo'n beurt zelf nog schrijft: in 2.113 echte beurten met een opdracht 7.218 tokens bij 99 procent, hoogstens 15.981.
# Samen met de 5.000 boven RUIMTE_TOT dekt dit 99,9 procent (14.399).
LOPENDE_BEURT = 10_000
# Het begin van een gesprek dat niet in het verslag staat: in 215 echte verslagen was de eerste invoer hoogstens 3.533 tokens
# meer dan de bytes die ervoor in het verslag stonden.
BEGIN_GESPREK = 20_000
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
# De twee regels leest de hook eenrichting: ze staan ook in hooks/eenrichting.py, letterlijk zo.
ARCHIVEREN = ("Zet ook één van deze twee regels in de opdracht, letterlijk en alleen op een regel: "
              "'VOLLEDIGE OVERDRACHT: archiveer het gesprek dat dit startte.' of "
              "'GEEN VOLLEDIGE OVERDRACHT: laat het gesprek dat dit startte open.' De eerste mag alleen als het nieuwe "
              "gesprek al het resterende werk overneemt, als er geen vraag aan de eigenaar openstaat, er niets meer loopt en "
              "alles bewaard is (in de cloud: gepusht). Bij twijfel de tweede. ")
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
              "in de opdracht, en geef de eigenaar de link in één regel. " + ARCHIVEREN + "Kijk daarna met get_session: blijft het op "
              "PENDING staan, dan zit de werkplek vol. Zeg dan dat het nieuwe gesprek vanzelf begint zodra de eigenaar "
              "een gesprek afsluit dat klaar is. Lukt create_session niet, zeg dat dan, met de geheugensteun klaar om te "
              "kopiëren. Werk er na de overdracht niet meer aan. Ben je een bouwer, een keurder of de hoofdsessie van een "
              "groot ticket: stop nu, schrijf op wat rest en draag over." + HERKOMST,
}
ACHTERGEHOUDEN = ("Niet getoond door de hook contextgrens van het werkkader: deze uitvoer van {tekens} tekens zou je context "
                  "in één beurt voorbij de bovengrens duwen. ")
LEES_LATER = "Lees dit bestand in je volgende beurt opnieuw. "
BEWAARD = ("De opdracht is wel uitgevoerd: draai ze niet opnieuw. De volledige uitvoer staat in {pad} . Lees dat bestand in je "
           "volgende beurt. ")
# Naast andere uitvoer is de ruimte van de volgende beurt niet te voorspellen. Staat de opdracht alleen, dan geeft de rem een getal.
ALLEEN = ("Doe dat met de tool Read, alleen en niet naast andere opdrachten. Krijg je dit dan weer, dan staat erbij hoeveel je per beurt kan lezen.")
DELEN = ("Doe dat in delen, met één deel per beurt en niet naast andere opdrachten: {hoe}. Is je context ondertussen "
         "samengevat, dan mag het in één keer.")
IN_REGELS = "met de tool Read, met offset en limit, van hoogstens {n} regels"
# Eén lange regel tussen korte maakt het aantal regels dat altijd past heel klein. Dan zijn het er met bytes veel minder.
IN_BYTES = ("de regels zijn te lang of te ongelijk voor offset en limit, dus lees met Bash: "
            "`{vanaf}tail -c +<begin> | head -c {n}`, eerst met begin 1 en daarna telkens {n} verder")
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


def samengevat_op(regels: list[dict]) -> list[int]:
    """De stand van de context telkens als het gesprek samengevat werd, zoals Claude Code ze zelf noteert."""
    standen = [(d.get("compactMetadata") or {}).get("preTokens") for d in regels if d.get("subtype") == "compact_boundary"]
    return [s for s in standen if isinstance(s, int)]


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


def regel(woord: str, pad: pathlib.Path, per_beurt: list[int], samengevat: list[int] = []) -> str:
    basis = f"{woord} {pad.stem} hoogste={max(per_beurt + samengevat, default=0)} som={sum(per_beurt)} beurten={len(per_beurt)}"
    if not samengevat:
        return basis
    return f"{basis} samengevat={len(samengevat)} (hoogste kan te laag zijn: de stand bij het samenvatten is een schatting)"


def meten(args) -> int:
    code = 0
    for wie in args.wie:
        try:
            pad = zoek(wie)
            regels = lees(pad)
            per_beurt, samengevat = beurten(regels), samengevat_op(regels)
            if not per_beurt:
                raise Fout(f"geen enkele beurt in {pad}")
        except (OSError, Fout) as fout:
            print(f"context: niet gemeten: {fout}", file=sys.stderr)
            code = 2
            continue
        print(regel(stand(max(per_beurt + samengevat), args), pad, per_beurt, samengevat))
    return code


def wacht_op_beurt(pad: pathlib.Path, invoer: dict) -> None:
    """Het programma schrijft het verslag met vertraging: wacht tot de beurt van deze opdrachten erin staat.

    Zonder dat meet de hook de vorige beurt, en die kan 20.000 tokens lager liggen. Komt ze niet, dan telt wat er staat.
    `begrenzen` mag hier niet op rekenen: een beurt met veel opdrachten loopt langer dan de hook kan wachten (`gemeten`).
    """
    if not (opdrachten := invoer.get("tool_calls") or ([invoer] if invoer.get("tool_use_id") else [])):
        return
    laatste = opdrachten[-1]["tool_use_id"].encode()
    einde_wacht = time.monotonic() + WACHT_OP_BEURT
    while b"\n" not in pad.read_bytes().partition(laatste)[2] and time.monotonic() < einde_wacht:
        time.sleep(0.05)


def verslag_van(invoer: dict) -> pathlib.Path:
    """Het verslag van wie de hook start. In een agent wijst transcript_path naar de sessie erboven. Zijn eigen verslag
    niet gevonden: een fout, want de sessie meten mag nooit."""
    pad = pathlib.Path(invoer["transcript_path"])
    if agent := invoer.get("agent_id"):
        eigen_verslag = [p for p in verslagen_van_agents(pad, invoer["session_id"]) if p.stem == f"agent-{agent}"]
        pad = max(eigen_verslag, key=lambda p: p.stat().st_mtime)
    return pad


def bytes_van(tekst: str) -> int:
    return len(tekst.encode("utf-8", "surrogatepass"))


def maten_van(tekst: str, eerste: int = 1) -> list[int]:
    """Bytes per regel zoals `Read` ze toont: het regelnummer, een tab, de regel en een regeleinde."""
    return [len(str(nr)) + 1 + bytes_van(r) + 1 for nr, r in enumerate(tekst.split("\n"), eerste)]


def regels_per_deel(maten: list[int], ruimte: int) -> int:
    """Het grootste aantal regels waarvan elk deel in de ruimte past, waar het ook begint. 0: één regel is al te lang."""
    aantal, start, som = len(maten), 0, 0
    for eind, maat in enumerate(maten):
        som += maat
        while som > ruimte:
            aantal = min(aantal, eind - start)
            som -= maten[start]
            start += 1
    return aantal


def uitvoer_van(naam: str, antwoord) -> tuple[str, object, int]:
    """De tekst die vervangen kan worden, een functie die een vervanging in dezelfde vorm zet, en de geschatte tokens.

    Past de vorm niet bij de tool, dan toont Claude Code toch het origineel. Van een andere tool telt de uitvoer dus wel
    mee, maar blijft ze staan. Dat geldt ook voor een PDF en een notebook via `Read`, en voor een beeld, dat telt als BEELD:
    de eigenaar aanvaardt die voorlopig als uitzondering (besluit 146).
    """
    if naam in ("Write", "Edit", "NotebookEdit"):  # het antwoord bevat het hele bestand, de agent ziet één regel
        return "", None, 0
    if isinstance(antwoord, str):
        tekst, zet = antwoord, (lambda t: t) if naam.startswith("mcp__") else None
    elif naam == "Read" and antwoord.get("type") == "text":
        tekst, zet = antwoord["file"]["content"], lambda t: {**antwoord, "file": {**antwoord["file"], "content": t}}
        return tekst, zet, sum(maten_van(tekst, antwoord["file"].get("startLine", 1)))
    elif naam == "Read" and antwoord.get("type") == "image" or naam == "Bash" and antwoord.get("isImage"):
        return "", None, BEELD
    elif naam == "Bash" and antwoord.get("persistedOutputPath"):  # Claude Code toont alleen het begin en het pad
        return "", None, BEGIN
    elif naam == "Bash":
        tekst = "\n".join(filter(None, (antwoord["stdout"], antwoord["stderr"])))
        zet = lambda t: {**antwoord, "stdout": t, "stderr": ""}
    elif naam.startswith("mcp__") and isinstance(antwoord, list):
        andere = [b for b in antwoord if b.get("type") != "text"]
        tekst = "\n".join(b["text"] for b in antwoord if b.get("type") == "text")
        return tekst, lambda t: [{"type": "text", "text": t}, *andere], bytes_van(tekst) + BEELD * len(andere)
    else:
        tekst, zet = json.dumps(antwoord, ensure_ascii=False), None
    return tekst, zet, bytes_van(tekst)


def bewaar(tekst: str) -> pathlib.Path:
    """Buiten git, alleen leesbaar voor deze gebruiker."""
    map_ = pathlib.Path(tempfile.gettempdir()) / f"werkkader-uitvoer-{os.getuid()}"
    map_.mkdir(mode=0o700, exist_ok=True)
    if map_.is_symlink() or map_.stat().st_uid != os.getuid():
        raise Fout(f"{map_} is niet van deze gebruiker")
    pad = map_ / f"{uuid.uuid4().hex}.txt"
    with open(os.open(pad, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8", errors="replace") as f:
        f.write(tekst)
    return pad


def raad(naam: str, antwoord, tekst: str, ruimte: int, al: int) -> str:
    """Hoe de agent achtergehouden uitvoer later leest. Een deel van deze grootte moet door de rem komen, anders vraagt ze
    telkens opnieuw hetzelfde."""
    if al:
        return ALLEEN
    deel = max(KORT, ruimte) - MARGE
    eerste = antwoord["file"].get("startLine", 1) if naam == "Read" else 1
    maten = maten_van(tekst, eerste)
    regels, stuk = regels_per_deel(maten, deel), min(deel, HOOGSTENS_BASH)
    if regels and math.ceil(len(maten) / regels) <= 2 * math.ceil(bytes_van(tekst) / stuk):
        return DELEN.format(hoe=IN_REGELS.format(n=regels))
    return DELEN.format(hoe=IN_BYTES.format(n=stuk, vanaf=f"tail -n +{eerste} <bestand> | "))


def maat_van(inhoud) -> int:
    """Hoogstens zoveel tokens kost deze inhoud van een regel in het verslag: één per byte, een beeld vast."""
    if isinstance(inhoud, dict):
        return BEELD if inhoud.get("type") == "image" else sum(maat_van(k) + maat_van(w) for k, w in inhoud.items())
    if isinstance(inhoud, list):
        return sum(map(maat_van, inhoud))
    return bytes_van(str(inhoud))


def gemeten(regels: list[dict], opdracht: str, geteld: list[str]) -> tuple[int, list[str]]:
    """De context volgens het verslag, zonder de uitvoer in `geteld`, en de opdrachten uit `geteld` die er nog bij moeten.

    De laatste beurt met een meting bevat alles van voor haar. Wat er in het verslag op volgt (uitvoer van een mislukte
    opdracht, een nieuw bericht, een bijlage) telt erbij. Staat `opdracht` er nog niet in, dan loopt haar beurt nog: dan telt
    ook een schatting mee van wat die beurt zelf schrijft.

    Grenzen van die schatting: schrijft de lopende beurt zelf meer dan ongeveer 15.000 tokens, dan telt ze te weinig. Is het
    gesprek net samengevat, dan is de laatste gemeten beurt nog die van voor de samenvatting en telt ze veel te veel."""
    agent = [(nr, d["message"]) for nr, d in enumerate(regels) if d.get("type") == "assistant" and isinstance(d.get("message"), dict)]
    laatste = next((b.get("id") for nr, b in reversed(agent) if beurten([regels[nr]])), None)
    begin = next((nr for nr, b in agent if laatste and b.get("id") == laatste), -1)
    per_bericht = [(b.get("id"), o.get("id")) for nr, b in agent for o in _blokken(regels[nr], "tool_use")]
    nu = beurten(regels)[-1] if laatste else BEGIN_GESPREK
    for d in regels[begin + 1:]:
        if d.get("type") == "attachment":
            bijlage = d.get("attachment")
            # Een kopie van de systeemtekst en de tools, tot 177.026 bytes: die zitten al in de gemeten beurt.
            if not (laatste and isinstance(bijlage, dict) and bijlage.get("type") == "prompt_snapshot"):
                nu += maat_van(bijlage)
        elif d.get("type") == "user" and isinstance(d.get("message"), dict):
            inhoud = d["message"].get("content")
            nu += maat_van([b for b in inhoud if not (isinstance(b, dict) and b.get("tool_use_id") in geteld)]
                           if isinstance(inhoud, list) else inhoud)
    if (laatste, opdracht) in per_bericht:
        return nu, [o for o in geteld if (laatste, o) in per_bericht]
    # Een opdracht die nooit in het verslag kwam, telt niet voor altijd mee: alles voor een opdracht uit een oudere beurt is ook oud.
    oud = {o for bericht, o in per_bericht if bericht != laatste}
    vanaf = max((nr for nr, o in enumerate(geteld, 1) if o in oud), default=0)
    return nu + LOPENDE_BEURT, geteld[vanaf:]


def begrenzen(args) -> int:
    """Faalt open, zoals melden. Opdrachten naast elkaar starten elk hun eigen hook: een slot telt ze samen.

    De teller is een lijst met één regel per opdracht: haar id, de tokens, en of de uitvoer getoond werd. Alles telt mee tot
    het verslag een latere beurt toont. Zo hangt de som niet af van wanneer de beurt zelf in het verslag komt. Het verslag
    wordt voor de lijst gelezen: is het intussen verouderd, dan telt de rem hoogstens te veel.
    """
    try:
        invoer = json.load(sys.stdin)
        naam = invoer["tool_name"]
        tekst, zet, tokens = uitvoer_van(naam, invoer["tool_response"])
        if not tokens:
            return 0
        pad = verslag_van(invoer)
        wacht_op_beurt(pad, invoer)
        regels, opdracht = lees(pad), invoer["tool_use_id"]
        teller = pathlib.Path(tempfile.gettempdir()) / f"werkkader-teller-{os.getuid()}-{pad.stem}"
        with open(teller, "a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            lijst = {id_: (int(n), getoond == "1") for id_, n, getoond in map(str.split, f)}
            lijst.pop(opdracht, None)
            nu, open_ids = gemeten(regels, opdracht, list(lijst))
            open_ = [lijst[i] for i in open_ids]
            al = sum(n for n, getoond in open_ if getoond)
            ruimte = args.ruimte_tot - nu - sum(n for n, _ in open_)
            vervanging = ""
            if zet and tokens > ruimte and tokens > (HEEL_KORT if al else KORT):
                vervanging = ACHTERGEHOUDEN.format(tekens=len(tekst)) + (
                    LEES_LATER if naam == "Read" else BEWAARD.format(pad=bewaar(tekst))) + raad(naam, invoer["tool_response"], tekst, ruimte, al)
            f.write(f"{opdracht} {bytes_van(vervanging) if vervanging else tokens} {0 if vervanging else 1}\n")
        if not vervanging:
            return 0
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": zet(vervanging)}}))
    except Exception as fout:
        print(f"context: niet begrensd: {fout!r}", file=sys.stderr)
    return 0


def melden(args) -> int:
    """Faalt open: wat er ook misloopt, de agent merkt er niets van en werkt door."""
    try:
        invoer = json.load(sys.stdin)
        pad, agent = verslag_van(invoer), invoer.get("agent_id")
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
    b = sub.add_parser("begrenzen")
    b.add_argument("--ruimte-tot", type=int, default=RUIMTE_TOT)
    b.set_defaults(doe=begrenzen)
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
