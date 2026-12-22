"""docs/besluiten.md: elk nummer precies één keer, met een datum, en een vervangen besluit wijst naar een bestaand."""
import pathlib
import re

BESLUITEN = pathlib.Path(__file__).resolve().parent.parent / "docs" / "besluiten.md"
# Deze nummers staan in een privé-overzicht van de eigenaar (hosting, klanten, werkplekken), niet hier.
ELDERS = {*range(1, 23), 40, 43, *range(45, 51), 57, 58, 79}


def besluiten():
    return [(int(nr), tekst) for nr, tekst in
            re.findall(r"^- \*\*(\d+)\.\*\* (.+)$", BESLUITEN.read_text(encoding="utf-8"), flags=re.M)]


def test_elk_nummer_precies_een_keer():
    nummers = [nr for nr, _ in besluiten()]
    assert max(nummers) >= 120
    assert sorted(nummers) == sorted(set(range(1, max(nummers) + 1)) - ELDERS)


def test_de_inleiding_noemt_de_nummers_die_elders_staan():
    inleiding = BESLUITEN.read_text(encoding="utf-8").split("\n## ")[0]
    genoemd = set()
    for van, tot in re.findall(r"(\d+)(?: tot (\d+))?", re.search(r"^Elders: (.+)$", inleiding, flags=re.M).group(1)):
        genoemd |= set(range(int(van), int(tot or van) + 1))
    assert genoemd == ELDERS


def test_elk_besluit_heeft_een_datum():
    zonder = [nr for nr, tekst in besluiten() if not re.search(r"\(\d{4}-\d{2}-\d{2}\)$", tekst)]
    assert not zonder, f"besluit zonder datum op het einde: {zonder}"


def test_een_vervangen_besluit_wijst_naar_een_later_besluit():
    nummers = {nr for nr, _ in besluiten()}
    vervangen = [(nr, tekst) for nr, tekst in besluiten() if tekst.startswith("Vervangen")]
    assert vervangen
    for nr, tekst in vervangen:
        nieuw = [int(n) for n in re.findall(r"\d+", re.match(r"Vervangen door ([\d, en]+)\.", tekst).group(1))]
        assert nieuw and all(n > nr and n in nummers for n in nieuw), f"besluit {nr} wijst naar {nieuw}"
