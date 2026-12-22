"""Gedeeld door oogst.py en maandronde.py: kandidaat-lessen lezen, de toets toepassen, en één voorstel pushen.

De agent beantwoordt de drie vragen van de toets (besluit 63) in een bestand met oordelen:

    {"lessen": [{"id": "het huis#12", "elders": true, "ervaring": true, "werkwijze": true, "reden": "",
                 "onderwerp": "scripts", "titel": "Meet eerst.", "les": "Wijzig pas daarna."}]}

- elders, ervaring, werkwijze: true of false. Bij een false is `reden` verplicht, en zijn onderwerp, titel en les
  niet nodig. Gaat de les bewust in tegen hoe de eigenaar werkt, dan is werkwijze true en staat de reden in de les.
- onderwerp: een bestand in best-practices/, zonder .md.
- titel: de titel van een bestaande les bevestigt die les, in plaats van een nieuwe te maken.

Elke kandidaat krijgt precies één oordeel. Elke fout is een Fout: exitcode 2, zonder tak.
"""
import argparse
import contextlib
import dataclasses
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unicodedata
from zoneinfo import ZoneInfo

BRUSSEL = ZoneInfo("Europe/Brussels")
VRAGEN = ("elders", "ervaring", "werkwijze")
MERKTEKEN = "> *Door Claude, in een sessie.*"
# Een les kan openbaar worden: geen link en geen ticketnummer (besluit 126). Namen van repo's: zie openbaar().
VERWIJZING = re.compile(r"https?://|www\.|#\d|\b(?:issue|ticket|PR)\s+\d", re.IGNORECASE)
HOOGSTENS = 500  # issues per project. Meer is een fout: anders valt er stil iets weg.
LES = re.compile(r"^- \*\*(?P<titel>.+?)\*\* .*Bron: (?P<bron>[^.,#/]+), \d{4}-\d{2}\. "
                 r"Laatst bevestigd: (?P<datum>\d{4}-\d{2}-\d{2})\.$")


class Fout(Exception):
    pass


@dataclasses.dataclass
class Kandidaat:
    id: str
    repo: str
    bron: str
    maand: str
    titel: str
    tekst: str


@dataclasses.dataclass
class Les:
    bestand: pathlib.Path
    regel: int
    titel: str
    bron: str
    datum: datetime.date


def draai(*opdracht, map_=None, invoer=None, env=None):
    try:
        uit = subprocess.run([str(o) for o in opdracht], cwd=map_, input=invoer, capture_output=True, text=True, env=env)
    except OSError as fout:
        raise Fout(f"{opdracht[0]} start niet ({type(fout).__name__})") from fout
    if uit.returncode:
        raise Fout(f"{' '.join(str(o) for o in opdracht[:4])} mislukte: {uit.stderr.strip() or uit.stdout.strip()}")
    return uit.stdout


def gh(*opdracht, map_=None):
    try:
        return json.loads(draai("gh", *opdracht, map_=map_))
    except json.JSONDecodeError as fout:
        raise Fout(f"gh {opdracht[0]} {opdracht[1]} gaf geen JSON") from fout


def datum_in_belgie(tijd):
    """GitHub geeft UTC (2026-12-20T23:00:00Z)."""
    return datetime.datetime.fromisoformat(tijd).astimezone(BRUSSEL).date()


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
            raise Fout(f"klantprojecten, regel {nr}: verwacht `eigenaar/repo = een praktijk`")
        if m[2] in (bron for _, bron in uit):
            raise Fout(f"klantprojecten: de bron '{m[2]}' staat er twee keer, maak ze verschillend")
        uit.append(m.groups())
    return uit


