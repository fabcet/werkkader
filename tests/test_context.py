"""Gedrag van scripts/context.py, langs de opdrachtregel, met verzonnen verslagen in de vorm van echte."""
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "context.py"


def beurt(id_, tokens, *blokken, stop="tool_use", **meer):
    """Eén regel van een agent. De tokens zitten verspreid over de vier velden, zoals in het echt."""
    gebruik = {"input_tokens": 2, "cache_creation_input_tokens": 100, "output_tokens": 10,
               "cache_read_input_tokens": tokens - 112, "server_tool_use": {"web_search_requests": 0}}
    return {"type": "assistant", **meer,
            "message": {"id": id_, "stop_reason": stop, "usage": gebruik, "content": list(blokken)}}


def tekst(t="iets"):
    return {"type": "text", "text": t}


def opdracht(id_="t1", naam="Bash", **invoer):
    return {"type": "tool_use", "id": id_, "name": naam, "input": invoer}


def uitvoer(id_="t1", t="ok", **meer):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": id_, "content": t, **meer}]}}


def bericht(t):
    return {"type": "user", "message": {"content": t}}


LIMIET = {"type": "assistant", "isApiErrorMessage": True,
          "message": {"id": "x", "model": "<synthetic>", "stop_reason": "stop_sequence", "content": [tekst("limiet")],
                      "usage": {"input_tokens": 0, "output_tokens": 0}}}


@pytest.fixture
def verslag(tmp_path):
    pad = tmp_path / "agent-abc.jsonl"

    def schrijf(*regels, rest=""):
        pad.write_text("".join(json.dumps(r) + "\n" for r in regels) + rest, encoding="utf-8")
        return pad
    return schrijf


def draai(*args, **env):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=30,
                          env={**os.environ, **env})


def wacht(pad, *args):
    uit = draai("wachten", pad, "--tussen", "0.05", "--duur", "0.3", *args)
    return uit.stdout.split(" ")[0], uit


# Meten

def test_een_beurt_op_meerdere_regels_telt_een_keer(verslag):
    pad = verslag(bericht("doe iets"), beurt("a", 40_000, tekst()), beurt("a", 40_000, opdracht()), uitvoer(),
                  beurt("b", 50_000, tekst(), stop="end_turn"))

    assert draai("meten", pad).stdout == "OK agent-abc hoogste=50000 som=90000 beurten=2\n"


def test_de_hoogste_telt_ook_als_de_context_later_kleiner_is(verslag):
    assert "AFRONDEN agent-abc hoogste=160000 " in draai("meten", verslag(beurt("a", 160_000), beurt("b", 30_000))).stdout


@pytest.mark.parametrize("tokens,woord", [(149_999, "OK"), (150_000, "AFRONDEN"), (179_999, "AFRONDEN"),
                                          (180_000, "TE-VOL")])
def test_de_grenzen(verslag, tokens, woord):
    assert draai("meten", verslag(beurt("a", tokens))).stdout.startswith(f"{woord} ")


def test_een_halve_laatste_regel_en_vreemde_regels_storen_niet(verslag):
    pad = verslag({"type": "api-request"}, {"type": "user", "message": None}, beurt("a", 1000), rest='[1]\n{"type": "assis')

    assert "hoogste=1000 " in draai("meten", pad).stdout


def test_niets_te_meten_is_een_fout_en_geen_ok(verslag, tmp_path):
    for pad in (verslag(bericht("hallo")), tmp_path / "weg.jsonl"):
        uit = draai("meten", pad)
        assert uit.returncode == 2 and uit.stdout == "" and "niet gemeten" in uit.stderr


METEN = opdracht("z1", command="uv run python scripts/context.py meten zelf")


