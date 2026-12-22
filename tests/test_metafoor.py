"""De metafoor van de metser: elke term draagt zijn marktterm, in GLOSSARY.md en in de tabel van docs/metafoor.md.

Een metafoorwoord komt altijd samen met de marktterm, want de metser is ook thuis in de taal van developers.
Het metafoorblok in GLOSSARY.md begint bij **Metser** en loopt tot het einde van het bestand. Een nieuwe term
buiten de metafoor komt dus voor **Metser**.
"""
import pathlib
import re

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
GLOSSARY = WERKKADER / "GLOSSARY.md"
METAFOOR = WERKKADER / "docs" / "metafoor.md"


def termen(vanaf=""):
    """Termen uit GLOSSARY.md: naam -> tekst tot de volgende term."""
    tekst = GLOSSARY.read_text(encoding="utf-8")
    delen = re.split(r"^\*\*([^*]+)\*\*:", tekst[tekst.index(vanaf):], flags=re.M)
    return {delen[i].strip(): delen[i + 1] for i in range(1, len(delen), 2)}


def metafoortermen():
    return termen("\n**Metser**:")


def tabel():
    """Kop en rijen van de eerste tabel onder "## De termen"."""
    tekst = METAFOOR.read_text(encoding="utf-8")
    regels = re.search(r"^\|.*(?:\n\|.*)+", tekst[tekst.index("## De termen"):], flags=re.M).group(0).splitlines()
    cellen = [[c.strip() for c in regel.strip().strip("|").split("|")] for regel in regels]
    return cellen[0], cellen[2:]


def marktterm(blok):
    m = re.search(r"^_Marktterm_: (.+)$", blok, flags=re.M)
    return m.group(1) if m else ""


def test_de_tabel_heeft_rijen_en_even_veel_cellen_als_de_kop():
    kop, rijen = tabel()
    assert len(kop) >= 6 and len(rijen) >= 20
    fout = [r[0] for r in rijen if len(r) != len(kop)]
    assert not fout, f"rijen met een ander aantal cellen dan de kop ({len(kop)}): {fout}"


def test_elke_metafoorterm_heeft_een_marktterm():
    fout = [t for t, blok in metafoortermen().items() if not marktterm(blok)]
    assert not fout, f"metafoortermen zonder regel _Marktterm_: in GLOSSARY.md: {fout}"


def test_de_tabel_heeft_precies_een_rij_per_metafoorterm():
    _, rijen = tabel()
    assert sorted(r[0] for r in rijen) == sorted(metafoortermen())


def test_de_tabel_noemt_de_marktterm_bij_de_betekenis():
    _, rijen = tabel()
    fout = []
    for r in rijen:
        eerste = re.split(r"[,;:]", marktterm(metafoortermen().get(r[0], "")))[0].strip()
        if not eerste or f"({eerste}" not in r[1]:
            fout.append((r[0], eerste))
    assert not fout, f"betekenis zonder marktterm tussen haakjes: {fout}"


def test_geen_term_staat_er_dubbel():
    namen = re.findall(r"^\*\*([^*]+)\*\*:", GLOSSARY.read_text(encoding="utf-8"), flags=re.M)
    assert len(namen) == len(set(namen))
