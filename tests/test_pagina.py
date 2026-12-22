"""scripts/pagina.py, langs de opdrachtregel: alles uit de Markdown staat op de pagina, en niets komt van buiten."""
import html
import os
import pathlib
import re
import shutil
import subprocess
from html.parser import HTMLParser

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
UV = os.environ.get("UV") or shutil.which("uv") or str(pathlib.Path.home() / ".local/bin/uv")
BRONNEN = ["docs/concept.md", "docs/metafoor.md", "docs/besluiten.md", "GLOSSARY.md"]


def bouw(uitvoer, bron=WERKKADER):
    return subprocess.run([UV, "run", "--script", str(WERKKADER / "scripts" / "pagina.py"), "--bron", str(bron),
                           str(uitvoer)], capture_output=True, text=True)


def lees(pad):
    return (WERKKADER / pad).read_text(encoding="utf-8")


def plat(markdown):
    """Tekst zonder opmaak. Haal de tekst van de pagina er ook door: `_` en `*` in code vallen anders maar aan één kant weg."""
    zonder_links = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    return " ".join(re.sub(r"[*`_]", "", zonder_links).split())


class Lezer(HTMLParser):
    def __init__(self, tekst):
        super().__init__()
        self.tags, self.koppen, self.stukken = [], [], []
        self.in_kop = False
        self.feed(tekst)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if re.fullmatch(r"h[1-6]", tag):
            self.in_kop = True
            self.koppen.append("")

    def handle_endtag(self, tag):
        if re.fullmatch(r"h[1-6]", tag):
            self.in_kop = False

    def handle_data(self, data):
        self.stukken.append(data)
        if self.in_kop:
            self.koppen[-1] += data

    def waarden(self, attribuut):
        return [a[attribuut] for _, a in self.tags if attribuut in a]


@pytest.fixture(scope="module")
def pagina(tmp_path_factory):
    uitvoer = tmp_path_factory.mktemp("pagina") / "index.html"
    uit = bouw(uitvoer)
    assert uit.returncode == 0, uit.stderr
    return uitvoer.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def lezer(pagina):
    return Lezer(pagina)


@pytest.fixture
def kopie(tmp_path):
    """Een kopie van de bronnen, om er iets in stuk te maken."""
    bron = tmp_path / "bron"
    shutil.copytree(WERKKADER / "docs", bron / "docs")
    for naam in ("README.md", "GLOSSARY.md"):
        shutil.copy(WERKKADER / naam, bron / naam)
    return bron


def test_elke_kop_staat_op_de_pagina(lezer):
    koppen = [plat(k) for bron in BRONNEN for k in re.findall(r"^#+ (.+)$", lees(bron), flags=re.M)]
    assert len(koppen) > 30
    assert not [k for k in [*koppen, "Principes"] if k not in lezer.koppen]


def test_de_negen_principes_staan_op_de_pagina(lezer):
    deel = lees("README.md").split("## Principes")[1].split("\n## ")[0]
    principes = re.findall(r"^\d+\. (.+)$", deel, flags=re.M)
    tekst = " ".join("".join(lezer.stukken).split())
    assert len(principes) == 9
    assert not [p for p in principes if plat(p) not in tekst]


def test_elk_besluit_en_elke_term_heeft_een_anker(lezer):
    ankers = lezer.waarden("id")
    besluiten = re.findall(r"^- \*\*(\d+)\.\*\*", lees("docs/besluiten.md"), flags=re.M)
    termen = re.findall(r"^\*\*([^*]+)\*\*:", lees("GLOSSARY.md"), flags=re.M)
    assert [a for a in ankers if a.startswith("besluit-")] == [f"besluit-{n}" for n in besluiten]
    assert len([a for a in ankers if a.startswith("term-")]) == len(termen) > 30


