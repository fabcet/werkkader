"""Gedrag van de git-hooks in hooks/, zoals git ze aanroept: een commit in een wegwerprepo met core.hooksPath.

Lijsten in een tijdelijke map ($WERKKADER_WOORDEN). gitleaks wordt vervangen door `true`: dat test deze suite niet.
Alleen verzonnen woorden.
"""
import os
import pathlib
import shutil
import subprocess

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
UV = shutil.which("uv") or str(pathlib.Path.home() / ".local" / "bin" / "uv")


@pytest.fixture
def woorden(tmp_path):
    map_ = tmp_path / "woorden"
    map_.mkdir()
    (map_ / "alle").write_text("zorro\n", encoding="utf-8")
    return map_


def maak_repo(tmp_path, woorden, origin="https://github.com/iemand/project.git"):
    repo = tmp_path / "repo"
    env = {**os.environ, "WERKKADER_WOORDEN": str(woorden), "GITLEAKS": "true", "UV": UV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for opdracht in (["init", "-q", str(repo)], ["-C", str(repo), "config", "core.hooksPath", str(WERKKADER / "hooks")],
                     ["-C", str(repo), "remote", "add", "origin", origin]):
        subprocess.run(["git", *opdracht], check=True, env=env)
    return repo, env


def commit(repo, env, tekst, bericht="iets"):
    (repo / "a.md").write_text(tekst, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "a.md"], check=True, env=env)
    return subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", bericht], capture_output=True, text=True, env=env)


def test_weigert_een_verboden_woord(tmp_path, woorden):
    repo, env = maak_repo(tmp_path, woorden)

    uit = commit(repo, env, "zorro is thuis\n")

    assert uit.returncode != 0
    assert "verboden woord" in uit.stderr and "zorro" not in uit.stderr.lower()


def test_laat_een_id_door(tmp_path, woorden):
    repo, env = maak_repo(tmp_path, woorden)

    uit = commit(repo, env, "person.zorro is thuis\n")

    assert uit.returncode == 0, uit.stderr


@pytest.mark.parametrize("origin", ["https://github.com/iemand/werkkader.git", "git@github.com:iemand/werkkader.git",
                                    "https://github.com/iemand/werkkader"])
def test_in_werkkader_telt_ook_de_lijst_van_werkkader(tmp_path, woorden, origin):
    (woorden / "werkkader").write_text("bernardo\n", encoding="utf-8")
    repo, env = maak_repo(tmp_path, woorden, origin)

    uit = commit(repo, env, "bernardo schreef dit\n")

    assert uit.returncode != 0 and "verboden woord" in uit.stderr


def test_in_een_andere_repo_telt_de_lijst_van_werkkader_niet(tmp_path, woorden):
    (woorden / "werkkader").write_text("bernardo\n", encoding="utf-8")
    repo, env = maak_repo(tmp_path, woorden, "https://github.com/iemand/project-b.git")

    uit = commit(repo, env, "bernardo schreef dit\n")

    assert uit.returncode == 0, uit.stderr


def test_zonder_lijst_alle_geen_commit(tmp_path, woorden):
    (woorden / "alle").unlink()
    repo, env = maak_repo(tmp_path, woorden)

    uit = commit(repo, env, "niets bijzonders\n")

    assert uit.returncode != 0
    assert "woordcontrole faalde" in uit.stderr


def test_weigert_een_verboden_woord_in_het_commitbericht(tmp_path, woorden):
    repo, env = maak_repo(tmp_path, woorden)

    uit = commit(repo, env, "niets bijzonders\n", bericht="Werk van zorro")

    assert uit.returncode != 0 and "verboden woord" in uit.stderr


def test_in_werkkader_telt_de_lijst_van_werkkader_ook_in_het_commitbericht(tmp_path, woorden):
    (woorden / "werkkader").write_text("bernardo\n", encoding="utf-8")
    repo, env = maak_repo(tmp_path, woorden, "https://github.com/iemand/werkkader.git")

    uit = commit(repo, env, "niets bijzonders\n", bericht="Zie bernardo-project issue 5")

    assert uit.returncode != 0 and "verboden woord" in uit.stderr


def test_verouderde_blokken_geven_een_waarschuwing_maar_de_commit_gaat_door(tmp_path, woorden):
    repo, env = maak_repo(tmp_path, woorden)
    (repo / "AGENTS.md").write_text("<!-- werkkader:begin alle -->\noud\n<!-- werkkader:end alle -->\n",
                                    encoding="utf-8")

    uit = commit(repo, env, "niets bijzonders\n")

    assert uit.returncode == 0, uit.stderr
    assert "waarschuwing" in uit.stderr


def test_zonder_agents_md_geen_waarschuwing(tmp_path, woorden):
    repo, env = maak_repo(tmp_path, woorden)

    uit = commit(repo, env, "niets bijzonders\n")

    assert uit.returncode == 0 and "waarschuwing" not in uit.stderr
