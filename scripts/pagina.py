#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py==4.0.0", "mdurl==0.1.2"]
# ///
"""Maakt één HTML-pagina over het werkkader uit de Markdown, zonder scripts en zonder iets van buiten.

    uv run scripts/pagina.py [--bron <repo>] [<uitvoer>]        (standaard _site/index.html)

Bronnen: het deel Principes uit README.md, docs/concept.md, docs/metafoor.md, docs/besluiten.md,
GLOSSARY.md en de platen in docs/platen/. De Markdown is de enige bron: pas de HTML nooit aan.

Een link naar een bron, en een nummer van een besluit, wijst naar de plek op de pagina. Een ander bestand
in het repo wordt een link naar GitHub. Bestaat een bestand, kop of besluit niet, dan stopt het script met
exitcode 1 en schrijft het niets. De nummers op de regel "Elders" in docs/besluiten.md blijven tekst.
"""

import argparse
import html
import pathlib
import posixpath
import re
import sys
import unicodedata
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token

GITHUB = "https://github.com/fabcet/werkkader/blob/main/"
# Voorvoegsel van de ankers -> bronbestand. De volgorde is die van de pagina.
DELEN = {
    "principes": "README.md",
    "concept": "docs/concept.md",
    "metafoor": "docs/metafoor.md",
    "besluiten": "docs/besluiten.md",
    "woordenlijst": "GLOSSARY.md",
}
# README.md staat er maar voor één deel op: een link ernaar gaat naar GitHub.
OP_DE_PAGINA = {bestand: deel for deel, bestand in DELEN.items() if deel != "principes"}

REEKS = r"\d{1,3}(?:(?:, | en | tot )\d{1,3})*(?![\d-])"
VERWIJZING = re.compile(rf"\b(?:[Bb]esluit(?:en)?|Vervangen door) {REEKS}|\({REEKS}\)")


class Fout(Exception):
    """De bron klopt niet: geen pagina."""


def slug(tekst: str) -> str:
    """Anker zoals GitHub het maakt: kleine letters, leestekens weg, spatie wordt een streepje."""
    tekst = unicodedata.normalize("NFC", tekst).lower()
    return re.sub(r"[^\w\- ]", "", tekst).strip().replace(" ", "-")


def platte_tekst(inline: Token) -> str:
    return "".join(t.content for t in inline.children or [] if t.type in ("text", "code_inline"))


def nummers_elders(tekst: str) -> set[int]:
    regel = re.search(r"^Elders: (.+)$", tekst, flags=re.M)
    elders: set[int] = set()
    for van, tot in re.findall(r"(\d+)(?: tot (\d+))?", regel.group(1) if regel else ""):
        elders |= set(range(int(van), int(tot or van) + 1))
    return elders