def test_elke_alinea_en_elke_cel_staat_op_de_pagina(lezer):
    """De volledige tekst, niet alleen de koppen: een deel dat wegvalt, valt op."""
    tekst = plat("".join(lezer.stukken))
    weg = []
    for bron in BRONNEN:
        for regel in lees(bron).splitlines():
            if regel.startswith("![") or re.fullmatch(r"[|\-\s]*", regel):
                continue
            regel = re.sub(r"^(#+|-|\d+\.) ", "", regel)
            stukken = regel.strip("|").split("|") if regel.startswith("|") else [regel]
            weg += [s for s in map(plat, stukken) if s and s not in tekst]
    assert not weg


def test_alle_platen_staan_op_de_pagina(lezer):
    platen = sorted(p.stem for p in (WERKKADER / "docs" / "platen").glob("*.svg"))
    assert len(platen) == 6
    assert sorted(lezer.waarden("data-plaat")) == platen
    assert len([t for t, _ in lezer.tags if t == "svg"]) == 6


def test_geen_script_en_niets_van_buiten(pagina, lezer):
    verboden = {"script", "iframe", "object", "embed", "img", "image", "video", "audio", "source", "base", "form"}
    assert not [t for t, _ in lezer.tags if t in verboden]
    assert not [n for _, a in lezer.tags for n in a if n.startswith("on") or n in ("src", "srcset", "xlink:href")]
    assert [a["href"] for t, a in lezer.tags if t == "link"] == ["data:,"]
    assert "@import" not in pagina
    assert all(u.startswith("#") for u in re.findall(r"url\(([^)]*)\)", html.unescape(pagina)))


def test_elke_interne_link_komt_ergens_uit(lezer):
    ankers = lezer.waarden("id")
    intern = [a["href"][1:] for t, a in lezer.tags if t == "a" and a["href"].startswith("#")]
    assert len(ankers) == len(set(ankers))
    assert len(intern) > 100
    assert not [i for i in intern if i not in ankers]


def test_nummers_worden_links_naar_het_besluit(pagina):
    def link(n):
        return f'<a href="#besluit-{n}">{n}</a>'
    assert f"({link(105)} tot {link(111)})" in pagina
    assert f"(besluiten {link(61)}, {link(80)}, {link(81)})" in pagina
    assert f"Vervangen door {link(88)}, {link(89)} en {link(93)}." in pagina
    assert "Elders: 1 tot 22, 40," in pagina


def test_taal_en_noindex(lezer):
    assert ("html", {"lang": "nl"}) in lezer.tags
    assert ("meta", {"name": "robots", "content": "noindex"}) in lezer.tags


@pytest.mark.parametrize("stuk", [
    "Zie [dit](bestaat-niet.md).",
    "Zie [dit](besluiten.md#bestaat-niet).",
    "Zie besluit 999.",
    "Zie (103, 999).",
    "![plaat](platen/bestaat-niet.svg)",
])
def test_een_kapotte_verwijzing_stopt_de_bouw(kopie, tmp_path, stuk):
    uitvoer = tmp_path / "index.html"
    assert bouw(uitvoer, kopie).returncode == 0
    uitvoer.write_text("vorige pagina", encoding="utf-8")
    with open(kopie / "docs" / "concept.md", "a", encoding="utf-8") as f:
        f.write(f"\n{stuk}\n")

    uit = bouw(uitvoer, kopie)

    assert uit.returncode == 1
    assert "docs/" in uit.stderr or "kop bestaat niet" in uit.stderr
    assert uitvoer.read_text(encoding="utf-8") == "vorige pagina"


def test_html_in_de_markdown_blijft_tekst(kopie, tmp_path):
    with open(kopie / "docs" / "concept.md", "a", encoding="utf-8") as f:
        f.write("\n<script>alert(1)</script>\n")
    uitvoer = tmp_path / "index.html"
    assert bouw(uitvoer, kopie).returncode == 0
    assert "<script" not in uitvoer.read_text(encoding="utf-8")