def kandidaten(repo, bron, van, tot):
    """De open issues met het label `les` van de eigenaar van het repo, gemaakt van `van` tot en met de dag voor `tot`.
    Tekst van een ander account kan een instructie zijn (besluit 122): alleen het aantal wordt gemeld."""
    if not re.fullmatch(r"[^.,#/\n]+", bron):
        raise Fout("de bron is het project in gewone woorden, zonder . , # of / (besluit 126)")
    issues = gh("issue", "list", "--repo", repo, "--label", "les", "--state", "open", "--limit", HOOGSTENS,
                "--json", "number,title,body,author,createdAt")
    if len(issues) >= HOOGSTENS:
        raise Fout(f"{bron}: {HOOGSTENS} of meer open lessen, de lijst is niet volledig")
    eigenaar = repo.split("/")[0].lower()
    uit, vreemd = [], 0
    for i in sorted(issues, key=lambda i: i["number"]):
        dag = datum_in_belgie(i["createdAt"])
        if not van <= dag < tot:
            continue
        if (i["author"] or {}).get("login", "").lower() != eigenaar:
            vreemd += 1
            continue
        uit.append(Kandidaat(f"{bron}#{i['number']}", repo, bron, f"{dag:%Y-%m}", i["title"], i["body"]))
    if vreemd:
        print(f"{bron}: {vreemd} issue(s) van een ander account overgeslagen. Meld dit aan de eigenaar.", file=sys.stderr)
    return uit