class Pagina:
    def __init__(self, bron: pathlib.Path):
        self.bron = bron.resolve()
        self.md = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable("table")
        besluiten = self.lees(DELEN["besluiten"])
        self.besluiten = {int(n) for n in re.findall(r"^- \*\*(\d+)\.\*\*", besluiten, flags=re.M)}
        self.elders = nummers_elders(besluiten)
        self.ankers: set[str] = set()
        self.inhoud: list[tuple[int, str, str]] = []

    def lees(self, pad: str) -> str:
        try:
            return (self.bron / pad).read_text(encoding="utf-8")
        except OSError as fout:
            raise Fout(f"{pad} is niet leesbaar ({type(fout).__name__})") from fout

    def anker(self, naam: str) -> str:
        if naam in self.ankers:
            raise Fout(f"twee keer hetzelfde anker: {naam}")
        self.ankers.add(naam)
        return naam

    # Links

    def adres(self, href: str, bestand: str) -> str:
        """Het adres op de pagina, of op GitHub, voor een link uit `bestand`."""
        if re.match(r"(https?|mailto):", href):
            return href
        pad, _, kop = unquote(href).partition("#")
        doel = posixpath.normpath(posixpath.join(posixpath.dirname(bestand), pad)) if pad else bestand
        if doel in OP_DE_PAGINA:
            deel = OP_DE_PAGINA[doel]
            return f"#{deel}-{kop}" if kop else f"#{deel}"
        if doel.startswith("..") or not (self.bron / doel).exists():
            raise Fout(f"{bestand}: link naar {href}, maar dat bestaat niet")
        return GITHUB + doel + (f"#{kop}" if kop else "")

    def met_besluiten(self, tekst: str, bestand: str) -> list[Token]:
        """Knipt een stuk tekst op en maakt van elk nummer van een besluit een link."""
        uit: list[Token] = []

        def voeg_toe(stuk: str) -> None:
            if stuk:
                uit.append(Token("text", "", 0, content=stuk))

        plek = 0
        for verwijzing in VERWIJZING.finditer(tekst):
            for m in re.finditer(r"\d+", verwijzing.group()):
                nr, begin = int(m.group()), verwijzing.start() + m.start()
                if nr not in self.besluiten:
                    if nr in self.elders:
                        continue
                    raise Fout(f"{bestand}: besluit {nr} bestaat niet")
                voeg_toe(tekst[plek:begin])
                uit.append(Token("link_open", "a", 1, attrs={"href": f"#besluit-{nr}"}))
                voeg_toe(m.group())
                uit.append(Token("link_close", "a", -1))
                plek = verwijzing.start() + m.end()
        voeg_toe(tekst[plek:])
        return uit

    def plaat(self, token: Token, bestand: str) -> Token:
        src = str(token.attrs["src"])
        pad = posixpath.normpath(posixpath.join(posixpath.dirname(bestand), src))
        if not pad.endswith(".svg") or pad.startswith(".."):
            raise Fout(f"{bestand}: {src} is geen svg in het repo")
        svg = self.lees(pad)
        for naam in re.findall(r'\bid="([^"]+)"', svg):
            self.anker(naam)
        svg = svg[svg.index("<svg"):].strip()
        naam = html.escape(pathlib.PurePosixPath(pad).stem)
        return Token("html_inline", "", 0, content=(
            f'<span class="plaat" data-plaat="{naam}" role="group" tabindex="0" aria-label="Plaat {naam}">{svg}</span>'
            '<span class="tip">Schuif de plaat opzij om alles te zien.</span>'))

    def inline(self, token: Token, bestand: str) -> None:
        uit: list[Token] = []
        in_link = False
        for kind in token.children or []:
            if kind.type == "link_open":
                in_link = True
                kind.attrs["href"] = self.adres(str(kind.attrs["href"]), bestand)
            elif kind.type == "link_close":
                in_link = False
            elif kind.type == "image":
                kind = self.plaat(kind, bestand)
            elif kind.type == "text" and not in_link:
                uit += self.met_besluiten(kind.content, bestand)
                continue
            uit.append(kind)
        token.children = uit

    # Blokken

    def deel(self, naam: str, tekst: str) -> str:
        bestand = DELEN[naam]
        tokens = self.md.parse(tekst)
        eerste_kop = True
        for i, t in enumerate(tokens):
            if t.type == "heading_open":
                kop, niveau = platte_tekst(tokens[i + 1]), int(t.tag[1])
                # De eerste kop is de titel van het deel (h2); al de rest zakt één niveau.
                t.attrs["id"] = self.anker(naam if eerste_kop else f"{naam}-{slug(kop)}")
                niveau = 2 if eerste_kop else niveau + 1
                eerste_kop = False
                t.tag = tokens[i + 2].tag = f"h{niveau}"
                self.inhoud.append((niveau, str(t.attrs["id"]), kop))
            elif t.type == "inline" and naam == "besluiten" and tokens[i - 2].type == "list_item_open":
                if m := re.match(r"\*\*(\d+)\.\*\*", t.content):
                    tokens[i - 2].attrs["id"] = self.anker(f"besluit-{m.group(1)}")
            elif t.type == "inline" and naam == "woordenlijst" and tokens[i - 1].type == "paragraph_open":
                if m := re.match(r"\*\*([^*]+)\*\*:", t.content):
                    tokens[i - 1].attrs["id"] = self.anker(f"term-{slug(m.group(1))}")
        self.tabellen(tokens)
        for t in tokens:
            if t.type == "inline":
                self.inline(t, bestand)
        lijf = self.md.renderer.render(tokens, self.md.options, {})
        lijf = lijf.replace("<table", '<div class="tabel"><table').replace("</table>", "</table></div>")
        return f'<section aria-labelledby="{naam}">\n{lijf}</section>\n'

    @staticmethod
    def tabellen(tokens: list[Token]) -> None:
        """Geeft elke cel de naam van haar kolom, voor de kaarten op een smal scherm.

        De rollen staan er omdat een browser een tabel met `display: block` niet meer als tabel voorleest.
        """
        rollen = {"table_open": "table", "tr_open": "row", "th_open": "columnheader", "td_open": "cell",
                  "thead_open": "rowgroup", "tbody_open": "rowgroup"}
        kolommen: list[str] = []
        kolom = 0
        for i, t in enumerate(tokens):
            if t.type in rollen:
                t.attrs["role"] = rollen[t.type]
            if t.type == "table_open":
                kolommen = []
            elif t.type == "th_open":
                kolommen.append(platte_tekst(tokens[i + 1]))
            elif t.type == "tr_open":
                kolom = 0
            elif t.type == "td_open":
                t.attrs["data-kolom"] = kolommen[kolom]
                kolom += 1

    def principes(self) -> str:
        m = re.search(r"^## Principes\n.*?(?=^## |\Z)", self.lees("README.md"), flags=re.M | re.S)
        if not m:
            raise Fout("README.md heeft geen deel Principes")
        return m.group()

    def inhoudstafel(self) -> str:
        """De delen, met de koppen eronder dichtgeklapt: anders vult de lijst drie schermen van een telefoon."""
        delen: list[tuple[str, list[str]]] = []
        for niveau, anker, kop in self.inhoud:
            link = f'<a href="#{html.escape(anker)}">{html.escape(kop)}</a>'
            if niveau == 2:
                delen.append((link, []))
            elif niveau == 3:
                delen[-1][1].append(f"<li>{link}</li>")
        uit = []
        for link, koppen in delen:
            onder = f"<details><summary>{len(koppen)} onderdelen</summary><ul>{''.join(koppen)}</ul></details>"
            uit.append(f"<li>{link}{onder if koppen else ''}</li>")
        return "<ul>\n" + "\n".join(uit) + "\n</ul>"

    def maak(self) -> str:
        delen = [self.deel(naam, self.principes() if naam == "principes" else self.lees(bestand))
                 for naam, bestand in DELEN.items()]
        self.anker("inhoud")
        pagina = SJABLOON.replace("@STIJL@", STIJL).replace("@INHOUD@", self.inhoudstafel())
        pagina = pagina.replace("@DELEN@", "".join(delen))
        for doel in re.findall(r'<a href="#([^"]*)"', pagina):
            if html.unescape(unquote(doel)) not in self.ankers:
                raise Fout(f"link naar #{doel}, maar die kop bestaat niet")
        return pagina