@pytest.fixture
def sessie(tmp_path):
    """Een sessie met agents, zoals op schijf. In elk van hen is CLAUDE_CODE_SESSION_ID het id van de sessie."""
    map_ = tmp_path / "projects" / "-werk-iets"

    def maak(hoofd, **agents):
        (map_ / "s1" / "subagents").mkdir(parents=True)
        for pad, regels in [("s1", hoofd), *((f"s1/subagents/agent-{n}", r) for n, r in agents.items())]:
            (map_ / f"{pad}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in regels))
        return draai("meten", "zelf", CLAUDE_CONFIG_DIR=str(tmp_path), CLAUDE_CODE_SESSION_ID="s1")
    return maak


def test_zelf_in_een_agent_is_de_agent_en_niet_de_sessie_erboven(sessie):
    uit = sessie([beurt("a", 185_000, opdracht(naam="Agent"))],
                 a1=[beurt("a", 9000, METEN), uitvoer("z1"), beurt("b", 97_000, METEN | {"id": "z2"})],
                 a2=[beurt("a", 5000, METEN), uitvoer("z1"), beurt("b", 6000, tekst(), stop="end_turn")])

    assert uit.stdout == "OK agent-a1 hoogste=97000 som=106000 beurten=2\n"


def test_zelf_in_een_sessie_met_agents_is_de_sessie(sessie):
    uit = sessie([beurt("a", 160_000, METEN)], a1=[beurt("a", 5000, opdracht(command="ls"))])

    assert uit.stdout.startswith("AFRONDEN s1 hoogste=160000 ")


@pytest.mark.parametrize("a1,a2", [(METEN, METEN), (opdracht(command="ls"), opdracht(command="ls"))],
                         ids=["twee tegelijk", "niemand"])
def test_zelf_is_een_fout_als_niet_zeker_is_wie_het_vraagt(sessie, a1, a2):
    uit = sessie([beurt("a", 2000)], a1=[beurt("a", 3000, a1)], a2=[beurt("a", 4000, a2)])

    assert uit.returncode == 2 and uit.stdout == "" and "niet zeker" in uit.stderr


KLAAR = [beurt("a", 5000, tekst(), stop="end_turn")]
# Met twee opdrachten in één bericht staat de vraag om te meten pas na haar uitvoer in het verslag.
NOG_NIET_IN_HET_VERSLAG = [bericht("meet jezelf"), beurt("a", 160_000, opdracht(command="ls"))]


def test_zelf_met_een_tweede_opdracht_ernaast_is_de_sessie_als_haar_agents_klaar_zijn(sessie):
    uit = sessie(NOG_NIET_IN_HET_VERSLAG, a1=KLAAR,
                 a2=[beurt("a", 6000, opdracht("t9", "SubagentHandback")), uitvoer("t9")])

    assert uit.stdout.startswith("AFRONDEN s1 hoogste=160000 "), uit.stderr


def test_zelf_met_een_tweede_opdracht_ernaast_is_de_agent_als_de_sessie_op_hem_wacht(sessie):
    uit = sessie([beurt("a", 2000, tekst(), stop="end_turn")], a1=KLAAR, a2=NOG_NIET_IN_HET_VERSLAG)

    assert uit.stdout.startswith("AFRONDEN agent-a2 hoogste=160000 "), uit.stderr


def test_zelf_blijft_een_fout_als_er_naast_de_sessie_nog_een_agent_loopt(sessie):
    uit = sessie(NOG_NIET_IN_HET_VERSLAG, a1=KLAAR, a2=[beurt("a", 3000, opdracht(command="ls"))])

    assert uit.returncode == 2 and uit.stdout == "" and "niet zeker" in uit.stderr


def test_vindt_een_agent_en_de_eigen_sessie_op_id(tmp_path):
    map_ = tmp_path / "projects" / "-werk-iets"
    (map_ / "sessie-1" / "subagents").mkdir(parents=True)
    (map_ / "sessie-1.jsonl").write_text(json.dumps(beurt("a", 2000, METEN)) + "\n")
    (map_ / "sessie-1" / "subagents" / "agent-a1b2.jsonl").write_text(json.dumps(beurt("a", 3000)) + "\n")
    env = {"CLAUDE_CONFIG_DIR": str(tmp_path), "CLAUDE_CODE_SESSION_ID": "sessie-1"}

    uit = draai("meten", "zelf", "a1b2", **env)

    assert "sessie-1 hoogste=2000" in uit.stdout and "agent-a1b2 hoogste=3000" in uit.stdout
    assert draai("meten", "onbekend", **env).returncode == 2
    assert draai("meten", "zelf", **{**env, "CLAUDE_CODE_SESSION_ID": ""}).returncode == 2


def test_van_twee_verslagen_met_hetzelfde_id_telt_het_nieuwste(tmp_path):
    map_ = tmp_path / "projects" / "-werk-iets"
    (map_ / "s1" / "remote-control").mkdir(parents=True)
    oud, nieuw = map_ / "s1.jsonl", map_ / "s1" / "remote-control" / "s1.jsonl"
    oud.write_text(json.dumps(beurt("a", 2000)) + "\n")
    nieuw.write_text(json.dumps(beurt("a", 3000)) + "\n")
    os.utime(oud, (time.time() - 60,) * 2)

    assert "hoogste=3000" in draai("meten", "s1", CLAUDE_CONFIG_DIR=str(tmp_path)).stdout


# Wachten

def test_klaar_met_een_gewoon_einde(verslag):
    assert wacht(verslag(beurt("a", 1000, tekst(), stop="end_turn")))[0] == "KLAAR"


def test_klaar_met_een_teruggave(verslag):
    pad = verslag(beurt("a", 1000, opdracht("t9", "SubagentHandback")), uitvoer("t9"))

    assert wacht(pad)[0] == "KLAAR"


def test_een_mislukte_teruggave_is_geen_einde(verslag):
    pad = verslag(beurt("a", 1000, opdracht("t9", "SubagentHandback")), uitvoer("t9", is_error=True))

    assert wacht(pad)[0] == "BEZIG"


def test_tekst_over_een_einde_is_geen_einde(verslag):
    pad = verslag(beurt("a", 1000, opdracht()), uitvoer(t='"stop_reason":"end_turn" "name":"SubagentHandback"'))

    assert wacht(pad)[0] == "BEZIG"


def test_een_nieuw_bericht_na_het_einde_zet_hem_weer_aan_het_werk(verslag):
    pad = verslag(beurt("a", 1000, tekst(), stop="end_turn"), bericht("doe verder"))

    assert wacht(pad)[0] == "BEZIG"


def test_een_gebruikslimiet_is_gestopt_en_niet_klaar(verslag):
    assert wacht(verslag(beurt("a", 1000), LIMIET))[0] == "GESTOPT"


def test_ziet_een_einde_dat_later_komt(verslag, tmp_path):
    pad = verslag(beurt("a", 1000, opdracht()))
    p = subprocess.Popen([sys.executable, str(SCRIPT), "wachten", str(pad), "--tussen", "0.05", "--duur", "20"],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(0.5)
    assert p.poll() is None
    with open(pad, "a", encoding="utf-8") as f:
        f.write(json.dumps(uitvoer()) + "\n" + json.dumps(beurt("b", 2000, tekst(), stop="end_turn")) + "\n")

    assert p.communicate(timeout=10)[0].startswith("KLAAR agent-abc hoogste=2000 ")


def test_de_grens_en_verder_wachten_na_de_melding(verslag):
    pad = verslag(beurt("a", 151_000, opdracht()))

    assert wacht(pad)[0] == "AFRONDEN"
    assert wacht(pad, "--gemeld")[0] == "BEZIG"
    assert wacht(verslag(beurt("a", 181_000, opdracht())), "--gemeld")[0] == "TE-VOL"


def test_klaar_gaat_voor_op_de_grens(verslag):
    woord, uit = wacht(verslag(beurt("a", 151_000, tekst(), stop="end_turn")))

    assert woord == "KLAAR" and "hoogste=151000" in uit.stdout


def test_een_agent_die_stilvalt(verslag):
    pad = verslag(beurt("a", 1000, opdracht()))
    os.utime(pad, (time.time() - 700,) * 2)

    assert wacht(pad)[0] == "STIL"


def test_een_verslag_dat_nooit_komt_is_stil(tmp_path):
    woord, uit = wacht(tmp_path / "weg.jsonl", "--stil", "0.1")

    assert woord == "STIL" and uit.returncode == 2 and "geen verslag" in uit.stderr
