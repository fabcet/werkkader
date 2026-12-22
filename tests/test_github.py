"""Gedrag van scripts/github.py, langs de opdrachtregel, met een nagebootste gh. Alleen verzonnen woorden."""
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
MERK = "\n\n> *Door Claude, in een sessie.*\n"


class Stand:
    def __init__(self, map_):
        self.map = map_
        (map_ / "bin").mkdir()
        gh = map_ / "bin" / "gh"
        gh.write_text(f"#!{sys.executable}\nimport json, os, sys\n"
                      "json.dump([sys.argv[1:], sys.stdin.read()], open(os.environ['GH_LOG'], 'w'))\n")
        gh.chmod(0o755)
        (map_ / "woorden").mkdir()
        (map_ / "woorden" / "alle").write_text("zorro\n")
        (map_ / "woorden" / "proef").write_text("bernardo\n")
        self.repo = map_ / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "remote", "add", "origin", "https://voorbeeld.test/x/proef.git"],
                       check=True)
        self.script = WERKKADER / "scripts" / "github.py"

    def draai(self, *args, tekst="Een tekst." + MERK, **env):
        bestand = self.map / "tekst.md"
        if tekst is not None:
            bestand.write_text(tekst, encoding="utf-8")
        args = [str(bestand) if a == "T" else a for a in args]
        env = {**os.environ, "PATH": f"{self.map / 'bin'}:{os.environ['PATH']}", "GH_LOG": str(self.map / "log"),
               "WERKKADER_WOORDEN": str(self.map / "woorden"), "UV": shutil.which("uv") or "uv", **env}
        return subprocess.run([sys.executable, str(self.script), *args], cwd=self.repo, env=env, capture_output=True,
                              text=True, timeout=60)

    @property
    def geplaatst(self):
        log = self.map / "log"
        return json.loads(log.read_text()) if log.exists() else None


@pytest.fixture
def s(tmp_path):
    return Stand(tmp_path)


def test_een_schone_tekst_gaat_naar_github(s):
    uit = s.draai("issue", "create", "--titel", "Een titel", "--tekst", "T", "--label", "les")

    assert uit.returncode == 0, uit.stderr
    assert s.geplaatst == [["issue", "create", "--title=Een titel", "--label=les", "--body-file=-"], "Een tekst." + MERK]


def test_een_sub_issue_hangt_onder_het_ticket(s):
    uit = s.draai("issue", "create", "--titel", "Stuk 1", "--tekst", "T", "--parent", "12", "--label", "les")

    assert uit.returncode == 0, uit.stderr
    assert s.geplaatst[0] == ["issue", "create", "--title=Stuk 1", "--parent=12", "--label=les", "--body-file=-"]


def test_een_pr_heeft_geen_merkteken_nodig(s):
    assert s.draai("pr", "create", "--titel", "T1", "--tekst", "T", "--head", "tak", "--draft", tekst="Tekst\n").returncode == 0
    assert s.geplaatst[0] == ["pr", "create", "--title=T1", "--head=tak", "--draft", "--body-file=-"]


def test_alleen_de_titel_wijzigen(s):
    assert s.draai("pr", "edit", "5", "--titel", "Nieuw").returncode == 0
    assert s.geplaatst[0] == ["pr", "edit", "5", "--title=Nieuw"]


@pytest.mark.parametrize("args,tekst", [
    (["issue", "create", "--titel", "Een titel", "--tekst", "T"], "zorro was hier" + MERK),
    (["issue", "create", "--titel", "Voor Zorro", "--tekst", "T"], "Een tekst." + MERK),
    (["issue", "create", "--titel", "Een titel", "--tekst", "T", "--label", "zorro"], "Een tekst." + MERK),
    (["issue", "comment", "5", "--tekst", "T"], "bernardo was hier" + MERK),
    (["pr", "edit", "5", "--titel", "zorro"], None),
], ids=["tekst", "titel", "label", "lijst-van-het-repo", "titel-wijzigen"])
def test_een_verboden_woord_komt_er_niet_op(s, args, tekst):
    uit = s.draai(*args, tekst=tekst)

    assert uit.returncode == 1 and s.geplaatst is None
    assert "zorro" not in (uit.stdout + uit.stderr).lower() and "bernardo" not in uit.stderr


def test_zonder_lijst_komt_er_niets_op(s):
    (s.map / "woorden" / "alle").unlink()

    assert s.draai("issue", "comment", "5", "--tekst", "T").returncode == 1 and s.geplaatst is None


def test_zonder_uv_komt_er_niets_op(s):
    assert s.draai("issue", "comment", "5", "--tekst", "T", UV="/bestaat/niet").returncode == 1 and s.geplaatst is None


@pytest.mark.parametrize("weg", ["hooks/woorden.sh", "scripts/woordcontrole.py"])
def test_zonder_de_controle_zelf_komt_er_niets_op(s, weg):
    kopie = s.map / "werkkader"
    for map_ in ("hooks", "scripts"):
        shutil.copytree(WERKKADER / map_, kopie / map_, ignore=shutil.ignore_patterns("__pycache__"))
    s.script = kopie / "scripts" / "github.py"
    assert s.draai("issue", "comment", "5", "--tekst", "T").returncode == 0
    (s.map / "log").unlink()
    (kopie / weg).unlink()

    assert s.draai("issue", "comment", "5", "--tekst", "T").returncode == 1 and s.geplaatst is None


@pytest.mark.parametrize("args,tekst", [
    (["issue", "comment", "5", "--tekst", "T"], "Zonder merkteken\n"),
    (["issue", "comment", "5", "--tekst", "T"], " \n"),
    (["issue", "comment", "5", "--tekst", "/bestaat/niet"], None),
    (["issue", "comment", "5"], None),
    (["issue", "create", "--tekst", "T"], "Tekst" + MERK),
    (["issue", "comment", "--tekst", "T"], "Tekst" + MERK),
    (["issue", "edit", "5", "--tekst", "T", "--draft"], "Tekst" + MERK),
    (["issue", "comment", "5", "--tekst", "T", "--parent", "12"], "Tekst" + MERK),
], ids=["merkteken", "leeg", "onleesbaar", "geen-tekst", "geen-titel", "geen-nummer", "optie-past-niet", "parent-past-niet"])
def test_een_onvolledige_opdracht_wordt_geweigerd(s, args, tekst):
    uit = s.draai(*args, tekst=tekst)

    assert uit.returncode == 1 and s.geplaatst is None and "niets geplaatst" in uit.stderr