STIJL = """
:root { color-scheme: light dark; --tekst: #222; --grond: #fff; --vlak: #f4f2ee; --lijn: #d6d1c7; --link: #8a2f12; --stil: #5c5750; }
@media (prefers-color-scheme: dark) {
  :root { --tekst: #e8e4dc; --grond: #1b1a18; --vlak: #272522; --lijn: #45413b; --link: #f0a07c; --stil: #b3aca1; }
}
* { box-sizing: border-box; }
html { scroll-padding-top: 1rem; -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--grond); color: var(--tekst); font: 1.0625rem/1.6 system-ui, sans-serif; overflow-wrap: anywhere; }
header, main, footer { max-width: 60rem; margin: 0 auto; padding: 1rem; }
h1, h2, h3, h4 { line-height: 1.25; }
h1 { font-size: 2rem; margin: 1rem 0 .5rem; }
h2 { font-size: 1.6rem; margin: 3rem 0 1rem; padding-top: 1.5rem; border-top: 3px solid var(--link); }
h3 { font-size: 1.25rem; margin: 2.25rem 0 .75rem; }
p, li { max-width: 44rem; }
li { margin: .4rem 0; }
ul, ol { padding-left: 1.4rem; }
a { color: var(--link); }
:target { background: var(--vlak); outline: .4rem solid var(--vlak); }
code { font-size: .9em; background: var(--vlak); padding: .1em .3em; border-radius: 3px; }
nav { background: var(--vlak); border: 1px solid var(--lijn); border-radius: 6px; padding: .75rem 1rem; }
summary { cursor: pointer; color: var(--stil); font-size: .95rem; }
footer { color: var(--stil); border-top: 1px solid var(--lijn); }
.naar-inhoud { position: fixed; right: .75rem; bottom: .75rem; background: var(--grond); border: 1px solid var(--lijn); border-radius: 6px; padding: .5rem .8rem; }
p:has(> .plaat) { max-width: none; }
.plaat { display: block; overflow-x: auto; background: #fff; border: 1px solid var(--lijn); border-radius: 6px; }
.plaat svg { display: block; }
.tip { display: none; color: var(--stil); font-size: .9rem; }
.tabel { overflow-x: auto; margin: 1.25rem 0; }
table { border-collapse: collapse; width: 100%; font-size: .95rem; line-height: 1.45; overflow-wrap: break-word; }
th, td { text-align: left; vertical-align: top; padding: .5rem .6rem; border: 1px solid var(--lijn); }
th { background: var(--vlak); }
@media (max-width: 60rem) { .tip { display: block; } }
@media (max-width: 48rem) {
  table, tbody, tr, td { display: block; }
  thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  tr { border: 1px solid var(--lijn); border-radius: 6px; margin: 0 0 1rem; padding: .6rem .8rem; }
  td { border: 0; padding: .3rem 0; overflow-wrap: anywhere; }
  td::before { content: attr(data-kolom); display: block; color: var(--stil); font-size: .85rem; }
  td:first-child { font-weight: 600; font-size: 1.1rem; }
}
@media print { .naar-inhoud, .tip { display: none; } }
"""

