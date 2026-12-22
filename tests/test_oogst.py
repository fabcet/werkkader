"""Gedrag van scripts/oogst.py, langs de opdrachtregel, met een nep-GitHub en een echt git-repo als werkkader."""
import json

import pytest
from leerlus_hulp import Opstelling, oordeel

WEEK = "voorstel/het-huis/2026-w51"


@pytest.fixture
def o(tmp_path):
    o = Opstelling(tmp_path)
    o.git(o.map / "project", "config", "werkkader.oogst", "het huis")
    o.gh("repo", {"nameWithOwner": "eigenaar/huis"})
    # Week 51 loopt in Belgische tijd van 2026-12-14 00:00 tot 2026-12-21 00:00; GitHub geeft UTC.
    o.issues("eigenaar/huis",
             (1, "Meten", "2026-12-13T23:00:00Z", "eigenaar"),
             (2, "Iets van hier", "2026-12-20T22:59:59Z", "eigenaar"),
             (3, "Te vroeg", "2026-12-13T22:59:59Z", "eigenaar"),
             (4, "Te laat", "2026-12-20T23:00:00Z", "eigenaar"),
             (5, "Van een ander", "2026-12-16T12:00:00Z", "vreemde"))
    return o


def oogst(o, wat, *args, **kw):
    return o.draai("oogst.py", wat, str(o.map / "project"), "--vandaag", "2026-12-22", *args, **kw)


def goed_en_niet():
    return {"lessen": [oordeel("het huis#1"), oordeel("het huis#2", elders=False, reden="geldt alleen hier")]}


def test_lijst_geeft_de_lessen_van_de_vorige_week_van_de_eigenaar(o):
    uit = oogst(o, "lijst")

    assert uit.returncode == 0, uit.stderr
    data = json.loads(uit.stdout)
    assert data["periode"] == "2026-w51"
    assert [k["id"] for k in data["lessen"]] == ["het huis#1", "het huis#2"]
    assert "1 issue" in uit.stderr and "Van een ander" not in uit.stdout + uit.stderr


def test_een_gemiste_week_kan_later_nog(o):
    uit = oogst(o, "lijst", "--week", "2026-w50")

    assert [k["id"] for k in json.loads(uit.stdout)["lessen"]] == ["het huis#3"]


def test_voorstel_bundelt_wat_de_toets_haalt_met_de_bron_op_een_eigen_tak(o):
    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 0, uit.stderr
    assert o.takken() == ["main", WEEK]
    assert o.main_ongemoeid()
    lessen = o.lees(WEEK, "best-practices/scripts.md")
    assert lessen.endswith("- **Meet eerst.** Dan pas wijzigen. Bron: het huis, 2026-12. Laatst bevestigd: 2026-12-22.")
    assert "Lees elke vorm." in lessen
    assert "Meet eerst." in o.tekst() and "Bron: het huis, 2026-12" in o.tekst()
    # De tekst kan openbaar worden: wat in het project blijft, staat er alleen als aantal in.
    assert "geldt alleen hier" not in o.tekst() and "geldt alleen hier" in uit.stdout


@pytest.mark.parametrize("vraag", ["elders", "ervaring", "werkwijze"])
def test_zonder_les_die_de_toets_haalt_komt_er_geen_voorstel(o, vraag):
    nee = {vraag: False, "reden": "daarom"}

    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", **nee), oordeel("het huis#2", **nee)]})

    assert uit.returncode == 0, uit.stderr
    assert o.takken() == ["main"]
    assert "geen voorstel" in uit.stdout


@pytest.mark.parametrize("lessen, fout", [
    ([oordeel("het huis#1")], "het huis#2"),
    ([oordeel("het huis#1"), oordeel("het huis#2"), oordeel("het huis#9")], "het huis#9"),
    ([oordeel("het huis#1"), oordeel("het huis#1"), oordeel("het huis#2")], "het huis#1"),
    ([oordeel("het huis#1", elders="ja"), oordeel("het huis#2")], "elders"),
    ([oordeel("het huis#1", elders=False), oordeel("het huis#2")], "reden"),
    ([oordeel("het huis#1", onderwerp="../README"), oordeel("het huis#2")], "onderwerp"),
    ([oordeel("het huis#1", les="een\n- **Twee.** regels"), oordeel("het huis#2")], "één regel"),
], ids=["ontbreekt", "onbekend", "dubbel", "geen-ja-of-nee", "nee-zonder-reden", "onbekend-onderwerp", "twee-regels"])
def test_een_onvolledig_oordeel_geeft_een_fout_en_geen_tak(o, lessen, fout):
    uit = oogst(o, "voorstel", oordelen={"lessen": lessen})

    assert uit.returncode == 2
    assert fout in uit.stderr and "Traceback" not in uit.stderr
    assert o.takken() == ["main"]


