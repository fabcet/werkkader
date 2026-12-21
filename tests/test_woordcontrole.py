"""Gedrag van scripts/woordcontrole.py, langs de opdrachtregel: tekst op stdin, lijsten in $VERBODEN_WOORDEN.

Alleen verzonnen woorden: een echt woord uit een lijst komt nooit in een test.
"""
import json
import os
import pathlib
import subprocess
import sys

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
WOORDCONTROLE = WERKKADER / "scripts" / "woordcontrole.py"
VOORBEELDEN = json.loads((WERKKADER / "tests" / "woordcontrole-voorbeelden.json").read_text(encoding="utf-8"))


def controle(tekst, *lijsten):
    env = {**os.environ, "VERBODEN_WOORDEN": os.pathsep.join(str(p) for p in lijsten)}
    return subprocess.run([sys.executable, str(WOORDCONTROLE)], input=tekst.encode("utf-8"),
                          capture_output=True, env=env)


def lijst(tmp_path, regels, naam="lijst"):
    pad = tmp_path / naam
    pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return pad


@pytest.mark.parametrize("v", VOORBEELDEN["teksten"], ids=lambda v: v["naam"])
def test_voorbeeld_tekst(tmp_path, v):
    uit = controle(v["tekst"], lijst(tmp_path, v["woorden"]))

    assert uit.returncode == (1 if v["treffer"] else 0), uit.stderr


@pytest.mark.parametrize("v", VOORBEELDEN["lijsten"], ids=lambda v: v["naam"])
def test_voorbeeld_lijst(tmp_path, v):
    pad = lijst(tmp_path, v["regels"])
    if not v["geldig"]:
        assert controle("iets\n", pad).returncode == 2
    for woord in v["geldig"]:
        assert controle(f"{woord} is thuis\n", pad).returncode == 1


def test_woord_uit_de_tweede_lijst_telt_mee(tmp_path):
    alle, repo = lijst(tmp_path, ["zorro"], "alle"), lijst(tmp_path, ["bernardo"], "repo")

    assert controle("bernardo was hier\n", alle, repo).returncode == 1
    assert controle("bernardo was hier\n", alle).returncode == 0


def test_treffer_toont_het_woord_niet(tmp_path):
    uit = controle("zorro is thuis\n", lijst(tmp_path, ["zorro"]))

    assert uit.returncode == 1
    assert b"zorro" not in uit.stderr.lower() and uit.stdout == b""


@pytest.mark.parametrize("lijsten", [[], ["ontbreekt"], ["alle", "ontbreekt"]], ids=["geen", "ontbreekt", "een-van-twee"])
def test_zonder_leesbare_lijst_faalt_gesloten(tmp_path, lijsten):
    lijst(tmp_path, ["zorro"], "alle")

    assert controle("niets\n", *(tmp_path / n for n in lijsten)).returncode == 2
