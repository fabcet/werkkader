"""Gedrag van hooks/geheugensteun.sh, met de invoer van Claude Code op stdin en de opdrachten uit hooks/hooks.json."""
import json
import os
import pathlib
import subprocess

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
HOOKS = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
INHOUD = """## Beslissingen van de eigenaar
- "De fietsenstalling wordt groen, nooit blauw."
## Af
- het hek
## Rest
- de zadels van rek 7 natellen
## Open vraag aan de eigenaar
- Mag het hek op zondag dicht?
"""


@pytest.fixture
def hook(tmp_path):
    """Start elke geheugensteun-hook die bij deze gebeurtenis hoort, zoals de plugin. Geeft de uitvoer."""
    def start(gebeurtenis, soort, sessie="s1", stdin=None, **env):
        opdrachten = [h["command"] for groep in HOOKS.get(gebeurtenis, []) for h in groep["hooks"]
                      if "geheugensteun" in h["command"] and soort in groep.get("matcher", soort).split("|")]
        sleutel = "source" if gebeurtenis == "SessionStart" else "trigger"
        invoer = json.dumps({"session_id": sessie, "hook_event_name": gebeurtenis, sleutel: soort})
        tekst = ""
        for opdracht in opdrachten:
            uit = subprocess.run(["sh", "-c", opdracht], input=invoer if stdin is None else stdin, text=True,
                                 capture_output=True, timeout=30,
                                 env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(WERKKADER),
                                      "XDG_STATE_HOME": str(tmp_path), **env})
            assert uit.returncode == 0, uit.stderr
            tekst += uit.stdout
        return tekst
    return start


@pytest.fixture
def steun(tmp_path):
    return tmp_path / "werkkader" / "geheugensteun" / "s1.md"


@pytest.mark.parametrize("soort", ["startup", "resume"])
def test_een_sessie_kent_van_bij_het_begin_het_pad_van_haar_geheugensteun(hook, steun, soort):
    uit = hook("SessionStart", soort)

    assert str(steun) in uit
    assert steun.parent.is_dir()
    assert len(uit) < 1_000


def test_na_het_samenvatten_staat_de_geheugensteun_letterlijk_in_de_context(hook, steun):
    hook("SessionStart", "startup")
    steun.write_text(INHOUD, encoding="utf-8")

    uit = hook("SessionStart", "compact")

    assert INHOUD in uit
    assert "één regel" in uit and "zonder vraag" in uit


def test_een_andere_sessie_krijgt_die_geheugensteun_niet(hook, steun):
    hook("SessionStart", "startup")
    steun.write_text(INHOUD, encoding="utf-8")

    assert "rek 7" not in hook("SessionStart", "compact", sessie="s2")


def test_zonder_geheugensteun_vraagt_de_hook_ze_te_maken_uit_de_samenvatting(hook, steun):
    uit = hook("SessionStart", "compact")

    assert str(steun) in uit and "samenvatting" in uit


def test_een_te_lange_geheugensteun_wordt_niet_afgekapt_maar_gelezen_uit_het_bestand(hook, steun):
    hook("SessionStart", "startup")
    steun.write_text(INHOUD + "- nog iets\n" * 1_500, encoding="utf-8")

    uit = hook("SessionStart", "compact")

    assert len(uit) < 10_000
    assert f"Lees {steun}" in uit


@pytest.mark.parametrize("soort", ["auto", "manual"])
def test_de_samenvatting_krijgt_de_opdracht_om_de_vier_delen_letterlijk_te_bewaren(hook, soort):
    uit = hook("PreCompact", soort)

    for deel in ("beslissingen", "af is", "rest", "vraag"):
        assert deel in uit
    assert "letterlijk" in uit


@pytest.mark.parametrize("stdin", ["", "geen json", "[]", "{}", '{"session_id": "../../weg", "hook_event_name": "SessionStart"}'])
def test_vreemde_invoer_houdt_het_gesprek_niet_tegen(hook, stdin, tmp_path):
    assert hook("SessionStart", "startup", stdin=stdin) == ""
    assert not list(tmp_path.rglob("*.md"))


def test_zonder_uv_houdt_de_hook_het_gesprek_niet_tegen(hook):
    assert hook("PreCompact", "auto", UV="/bestaat/niet") == ""