def test_dezelfde_titel_bevestigt_een_bestaande_les(o):
    o.zet("best-practices/scripts.md", "# Scripts\n\n- **Meet eerst.** Oud. Bron: een winkel, 2026-11. "
                                       "Laatst bevestigd: 2026-11-30.\n")
    o.op_main()

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 0, uit.stderr
    assert o.lees(WEEK, "best-practices/scripts.md").splitlines()[2:] == [
        "- **Meet eerst.** Oud. Bron: een winkel, 2026-11. Laatst bevestigd: 2026-12-22."]
    assert "twee projecten" in o.tekst()


@pytest.mark.parametrize("veld", ["titel", "les"])
def test_een_verboden_woord_houdt_het_voorstel_tegen(o, veld):
    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", **{veld: "Vraag het Zilverberg."}),
                                                    oordeel("het huis#2")]})

    assert uit.returncode == 2
    assert "Zilverberg" not in uit.stdout + uit.stderr
    assert o.takken() == ["main"] and not (o.map / "voorstel.md").exists()


def test_zonder_woordenlijst_geen_voorstel(o):
    (o.map / "woorden" / "alle").unlink()

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 2
    assert o.takken() == ["main"]


def test_een_bestaand_voorstel_wordt_niet_overschreven(o):
    oogst(o, "voorstel", oordelen=goed_en_niet())
    eerst = o.git(o.map / "remote.git", "rev-parse", WEEK)

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 2 and WEEK in uit.stderr
    assert o.git(o.map / "remote.git", "rev-parse", WEEK) == eerst


def test_een_project_zonder_instelling_oogst_niet(o):
    o.git(o.map / "project", "config", "--unset", "werkkader.oogst")

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 2 and "werkkader.oogst" in uit.stderr
    assert o.takken() == ["main"]


def test_de_clone_blijft_zoals_ze_was(o):
    (o.clone / "eigen-werk.txt").write_text("x", encoding="utf-8")

    oogst(o, "voorstel", oordelen=goed_en_niet())

    assert o.git(o.clone, "status", "--porcelain") == "?? eigen-werk.txt"
    assert o.git(o.clone, "branch", "--format=%(refname:short)") == "main"
    assert len(o.git(o.clone, "worktree", "list").splitlines()) == 1


@pytest.mark.parametrize("les", ["Zie https://voorbeeld.be/x.", "Zie eigenaar/huis.", "Zoals in #12.", "Zie ticket 12."],
                         ids=["link", "repo", "nummer", "ticket"])
def test_een_les_met_een_link_repo_of_ticketnummer_wordt_geweigerd(o, les):
    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", les=les), oordeel("het huis#2")]})

    assert uit.returncode == 2 and "het huis#1" in uit.stderr
    assert o.takken() == ["main"]


def test_ook_de_eigen_woordenlijst_van_het_project_telt(o):
    (o.map / "woorden" / "huis").write_text("Kwikstaart\n", encoding="utf-8")

    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", les="Vraag Kwikstaart."),
                                                    oordeel("het huis#2")]})

    assert uit.returncode == 2 and "Kwikstaart" not in uit.stderr
    assert o.takken() == ["main"]


def test_kleur_in_de_git_config_omzeilt_de_woordcontrole_niet(o):
    o.git(o.clone, "config", "--global", "color.ui", "always")

    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", les="Vraag Zilverberg."),
                                                    oordeel("het huis#2")]})

    assert uit.returncode == 2
    assert o.takken() == ["main"]


def test_een_project_met_klanten_oogst_niet(o):
    (o.map / "klantprojecten").write_text("eigenaar/huis = een praktijk\n", encoding="utf-8")

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 2 and "klanten" in uit.stderr
    assert o.takken() == ["main"]


def test_zonder_plek_voor_de_tekst_komt_er_geen_tak(o):
    (o.map / "voorstel.md").mkdir()

    uit = oogst(o, "voorstel", oordelen=goed_en_niet())

    assert uit.returncode == 2 and "Traceback" not in uit.stderr
    assert o.takken() == ["main"]


def test_een_titel_zonder_punt_bevestigt_ook(o):
    o.zet("best-practices/scripts.md", "# Scripts\n\n- **Meet eerst.** Oud. Bron: het huis, 2026-11. "
                                       "Laatst bevestigd: 2026-11-30.\n")
    o.op_main()

    oogst(o, "voorstel", oordelen={"lessen": [oordeel("het huis#1", titel="Meet eerst"), oordeel("het huis#2")]})

    assert o.lees(WEEK, "best-practices/scripts.md").lower().count("meet eerst") == 1


def test_een_id_dat_geen_tekst_is_geeft_een_fout(o):
    uit = oogst(o, "voorstel", oordelen={"lessen": [oordeel(["het huis#1"])]})

    assert uit.returncode == 2 and "Traceback" not in uit.stderr
