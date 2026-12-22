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
