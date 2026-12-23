"""Gedrag van scripts/sync.py, langs de opdrachtregel (de enige seam)."""
import json
import pathlib
import subprocess
import sys

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
SYNC = WERKKADER / "scripts" / "sync.py"
ALLE = (WERKKADER / "afspraken" / "alle.md").read_text(encoding="utf-8")


def sync(repo, *opties):
    return subprocess.run([sys.executable, str(SYNC), *opties, str(repo)],
                          capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    return tmp_path


def test_vult_een_leeg_blok_in_agents_md(repo):
    (repo / "AGENTS.md").write_text(
        "# Project\n\n<!-- werkkader:begin alle -->\n<!-- werkkader:end alle -->\n", encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == (
        "# Project\n\n<!-- werkkader:begin alle -->\n" + ALLE + "<!-- werkkader:end alle -->\n")


def test_maakt_agents_md_met_het_blok_alle_als_ze_ontbreekt(repo):
    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == (
        "<!-- werkkader:begin alle -->\n" + ALLE + "<!-- werkkader:end alle -->\n")


def test_zet_de_verwijzing_bovenaan_claude_md_en_laat_de_rest_staan(repo):
    (repo / "CLAUDE.md").write_text("# Project\n\nEigen regel.\n", encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n\n# Project\n\nEigen regel.\n"


def test_maakt_claude_md_met_alleen_de_verwijzing_als_ze_ontbreekt(repo):
    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n"


def test_een_tweede_sync_verandert_niets(repo):
    (repo / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text(
        "<!-- werkkader:begin alle -->\noud\n<!-- werkkader:end alle -->\n\nEigen deel.\n", encoding="utf-8")
    sync(repo)
    claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == claude == "@AGENTS.md\n\n# Project\n"
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == agents
    assert agents.endswith("<!-- werkkader:end alle -->\n\nEigen deel.\n")


def test_check_meldt_een_afwijkend_blok_en_schrijft_niets(repo):
    (repo / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    agents = "<!-- werkkader:begin alle -->\noud\n<!-- werkkader:end alle -->\n"
    (repo / "AGENTS.md").write_text(agents, encoding="utf-8")

    uit = sync(repo, "--check")

    assert uit.returncode == 1
    assert "alle" in uit.stdout + uit.stderr
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == agents


def test_check_is_stil_na_een_sync(repo):
    (repo / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    sync(repo)

    uit = sync(repo, "--check")

    assert uit.returncode == 0, uit.stderr
    assert uit.stdout + uit.stderr == ""


def test_check_meldt_een_ontbrekende_verwijzing_en_schrijft_niets(repo):
    sync(repo)
    (repo / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")

    uit = sync(repo, "--check")

    assert uit.returncode == 1
    assert "@AGENTS.md" in uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "# Project\n"


def test_check_schrijft_geen_bestanden_die_ontbreken(repo):
    uit = sync(repo, "--check")

    assert uit.returncode == 1
    assert list(repo.iterdir()) == []


def test_een_verwijzing_lager_in_claude_md_blijft_staan_en_de_rest_is_ongemoeid(repo):
    eigen = "# Project\n\n```\n@AGENTS.md\n```\n"
    (repo / "CLAUDE.md").write_text(eigen, encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n\n" + eigen


def test_een_verwijzing_zonder_regeleinde_telt_als_eerste_regel(repo):
    (repo / "CLAUDE.md").write_text("@AGENTS.md", encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md"


def test_een_verwijzing_met_crlf_telt_als_eerste_regel(repo):
    (repo / "CLAUDE.md").write_bytes(b"@AGENTS.md\r\n\r\n# Project\r\n")

    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert (repo / "CLAUDE.md").read_bytes() == b"@AGENTS.md\r\n\r\n# Project\r\n"


def test_een_onbekend_blok_geeft_een_fout_en_schrijft_niets(repo):
    agents = "<!-- werkkader:begin bestaat-niet -->\n<!-- werkkader:end bestaat-niet -->\n"
    (repo / "AGENTS.md").write_text(agents, encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 1
    assert "bestaat-niet" in uit.stderr
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == agents
    assert not (repo / "CLAUDE.md").exists()


def test_een_map_die_niet_bestaat_geeft_een_fout(tmp_path):
    uit = sync(tmp_path / "bestaat-niet")

    assert uit.returncode == 2
    assert "bestaat-niet" in uit.stderr
    assert "Traceback" not in uit.stderr


def instellingen(repo):
    return json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))


def test_zet_het_venster_voor_het_samenvatten_in_de_instellingen_van_het_project(repo):
    uit = sync(repo)

    assert uit.returncode == 0, uit.stderr
    assert instellingen(repo) == {"autoCompactWindow": 185000}


def test_laat_de_andere_instellingen_van_het_project_staan(repo):
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(
        '{"permissions": {"allow": ["Bash(één:*)"]}, "autoCompactWindow": 500000, "model": "opus"}', encoding="utf-8")

    sync(repo)

    assert instellingen(repo) == {"permissions": {"allow": ["Bash(één:*)"]}, "autoCompactWindow": 185000, "model": "opus"}
    assert "één" in (repo / ".claude" / "settings.json").read_text(encoding="utf-8")


def test_check_meldt_een_afwijkend_venster_en_schrijft_niets(repo):
    sync(repo)
    pad = repo / ".claude" / "settings.json"
    pad.write_text("{}", encoding="utf-8")

    uit = sync(repo, "--check")

    assert uit.returncode == 1
    assert "autoCompactWindow in .claude/settings.json" in uit.stderr
    assert pad.read_text(encoding="utf-8") == "{}"


@pytest.mark.parametrize("inhoud", ["{geen json", "[]"])
def test_onleesbare_instellingen_geven_een_fout_en_er_wordt_niets_geschreven(repo, inhoud):
    (repo / ".claude").mkdir()
    pad = repo / ".claude" / "settings.json"
    pad.write_text(inhoud, encoding="utf-8")

    uit = sync(repo)

    assert uit.returncode == 1
    assert "settings.json" in uit.stderr and "Traceback" not in uit.stderr
    assert pad.read_text(encoding="utf-8") == inhoud
    assert not (repo / "AGENTS.md").exists()
