"""Gedrag van scripts/maandronde.py, langs de opdrachtregel, met een nep-GitHub en een echt git-repo als werkkader."""
import json

import pytest
from leerlus_hulp import LES, OUDE_SHA, Opstelling, oordeel

TAK = "voorstel/maandronde/2026-12"
NIEUWE_SHA = "b" * 40


@pytest.fixture
def o(tmp_path):
    o = Opstelling(tmp_path)
    uitgaven(o)
    return o


def uitgaven(o, *nieuw, commit=None):
    """nieuw: (versie, datum van publicatie). De huidige versie is v1.3.2 van 2026-10-29."""
    o.gh("api-releases", [
        {"tag_name": v, "published_at": f"{d}T12:00:00Z", "draft": False, "prerelease": "-" in v}
        for v, d in (*nieuw, ("v1.3.2", "2026-10-29"), ("v1.3.1", "2026-10-04"))])
    for v, d in nieuw:
        o.gh(f"api-commits-{v}", {"sha": NIEUWE_SHA, "commit": {"committer": {"date": f"{commit or d}T12:00:00Z"}}})


def ronde(o, wat, **kw):
    return o.draai("maandronde.py", wat, "--vandaag", "2027-01-05", **kw)


def lijst(o):
    uit = ronde(o, "lijst")
    assert uit.returncode == 0, uit.stderr
    return json.loads(uit.stdout)


def leg_les(o, datum):
    o.zet("best-practices/scripts.md", "# Scripts\n\n" + LES.format(
        titel="Oud idee.", bron="het huis", datum=datum) + "\n")
    o.op_main()


# De basis

def test_een_versie_van_13_dagen_geeft_geen_voorstel(o):
    uitgaven(o, ("v1.4.0", "2026-12-23"))

    assert lijst(o)["basis"] is None
    uit = ronde(o, "voorstel", oordelen={"lessen": []})

    assert uit.returncode == 0, uit.stderr
    assert "geen voorstel" in uit.stdout
    assert o.takken() == ["main"]