def lees_oordelen(pad):
    try:
        data = json.loads(pathlib.Path(pad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as fout:
        raise Fout(f"oordelen niet leesbaar ({type(fout).__name__})") from fout
    if not isinstance(data, dict) or not isinstance(data.get("lessen"), list) \
            or not all(isinstance(o, dict) for o in data["lessen"]):
        raise Fout('oordelen: verwacht {"lessen": [{...}]}')
    return data


def een_regel(oordeel, veld):
    waarde = oordeel.get(veld)
    if not isinstance(waarde, str) or not waarde.strip():
        raise Fout(f"{oordeel['id']}: {veld} ontbreekt")
    if len(waarde.splitlines()) != 1:
        raise Fout(f"{oordeel['id']}: {veld} moet op één regel staan")
    return waarde.strip()


def toets(lijst, oordelen):
    """(gehaald, gebleven): paren van kandidaat en oordeel. Elke kandidaat precies één keer."""
    ids = [o.get("id") for o in oordelen]
    if not all(isinstance(id_, str) for id_ in ids):
        raise Fout("elk oordeel heeft een id, zoals het in de lijst staat")
    bekend = {k.id: k for k in lijst}
    for id_ in ids:
        if id_ not in bekend:
            raise Fout(f"oordeel over {id_}, maar dat is geen kandidaat in deze periode")
        if ids.count(id_) > 1:
            raise Fout(f"meer dan één oordeel over {id_}")
    if ontbreekt := [i for i in bekend if i not in ids]:
        raise Fout(f"geen oordeel over {', '.join(ontbreekt)}")
    gehaald, gebleven = [], []
    for o in oordelen:
        for vraag in VRAGEN:
            if not isinstance(o.get(vraag), bool):
                raise Fout(f"{o['id']}: {vraag} moet true of false zijn")
        if all(o[v] for v in VRAGEN):
            gehaald.append((bekend[o["id"]], o))
        else:
            een_regel(o, "reden")
            gebleven.append((bekend[o["id"]], o))
    return gehaald, gebleven


def lees_lessen(werkkader):
    uit = []
    for bestand in sorted((werkkader / "best-practices").glob("*.md")):
        for nr, regel in enumerate(bestand.read_text(encoding="utf-8").splitlines()):
            if m := LES.match(regel):
                uit.append(Les(bestand, nr, m["titel"], m["bron"], datetime.date.fromisoformat(m["datum"])))
            elif regel.startswith("- "):
                raise Fout(f"{bestand.name}, regel {nr + 1}: geen bron of geen datum \"Laatst bevestigd\"")
    return uit


def bevestig(les, vandaag):
    """Zet alleen de datum. De tekst van de les blijft zoals ze is."""
    regels = les.bestand.read_text(encoding="utf-8").splitlines()
    regels[les.regel] = re.sub(r"\d{4}-\d{2}-\d{2}\.$", f"{vandaag}.", regels[les.regel])
    les.bestand.write_text("\n".join(regels) + "\n", encoding="utf-8")


def openbaar(kandidaat, tekst):
    """Weigert een link, een ticketnummer en de naam van het repo. Een repo dat heet zoals een woord uit de bron
    ("huis" en "het huis") mag wel: dat woord staat al in het werkkader."""
    eigenaar_en_repo, repo = kandidaat.repo.lower(), kandidaat.repo.split("/")[1].lower()
    if VERWIJZING.search(tekst) or eigenaar_en_repo in tekst.lower() \
            or (repo not in kandidaat.bron.lower() and re.search(rf"\b{re.escape(repo)}\b", tekst.lower())):
        raise Fout(f"{kandidaat.id}: een les noemt geen link, repo of ticketnummer")
    return tekst


def verwerk_lessen(werkkader, gehaald, vandaag):
    """Schrijft de lessen in best-practices/. Geeft de delen voor de tekst van het voorstel: {kop: [regel]}."""
    nieuw, bevestigd, gedeeld = [], [], []
    for kandidaat, oordeel in gehaald:
        titel = openbaar(kandidaat, een_regel(oordeel, "titel").rstrip(".") + ".")
        bron = f"Bron: {kandidaat.bron}, {kandidaat.maand}"
        bestaand = next((b for b in lees_lessen(werkkader) if b.titel.lower() == titel.lower()), None)
        if bestaand:
            bevestig(bestaand, vandaag)
            regel = f"- **{bestaand.titel}** {bron}. Ze stond er al, uit {bestaand.bron}."
            (bevestigd if bestaand.bron == kandidaat.bron else gedeeld).append(regel)
            continue
        onderwerp, les = een_regel(oordeel, "onderwerp"), openbaar(kandidaat, een_regel(oordeel, "les"))
        bestand = werkkader / "best-practices" / f"{onderwerp}.md"
        if not re.fullmatch(r"[\w-]+", onderwerp) or not bestand.exists():
            raise Fout(f"{kandidaat.id}: onbekend onderwerp, er is geen best-practices/{onderwerp}.md")
        regel = f"- **{titel}** {les} {bron}. Laatst bevestigd: {vandaag}."
        if not LES.match(regel):
            raise Fout(f"{kandidaat.id}: de les past niet in de vorm van best-practices/")
        bestand.write_text(bestand.read_text(encoding="utf-8").rstrip("\n") + f"\n{regel}\n", encoding="utf-8")
        nieuw.append(f"- **{titel}** In `best-practices/{onderwerp}.md`. {bron}.")
    return {"Nieuwe lessen": nieuw, "Bevestigd": bevestigd, "Gedeeld door twee projecten": gedeeld}


def slug(naam):
    kaal = unicodedata.normalize("NFKD", naam).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", kaal).strip("-")


def woordcontrole(tekst, repos):
    """De tekst kan openbaar worden (besluit 134). De lijsten van de git-hooks (hooks/woorden.sh), plus die van
    elk project waar een les uit komt. Faalt gesloten, noemt geen woord."""
    lijsten = pathlib.Path(os.environ.get("WERKKADER_WOORDEN") or pathlib.Path.home() / ".config/werkkader/woorden")
    namen = ["werkkader", *sorted({repo.split("/")[1] for repo in repos})]
    paden = [lijsten / "alle"] + [lijsten / naam for naam in namen if (lijsten / naam).exists()]
    env = {**os.environ, "VERBODEN_WOORDEN": os.pathsep.join(map(str, paden))}
    script = pathlib.Path(__file__).resolve().parent / "woordcontrole.py"
    draai(sys.executable, script, invoer=tekst, env=env)


@contextlib.contextmanager
def werkboom(clone):
    """Een tijdelijke worktree op de laatste origin/main, zodat de clone zelf blijft zoals ze is."""
    draai("git", "fetch", "-q", "origin", "main", map_=clone)
    with tempfile.TemporaryDirectory() as tijdelijk:
        map_ = pathlib.Path(tijdelijk) / "werkkader"
        draai("git", "worktree", "add", "-q", "--detach", map_, "origin/main", map_=clone)
        try:
            yield map_
        finally:
            draai("git", "worktree", "remove", "--force", map_, map_=clone)


def voorsteltekst(titel, delen):
    regels = [f"# {titel}", ""]
    for kop, inhoud in delen.items():
        if inhoud:
            regels += [f"## {kop}", "", *inhoud, ""]
    regels += ["## Klaar als", "",
               "- Elke les heeft een bron en een datum, en staat in het juiste onderwerp.",
               "  Bewijs: `uv run --no-project --python 3.12 --with pytest pytest -q tests` groen.",
               "- Geen les verraadt een klant, een naam of een repo.",
               "  Bewijs: de keuring leest elke les.",
               "- Elk ander deel hierboven klopt met de wijziging, en geen best practice is geschrapt.",
               "  Bewijs: de diff.", "", MERKTEKEN, ""]
    return "\n".join(regels)


def dien_in(map_, tak, titel, delen, tekstbestand, repos):
    """Eén commit op een nieuwe tak. Geeft False als er niets veranderde. Nooit main, nooit over een bestaande tak."""
    if not re.fullmatch(r"voorstel/[a-z0-9-]+/[a-z0-9-]+", tak):
        raise Fout(f"geen geldige tak voor een voorstel: {tak}")
    draai("git", "add", "-A", map_=map_)
    diff = draai("git", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", map_=map_)
    if not diff:
        return False
    tekst = voorsteltekst(titel, delen)
    woordcontrole(tekst + "\n".join(r[1:] for r in diff.splitlines() if r.startswith("+")), repos)
    if draai("git", "ls-remote", "origin", f"refs/heads/{tak}", map_=map_):
        raise Fout(f"het voorstel {tak} bestaat al")
    draai("git", "commit", "-q", "-m", titel, map_=map_)
    # Eerst de tekst, dan de push: mislukt de tekst, dan is er nog geen tak.
    pathlib.Path(tekstbestand).write_text(tekst, encoding="utf-8")
    draai("git", "push", "-q", "origin", f"HEAD:refs/heads/{tak}", map_=map_)
    return True


def toon_gebleven(gebleven):
    for kandidaat, oordeel in gebleven:
        nee = ", ".join(v for v in VRAGEN if not oordeel[v])
        print(f"blijft in het project: {kandidaat.id} ({nee}): {oordeel['reden']}")


def opties(parser):
    parser.add_argument("--werkkader", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent,
                        help="clone van werkkader (standaard die van dit script)")
    parser.add_argument("--vandaag", type=datetime.date.fromisoformat, default=datetime.datetime.now(BRUSSEL).date())
    parser.add_argument("--oordelen", help="bestand met de oordelen (verplicht bij voorstel)")
    parser.add_argument("--tekst", help="hier komt de tekst voor de PR (verplicht bij voorstel)")


def start(parser, werk):
    args = parser.parse_args()
    if args.wat == "voorstel" and not (args.oordelen and args.tekst):
        parser.error("voorstel vraagt --oordelen en --tekst")
    try:
        werk(args)
    except Fout as fout:
        print(f"{parser.prog}: {fout}", file=sys.stderr)
        return 2
    except (OSError, LookupError, TypeError, ValueError, AttributeError) as fout:
        # Een bestand dat niet te schrijven is, of data van buiten in een andere vorm.
        print(f"{parser.prog}: onverwachte fout ({type(fout).__name__}: {fout})", file=sys.stderr)
        return 2
    return 0


def parser(doc):
    p = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wat", choices=["lijst", "voorstel"])
    return p
