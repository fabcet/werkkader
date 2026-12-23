"""Gedrag van hooks/pre-push, met een echte push naar een kale remote in een tijdelijke map."""
import os
import pathlib
import subprocess

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(map_, *opdracht, check=True):
    return subprocess.run(["git", "-C", str(map_), *opdracht], capture_output=True, text=True, env=ENV, check=check)


@pytest.fixture
def repo(tmp_path):
    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(tmp_path, "init", "-q", str(repo))
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "commit", "-q", "--allow-empty", "-m", "iets")
    git(repo, "config", "core.hooksPath", str(WERKKADER / "hooks"))
    return repo


def op_remote(repo, tak):
    return git(repo, "ls-remote", "origin", f"refs/heads/{tak}").stdout != ""


def test_weigert_main(repo):
    uit = git(repo, "push", "origin", "HEAD:main", check=False)

    assert uit.returncode != 0 and "geen push naar main" in uit.stderr
    assert not op_remote(repo, "main")


def test_weigert_main_naast_een_andere_tak(repo):
    uit = git(repo, "push", "origin", "HEAD:refs/heads/voorstel/iets", "HEAD:refs/heads/main", check=False)

    assert uit.returncode != 0
    assert not op_remote(repo, "main") and not op_remote(repo, "voorstel/iets")


def test_laat_main_door_met_push_naar_main(repo):
    git(repo, "config", "werkkader.pushNaarMain", "true")

    uit = git(repo, "push", "origin", "HEAD:refs/heads/main", check=False)

    assert uit.returncode == 0, uit.stderr
    assert op_remote(repo, "main")


def test_push_naar_main_false_weigert(repo):
    git(repo, "config", "werkkader.pushNaarMain", "false")

    assert git(repo, "push", "origin", "HEAD:refs/heads/main", check=False).returncode != 0


def test_laat_een_voorstel_door(repo):
    uit = git(repo, "push", "origin", "HEAD:refs/heads/voorstel/iets", check=False)

    assert uit.returncode == 0, uit.stderr
    assert op_remote(repo, "voorstel/iets")


# --- het slot op production: in elke repo, zonder uitschakelaar


@pytest.mark.parametrize("instelling", [None, "werkkader.pushNaarMain", "werkkader.pushNaarProduction"])
def test_weigert_production_ook_met_een_instelling(repo, instelling):
    if instelling:
        git(repo, "config", instelling, "true")

    uit = git(repo, "push", "origin", "HEAD:refs/heads/production", check=False)

    assert uit.returncode != 0 and "production" in uit.stderr
    assert not op_remote(repo, "production")


def test_weigert_production_naast_een_andere_tak(repo):
    git(repo, "config", "werkkader.pushNaarMain", "true")

    uit = git(repo, "push", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/production", check=False)

    assert uit.returncode != 0
    assert not op_remote(repo, "main") and not op_remote(repo, "production")


def test_weigert_production_zonder_de_tak_te_noemen(repo):
    # De opdracht noemt production niet: alleen git zelf weet waar deze push heen gaat.
    git(repo, "checkout", "-q", "-b", "production")
    git(repo, "config", "push.default", "current")

    uit = git(repo, "push", "origin", check=False)

    assert uit.returncode != 0 and "production" in uit.stderr
    assert not op_remote(repo, "production")


def test_weigert_het_wissen_en_bijwerken_van_production(repo):
    git(repo, "push", "--no-verify", "origin", "HEAD:refs/heads/production")
    voor = git(repo, "ls-remote", "origin", "refs/heads/production").stdout
    git(repo, "commit", "-q", "--allow-empty", "-m", "nog iets")

    assert git(repo, "push", "origin", "HEAD:production", check=False).returncode != 0
    assert git(repo, "push", "origin", ":production", check=False).returncode != 0
    assert voor and git(repo, "ls-remote", "origin", "refs/heads/production").stdout == voor


def test_een_tak_die_op_production_lijkt_mag(repo):
    uit = git(repo, "push", "origin", "HEAD:refs/heads/voorstel/production", check=False)

    assert uit.returncode == 0, uit.stderr


# --- het slot op de rijptijd: alleen de Action zet de tak vrijgegeven (besluit 144)


def test_weigert_het_maken_en_bijwerken_van_vrijgegeven(repo):
    assert git(repo, "push", "origin", "HEAD:refs/heads/vrijgegeven", check=False).returncode != 0
    assert not op_remote(repo, "vrijgegeven")

    git(repo, "push", "--no-verify", "origin", "HEAD:refs/heads/vrijgegeven")
    voor = git(repo, "ls-remote", "origin", "refs/heads/vrijgegeven").stdout
    git(repo, "commit", "-q", "--allow-empty", "-m", "nieuwer")
    uit = git(repo, "push", "origin", "HEAD:vrijgegeven", check=False)

    assert uit.returncode != 0 and "vrijgegeven" in uit.stderr
    assert voor and git(repo, "ls-remote", "origin", "refs/heads/vrijgegeven").stdout == voor


def test_een_tak_die_op_vrijgegeven_lijkt_mag(repo):
    uit = git(repo, "push", "origin", "HEAD:refs/heads/voorstel/vrijgegeven", check=False)

    assert uit.returncode == 0, uit.stderr