def test_een_versie_van_14_dagen_geeft_een_voorstel(o):
    uitgaven(o, ("v1.4.0", "2026-12-22"))

    assert lijst(o)["basis"]["nieuw"] == "v1.4.0"
    uit = ronde(o, "voorstel", oordelen={"lessen": [], "basis": "Botst nergens met de eigen laag."})

    assert uit.returncode == 0, uit.stderr
    assert o.takken() == ["main", TAK] and o.main_ongemoeid()
    oud = (o.clone / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8").strip()
    assert o.lees(TAK, ".claude-plugin/marketplace.json") == (
        oud.replace(OUDE_SHA, NIEUWE_SHA).replace("v1.3.2 (2026-10-29)", "v1.4.0 (2026-12-22)"))
    assert "v1.4.0" in o.tekst() and "Botst nergens met de eigen laag." in o.tekst()


def test_de_nieuwste_rijpe_versie_telt_ook_als_er_een_jongere_is(o):
    uitgaven(o, ("v1.5.0", "2027-01-02"), ("v1.4.0", "2026-12-10"), ("v1.3.10", "2026-12-01"))

    assert lijst(o)["basis"]["nieuw"] == "v1.4.0"


def test_een_oude_uitgave_met_een_jonge_commit_is_niet_rijp(o):
    uitgaven(o, ("v1.4.0", "2026-12-01"), commit="2027-01-03")

    assert lijst(o)["basis"] is None


def test_een_voorlopige_versie_telt_niet(o):
    uitgaven(o, ("v1.4.0-beta.1", "2026-12-01"))

    assert lijst(o)["basis"] is None


def test_een_nieuwe_basis_vraagt_uitleg(o):
    uitgaven(o, ("v1.4.0", "2026-12-22"))

    uit = ronde(o, "voorstel", oordelen={"lessen": []})

    assert uit.returncode == 2 and "basis" in uit.stderr
    assert o.takken() == ["main"]


# Skills met een tool van één agent

def test_een_skill_met_een_tool_van_een_agent_wordt_gemeld(o):
    assert lijst(o)["skills"] == {}

    o.zet("skills/fout/SKILL.md", "---\nname: fout\ndescription: x\n---\n\nGebruik WebFetch.\n")
    o.op_main()

    assert lijst(o)["skills"] == {"fout": ["WebFetch"]}


# Herbekijken

def test_een_best_practice_van_31_dagen_komt_in_herbekijken_en_blijft_staan(o):
    leg_les(o, "2026-12-05")

    assert lijst(o)["herbekijken"] == ["Oud idee."]
    uit = ronde(o, "voorstel", oordelen={"lessen": []})

    assert uit.returncode == 0, uit.stderr
    assert "## Herbekijken" in o.tekst() and "Oud idee." in o.tekst()
    # Zonder antwoord blijft ze staan met een nieuwe datum (besluit 68).
    assert o.lees(TAK, "best-practices/scripts.md").splitlines()[2:] == [
        LES.format(titel="Oud idee.", bron="het huis", datum="2027-01-05")]


def test_een_best_practice_van_30_dagen_komt_niet_in_herbekijken(o):
    leg_les(o, "2026-12-06")

    assert lijst(o)["herbekijken"] == []


def test_van_ronde_tot_ronde_is_een_maand_ook_in_februari(o):
    leg_les(o, "2027-02-02")

    uit = o.draai("maandronde.py", "lijst", "--vandaag", "2027-03-02")

    assert json.loads(uit.stdout)["herbekijken"] == ["Oud idee."]


# Projecten met klanten

def klanten(o):
    (o.map / "klantprojecten").write_text("# repo = in gewone woorden\neigenaar/a = een praktijk\n"
                                          "eigenaar/b = een winkel\n", encoding="utf-8")
    # December loopt in Belgische tijd tot 2026-12-31 23:00 UTC.
    o.issues("eigenaar/a", (7, "Meten", "2026-12-31T22:59:59Z", "eigenaar"),
             (8, "Januari", "2026-12-31T23:00:00Z", "eigenaar"))
    o.issues("eigenaar/b", (3, "Ook meten", "2026-12-02T10:00:00Z", "eigenaar"))


def test_lijst_geeft_de_lessen_van_projecten_met_klanten_van_de_vorige_maand(o):
    klanten(o)

    assert [k["id"] for k in lijst(o)["lessen"]] == ["een praktijk#7", "een winkel#3"]


def test_een_les_die_twee_projecten_delen_komt_er_een_keer_in(o):
    klanten(o)

    uit = ronde(o, "voorstel", oordelen={"lessen": [oordeel("een praktijk#7"), oordeel("een winkel#3")]})

    assert uit.returncode == 0, uit.stderr
    assert o.lees(TAK, "best-practices/scripts.md").count("Meet eerst.") == 1
    assert "## Gedeeld door twee projecten" in o.tekst()
    assert "eigenaar/" not in o.tekst()


def test_een_project_dat_niet_te_lezen_is_geeft_een_fout(o):
    (o.map / "klantprojecten").write_text("eigenaar/weg = een praktijk\n", encoding="utf-8")

    uit = ronde(o, "lijst")

    assert uit.returncode == 2 and "Traceback" not in uit.stderr


def test_een_onleesbare_regel_in_de_klantprojecten_geeft_een_fout(o):
    (o.map / "klantprojecten").write_text("eigenaar/a\n", encoding="utf-8")

    uit = ronde(o, "lijst")

    assert uit.returncode == 2 and "regel 1" in uit.stderr


def test_twee_projecten_met_dezelfde_bron_geven_een_fout(o):
    (o.map / "klantprojecten").write_text("eigenaar/a = een praktijk\neigenaar/b = een praktijk\n", encoding="utf-8")

    uit = ronde(o, "lijst")

    assert uit.returncode == 2 and "een praktijk" in uit.stderr


@pytest.mark.parametrize("tool", ["ExitPlanMode", "SendMessage", "TaskCreate", "EnterWorktree"])
def test_ook_minder_bekende_tools_worden_gemeld(o, tool):
    o.zet("skills/fout/SKILL.md", f"---\nname: fout\ndescription: x\n---\n\nGebruik {tool}.\n")
    o.op_main()

    assert lijst(o)["skills"] == {"fout": [tool]}


def test_een_antwoord_van_github_in_een_andere_vorm_geeft_een_fout(o):
    o.gh("api-releases", {"message": "anders"})

    uit = ronde(o, "lijst")

    assert uit.returncode == 2 and "Traceback" not in uit.stderr