SJABLOON = """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>Het werkkader</title>
<link rel="icon" href="data:,">
<style>@STIJL@</style>
</head>
<body>
<header>
<h1>Het werkkader</h1>
<p>De gedeelde laag onder elk project: principes, concept, metafoor, besluiten en woordenlijst op één pagina.</p>
<nav id="inhoud" aria-label="Inhoud"><strong>Inhoud</strong>
@INHOUD@
</nav>
</header>
<main>
@DELEN@</main>
<footer><p>Gemaakt uit de Markdown in <a href="https://github.com/fabcet/werkkader">het repo werkkader</a>. Een wijziging gebeurt daar, niet hier.</p></footer>
<a class="naar-inhoud" href="#inhoud">Inhoud</a>
</body>
</html>
"""


def main() -> int:
    repo = pathlib.Path(__file__).resolve().parent.parent
    p = argparse.ArgumentParser(description="Maakt de HTML-pagina over het werkkader.")
    p.add_argument("uitvoer", nargs="?", type=pathlib.Path, default=repo / "_site" / "index.html")
    p.add_argument("--bron", type=pathlib.Path, default=repo, help="het repo met de Markdown")
    keuze = p.parse_args()
    try:
        pagina = Pagina(keuze.bron).maak()
    except Fout as fout:
        print(f"pagina: {fout}. Geen pagina geschreven.", file=sys.stderr)
        return 1
    keuze.uitvoer.parent.mkdir(parents=True, exist_ok=True)
    keuze.uitvoer.write_text(pagina, encoding="utf-8")
    print(f"pagina: {keuze.uitvoer} ({len(pagina.encode()) // 1024} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
