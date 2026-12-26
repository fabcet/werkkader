"""Gedrag van scripts/context.py, langs de opdrachtregel, met verzonnen verslagen in de vorm van echte."""
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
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


def test_de_hoogste_telt_ook_de_stand_waarop_samengevat_werd(verslag):
    """In de keuring stond een gesprek op 206.265 voor het samenvatten; de zwaarste beurt van de agent was 156.834."""
    grens = {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto", "preTokens": 206_265}}

    uit = draai("meten", verslag(beurt("a", 156_834), grens, beurt("b", 60_477)))

    assert uit.stdout.startswith("TE-VOL ") and "hoogste=206265" in uit.stdout and "beurten=2" in uit.stdout


def test_meten_zegt_dat_de_stand_bij_het_samenvatten_een_schatting_is(verslag):
    """In keuring 2 noteerde Claude Code 155.769, terwijl het gesprek berekend op ongeveer 214.700 stond."""
    grens = {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto", "preTokens": 155_769}}

    met = draai("meten", verslag(beurt("a", 123_400), grens, beurt("b", 60_000))).stdout
    zwaarder = draai("meten", verslag(beurt("a", 156_000), grens, beurt("b", 60_000))).stdout
    zonder = draai("meten", verslag(beurt("a", 123_400), beurt("b", 60_000))).stdout

    assert "hoogste=155769 " in met and "samengevat=1" in met and "te laag" in met
    assert "hoogste=156000 " in zwaarder and "te laag" in zwaarder  # ook dan kan het gesprek hoger gestaan hebben
    assert "te laag" not in zonder and zonder.count("\n") == met.count("\n") == 1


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


def test_zelf_met_een_tweede_opdracht_ernaast_telt_een_onderbroken_agent_niet_mee(sessie):
    onderbroken = {"type": "user", "message": {"content": [tekst("[Request interrupted by user]")]}}
    uit = sessie(NOG_NIET_IN_HET_VERSLAG, a1=[beurt("a", 3000, opdracht()), uitvoer(), onderbroken])

    assert uit.stdout.startswith("AFRONDEN s1 hoogste=160000 "), uit.stderr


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


# Melden, als hook

HOOK = SCRIPT.parent.parent / "hooks" / "contextgrens.sh"


@pytest.fixture
def hook(tmp_path):
    """Start de hook zoals de plugin, voor een sessie s1 met agents. Geeft de tekst die de agent te zien krijgt."""
    map_ = tmp_path / "projects" / "-werk-iets"
    (map_ / "s1" / "subagents").mkdir(parents=True)
    (tmp_path / "tmp").mkdir()

    def roep(invoer, stdin, env):
        return subprocess.run([str(HOOK)], input=json.dumps(invoer) if stdin is None else stdin, capture_output=True,
                              text=True, timeout=30, env={**os.environ, "TMPDIR": str(tmp_path / "tmp"), **(env or {})})

    def start(agent=None, stdin=None, env=None, opdrachten=(), later=None, **verslagen):
        for naam, regels in verslagen.items():
            pad = map_ / ("s1.jsonl" if naam == "s1" else f"s1/subagents/agent-{naam}.jsonl")
            pad.write_text(regels if isinstance(regels, str) else "".join(json.dumps(r) + "\n" for r in regels))
        invoer = {"session_id": "s1", "transcript_path": str(map_ / "s1.jsonl"), "hook_event_name": "PostToolBatch"}
        if agent:
            invoer["agent_id"] = agent
        if opdrachten:
            invoer["tool_calls"] = [{"tool_name": "Read", "tool_input": {}, "tool_use_id": i, "tool_response": "ok"} for i in opdrachten]
        if later:  # het programma schrijft de laatste beurt pas in het verslag als de hook al loopt
            with open(pad, "a", encoding="utf-8") as f:
                schrijver = threading.Timer(0.7, lambda: (f.write(json.dumps(later) + "\n"), f.flush()))
                schrijver.start()
                uit = roep(invoer, stdin, env)
                schrijver.join()
        else:
            uit = roep(invoer, stdin, env)
        assert uit.returncode == 0
        if not uit.stdout:
            return ""
        antwoord = json.loads(uit.stdout)["hookSpecificOutput"]
        assert antwoord["hookEventName"] == "PostToolBatch"
        return antwoord["additionalContext"]
    return start


GRENZEN = [(150_000, "AFRONDEN"), (179_999, "AFRONDEN"), (180_000, "TE-VOL"), (200_000, "TE-VOL")]


@pytest.mark.parametrize("tokens,woord", [(109_999, ""), (110_000, "BIJWERKEN"), (149_999, "BIJWERKEN"), *GRENZEN])
def test_de_hook_meldt_elke_grens(hook, tokens, woord):
    assert hook(s1=[beurt("a", tokens)]).split(":")[0] == woord


@pytest.mark.parametrize("tokens,woord", [(149_999, ""), *GRENZEN])
def test_een_agent_krijgt_geen_vroege_herinnering(hook, tokens, woord):
    assert hook(agent="a1", s1=[beurt("a", 20_000)], a1=[beurt("b", tokens)]).split(":")[0] == woord


def test_de_hook_meldt_elke_grens_een_keer(hook):
    woorden = [hook(s1=[beurt("a", t)]).split(":")[0] for t in (150_000, 160_000, 180_000, 190_000)]

    assert woorden == ["AFRONDEN", "", "TE-VOL", ""]


def test_de_hook_meet_na_een_samenvatting_de_context_van_nu(hook):
    vol, leeg, weer_vol = beurt("a", 160_000), beurt("b", 30_000), beurt("c", 155_000)

    assert hook(s1=[vol, leeg]) == ""
    assert "155000 tokens" in hook(s1=[vol, leeg, weer_vol])


def test_de_hook_meldt_een_grens_opnieuw_als_de_context_eronder_zakte(hook):
    vol, leeg, weer_vol = beurt("a", 185_000), beurt("b", 30_000), beurt("c", 155_000)
    woorden = [hook(s1=r).split(":")[0] for r in ([vol], [vol, leeg], [vol, leeg, weer_vol], [vol, leeg, weer_vol, beurt("d", 181_000)])]

    assert woorden == ["TE-VOL", "", "AFRONDEN", "TE-VOL"]


def test_de_hook_meet_een_agent_op_zijn_eigen_verslag(hook):
    assert hook(agent="a1", s1=[beurt("a", 190_000)], a1=[beurt("b", 20_000)]) == ""
    assert hook().startswith("TE-VOL: ")


def test_de_hook_meldt_een_volle_agent_en_niet_de_sessie_erboven(hook):
    assert hook(agent="a1", s1=[beurt("a", 20_000)], a1=[beurt("b", 160_000)]).startswith("AFRONDEN: ")
    assert hook() == ""


def test_de_hook_vindt_een_agent_ook_als_de_sessie_in_remote_control_staat(hook, tmp_path):
    kopie = tmp_path / "projects" / "-werk-iets" / "s1" / "remote-control" / "s1.jsonl"
    kopie.parent.mkdir()
    kopie.write_text(json.dumps(beurt("a", 20_000)) + "\n")
    invoer = json.dumps({"session_id": "s1", "transcript_path": str(kopie), "agent_id": "a1"})

    assert hook(stdin=invoer, a1=[beurt("b", 160_000)]).startswith("AFRONDEN: ")


def test_de_hook_zwijgt_als_hij_niet_kan_meten(hook):
    vol = [beurt("a", 190_000)]
    assert hook() == ""                                   # geen verslag
    assert hook(s1="geen json\n\x00{") == ""              # kapot verslag
    assert hook(s1=[{"message": {"usage": {"input_tokens": "veel"}}}]) == ""
    assert hook(agent="weg", s1=vol) == ""                # agent zonder verslag: nooit de sessie meten
    for stdin in ("", "geen json", "[]", "{}", '{"transcript_path": 5}'):
        assert hook(stdin=stdin) == ""
    assert hook(env={"UV": "/bestaat/niet"}) == ""        # geen uv
    assert hook().startswith("TE-VOL: ")                  # en hetzelfde verslag meldt wel als het meten lukt


def test_de_plugin_start_de_hook_na_elke_beurt():
    hooks = json.loads((HOOK.parent / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    [groep] = hooks["PostToolBatch"]

    assert groep["hooks"][0]["command"] == '"${CLAUDE_PLUGIN_ROOT}"/hooks/contextgrens.sh'
    assert groep["hooks"][0]["timeout"] <= 10


def test_een_gesprek_werkt_bij_de_grens_zijn_geheugensteun_bij_en_werkt_door(hook, tmp_path):
    tekst_ = hook(s1=[beurt("a", 151_000)], env={"XDG_STATE_HOME": str(tmp_path)})

    assert str(tmp_path / "werkkader" / "geheugensteun" / "s1.md") in tekst_
    assert "vat zichzelf" in tekst_ and "werk daarna gewoon door" in tekst_


def test_een_gesprek_werkt_zijn_geheugensteun_bij_ruim_voor_het_samenvatten(hook, tmp_path):
    tekst_ = hook(s1=[beurt("a", 112_000)], env={"XDG_STATE_HOME": str(tmp_path)})

    assert str(tmp_path / "werkkader" / "geheugensteun" / "s1.md") in tekst_
    assert "nu, voor al de rest" in tekst_ and "draag" not in tekst_.lower()


def test_de_hook_wacht_tot_de_laatste_beurt_in_het_verslag_staat(hook):
    """In een proef stond die er nog niet: de herinnering kwam een beurt later, en het gesprek was al samengevat."""
    melding = hook(s1=[beurt("a", 109_000, opdracht("t1")), uitvoer("t1")], opdrachten=["t2", "t3"],
                   later=beurt("b", 128_000, opdracht("t2"), opdracht("t3")))

    assert melding.startswith("BIJWERKEN: je context staat op 128000 tokens")


def test_de_hook_wacht_niet_eindeloos_op_een_beurt_die_niet_komt(hook):
    begin = time.monotonic()
    melding = hook(s1=[beurt("a", 151_000, opdracht("t1")), uitvoer("t1")], opdrachten=["t2"])

    assert melding.startswith("AFRONDEN: je context staat op 151000 tokens")
    assert time.monotonic() - begin < 8  # hooks.json geeft de hook 10 seconden


def test_de_vroege_herinnering_komt_een_keer_en_opnieuw_na_een_samenvatting(hook):
    beurten_ = [beurt(str(i), t) for i, t in enumerate((112_000, 130_000, 155_000, 22_000, 115_000, 152_000))]

    woorden = [hook(s1=beurten_[:i + 1]).split(":")[0] for i in range(len(beurten_))]

    assert woorden == ["BIJWERKEN", "", "AFRONDEN", "", "BIJWERKEN", "AFRONDEN"]


def test_een_gesprek_dat_niet_samengevat_raakt_start_zelf_een_opvolger(hook, tmp_path):
    tekst_ = hook(s1=[beurt("a", 181_000)], env={"XDG_STATE_HOME": str(tmp_path)})

    assert str(tmp_path / "werkkader" / "geheugensteun" / "s1.md") in tekst_
    for woord in ("create_session", "link", "PENDING", "vol"):
        assert woord in tekst_


def test_te_vol_toont_wanneer_het_nieuwe_gesprek_dit_gesprek_mag_archiveren(hook):
    tekst_ = hook(s1=[beurt("a", 181_000)])

    # Letterlijk wat de hook eenrichting vraagt: tests/test_eenrichting.py houdt dezelfde regels vast.
    for woord in ("VOLLEDIGE OVERDRACHT: archiveer het gesprek dat dit startte.",
                  "GEEN VOLLEDIGE OVERDRACHT: laat het gesprek dat dit startte open.",
                  "al het resterende werk", "vraag aan de eigenaar", "niets meer loopt", "gepusht"):
        assert woord in tekst_


@pytest.mark.parametrize("tokens", [151_000, 181_000])
def test_een_agent_draagt_over_en_start_geen_gesprek(hook, tokens):
    tekst_ = hook(agent="a1", s1=[beurt("a", 20_000)], a1=[beurt("b", tokens)])

    assert "draag over" in tekst_
    assert "create_session" not in tekst_ and "geheugensteun" not in tekst_


# Begrenzen, als hook: de uitvoer van één beurt mag het gesprek niet over de bovengrens duwen

GROOT = "woord " * 3_500  # 21.000 tekens, geteld als 21.000 tokens
# De bestanden uit keuring 2: 3.400 regels met één getal. Echt gemeten: ongeveer 22.900 tokens per bestand.
KORTE_REGELS = "".join(f"{i % 40}.{i % 10}\n" for i in range(3_400))


def gelezen(t, vanaf=1):
    return {"type": "text", "file": {"filePath": "/x/deel.txt", "content": t, "numLines": 1, "startLine": vanaf, "totalLines": 1}}


@pytest.fixture
def rem(tmp_path):
    """Start de hook na één opdracht, zoals de plugin. Geeft wat de agent in de plaats krijgt, of None: niets veranderd."""
    map_ = tmp_path / "projects" / "-werk-iets"
    (map_ / "s1" / "subagents").mkdir(parents=True)
    (tmp_path / "tmp").mkdir()

    def start(id_, antwoord, naam="Read", agent=None, stdin=None, **verslagen):
        for wie, regels in verslagen.items():
            pad = map_ / ("s1.jsonl" if wie == "s1" else f"s1/subagents/agent-{wie}.jsonl")
            pad.write_text("".join(json.dumps(r) + "\n" for r in regels))
        invoer = {"session_id": "s1", "transcript_path": str(map_ / "s1.jsonl"), "hook_event_name": "PostToolUse",
                  "tool_name": naam, "tool_input": {}, "tool_response": antwoord, "tool_use_id": id_}
        if agent:
            invoer["agent_id"] = agent
        uit = subprocess.run([str(HOOK), "begrenzen"], input=json.dumps(invoer) if stdin is None else stdin, timeout=30,
                             capture_output=True, text=True, env={**os.environ, "TMPDIR": str(tmp_path / "tmp")})
        assert uit.returncode == 0
        if not uit.stdout:
            return None
        antwoord = json.loads(uit.stdout)["hookSpecificOutput"]
        assert antwoord["hookEventName"] == "PostToolUse"
        return antwoord["updatedToolOutput"]
    start.map = map_
    return start


def test_vier_grote_bestanden_in_een_beurt_blijven_onder_de_bovengrens(rem):
    """De proef van de keurder: vier bestanden naast elkaar vanaf 130.000. Twee passen, de rest leest de agent later."""
    ids = ["t1", "t2", "t3", "t4"]
    s1 = [beurt("a", 130_000, *(opdracht(i, "Read") for i in ids))]

    uit = [rem(i, gelezen(GROOT), s1=s1) for i in ids]

    assert uit[:2] == [None, None]
    for vervangen in uit[2:]:
        assert vervangen["type"] == "text" and vervangen["file"]["filePath"] == "/x/deel.txt"  # de vorm van Read blijft
        assert GROOT not in vervangen["file"]["content"] and "lees" in vervangen["file"]["content"].lower()


def test_opdrachten_die_tegelijk_eindigen_tellen_samen(rem):
    ids = [f"t{i}" for i in range(6)]
    s1 = [beurt("a", 130_000, *(opdracht(i, "Read") for i in ids))]
    rem("t9", "kort", s1=s1)
    uit = {}
    draden = [threading.Thread(target=lambda i=i: uit.update({i: rem(i, gelezen(GROOT))})) for i in ids]
    for d in draden:
        d.start()
    for d in draden:
        d.join()

    assert sum(u is None for u in uit.values()) == 2


def acht_naast_elkaar(rem, voor, beurt_, tussen=0.6, na=5.0, tekst_=GROOT):
    """Zoals echt gemeten met acht leesopdrachten in één beurt: elke 0,8 seconden eindigt er een, terwijl Claude Code de
    beurt zelf pas op het einde in het verslag schrijft. Geeft per opdracht of ze doorkwam."""
    ids, uit = [f"t{i}" for i in range(1, 9)], {}
    rem("t0", gelezen("woord " * 5_000), s1=voor)

    def een(i, id_):
        time.sleep(i * tussen)
        uit[id_] = rem(id_, gelezen(tekst_)) is None
    draden = [threading.Thread(target=een, args=x) for x in enumerate(ids)]
    for d in draden:
        d.start()
    time.sleep(na)
    with open(rem.map / "s1.jsonl", "a", encoding="utf-8") as f:
        f.write("".join(json.dumps({**beurt_, "message": {**beurt_["message"], "content": [opdracht(i, "Read")]}}) + "\n" for i in ids))
    for d in draden:
        d.join()
    return [uit[i] for i in ids]


def test_acht_opdrachten_tellen_samen_als_de_beurt_pas_later_in_het_verslag_staat(rem):
    """De teller begon opnieuw zodra de beurt verscheen: van acht bestanden telden er maar vier (12.233 van 24.540)."""
    voor = [beurt("a", 100_000, opdracht("t0", "Read")), uitvoer("t0", "woord " * 5_000)]

    door = acht_naast_elkaar(rem, voor, beurt("b", 130_000))

    assert 1 <= sum(door) <= 2  # vanaf 130.000 passen er twee van 21.000


def test_acht_opdrachten_in_de_allereerste_beurt_tellen_samen(rem):
    """Dan staat er nog geen enkele beurt in het verslag. De hook gaf IndexError en liet alles door."""
    # Wat Claude Code zelf meegeeft, staat als bijlage in het verslag: gemeten hoogstens 3.533 tokens minder dan de eerste invoer.
    bijlage = {"type": "attachment", "attachment": {"type": "skill_listing", "content": "woord " * 9_500}}
    door = acht_naast_elkaar(rem, [bericht("lees acht bestanden"), bijlage], beurt("a", 60_000), tekst_=GROOT * 2)

    assert 1 <= sum(door) <= 2  # vanaf 60.000 passen er twee van 42.000


@pytest.mark.parametrize("regels", [[], [bericht("woord " * 20_000)]], ids=["leeg", "met een groot bericht"])
def test_zonder_beurt_in_het_verslag_schat_de_rem_het_begin(rem, regels):
    door = [rem(i, gelezen(GROOT * 2), s1=regels) is None for i in ("t1", "t2", "t3", "t4")]

    assert door == ([True, True, True, False] if not regels else [False] * 4)


@pytest.mark.parametrize("erna", [[bericht("woord " * 6_000)], [uitvoer("t1", "woord " * 6_000, is_error=True)],
                                  [{"type": "attachment", "attachment": {"type": "bestand", "content": "woord " * 6_000}}]],
                         ids=["bericht", "mislukte opdracht", "bijlage"])
def test_wat_na_de_laatste_beurt_in_het_verslag_kwam_telt_mee(rem, erna):
    """Loopt het verslag achter, dan zit een nieuw bericht of een mislukte opdracht nog in geen enkele beurt."""
    a = beurt("a", 110_000, opdracht("t1", "Read"))

    assert rem("t2", gelezen(GROOT * 2), s1=[a]) is None
    assert rem("t3", gelezen(GROOT * 2), s1=[beurt("b", 110_000, opdracht("t2", "Read")), *erna]) is not None


def test_de_kopie_van_de_systeemtekst_na_een_beurt_telt_niet_nog_eens(rem):
    """Claude Code schrijft die na de eerste beurt als bijlage in het verslag. Echt gemeten: 45.181 tot 177.026 bytes."""
    kopie = {"type": "attachment", "attachment": {"type": "prompt_snapshot", "tools": "woord " * 25_000}}

    assert rem("t2", gelezen(GROOT), s1=[beurt("a", 60_000, opdracht("t1", "Read")), kopie]) is None


def test_een_opdracht_die_nooit_in_het_verslag_kwam_telt_niet_voor_altijd_mee(rem):
    """Een afgebroken beurt komt niet in het verslag, maar haar opdrachten liepen al."""
    a = beurt("a", 60_000, opdracht("t1", "Read"))
    rem("weg", gelezen(GROOT * 4), s1=[a])
    b = beurt("b", 61_000, opdracht("t2", "Read"))
    rem("t2", gelezen("ok"), s1=[a, b])

    assert rem("t3", gelezen(GROOT * 3), s1=[a, b, uitvoer("t2"), beurt("c", 62_000, opdracht("t9", "Read"))]) is None


def test_een_beeld_in_het_verslag_telt_als_beeld_en_niet_als_zijn_tekens(rem):
    beeld = [{"type": "image", "source": {"type": "base64", "data": "A" * 400_000}}]

    assert rem("t2", gelezen(GROOT), s1=[beurt("a", 100_000, opdracht("t1", "Read")), uitvoer("t1", beeld)]) is None


def test_een_nieuwe_beurt_begint_opnieuw_te_tellen(rem):
    a, b = beurt("a", 130_000, opdracht("t1", "Read"), opdracht("t2", "Read"), opdracht("t3", "Read")), beurt("b", 40_000, opdracht("t4", "Read"))

    assert [rem(i, gelezen(GROOT), s1=[a]) is None for i in ("t1", "t2", "t3")] == [True, True, False]
    assert rem("t4", gelezen(GROOT), s1=[a, b]) is None


def test_uitvoer_van_een_opdracht_met_gevolgen_blijft_leesbaar_in_een_bestand(rem):
    """De opdracht is al uitgevoerd: opnieuw draaien kan kwaad, dus wijst de tekst naar de bewaarde uitvoer."""
    s1 = [beurt("a", 170_000, opdracht("t1"), opdracht("t2", "mcp__iets__lijst"))]
    bash = {"stdout": GROOT, "stderr": "let op", "interrupted": False, "isImage": False, "noOutputExpected": False}

    uit = rem("t1", bash, naam="Bash", s1=s1)
    mcp = rem("t2", [{"type": "text", "text": GROOT}], naam="mcp__iets__lijst")

    assert {**uit, "stdout": "", "stderr": ""} == {**bash, "stdout": "", "stderr": ""}
    for tekst_ in (uit["stdout"], mcp[0]["text"]):
        assert len(tekst_) < 1_000 and "niet opnieuw" in tekst_
        [pad] = [w.rstrip(".,:") for w in tekst_.split() if w.startswith("/")]
        assert GROOT in pathlib.Path(pad).read_text() and pathlib.Path(pad).stat().st_mode & 0o077 == 0


def test_korte_uitvoer_komt_altijd_door(rem):
    """Anders kan een vol gesprek zijn geheugensteun niet meer lezen of een nieuw gesprek starten."""
    assert rem("t1", gelezen("woord " * 500), s1=[beurt("a", 185_000, opdracht("t1", "Read"))]) is None


def test_een_agent_wordt_begrensd_op_zijn_eigen_verslag(rem):
    vol, leeg = [beurt("a", 170_000, opdracht("t1", "Read"))], [beurt("b", 20_000, opdracht("t1", "Read"))]

    assert rem("t1", gelezen(GROOT), agent="a1", s1=vol, a1=leeg) is None
    assert rem("t1", gelezen(GROOT), agent="a2", s1=leeg, a2=vol) is not None


def test_de_rem_faalt_open(rem):
    for stdin in ("", "geen json", "[]", "{}"):
        assert rem("t1", "", stdin=stdin) is None
    assert rem("t1", gelezen(GROOT)) is None  # geen verslag


def test_de_plugin_begrenst_elke_opdracht():
    [groep] = json.loads((HOOK.parent / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]

    assert "matcher" not in groep
    assert groep["hooks"][0]["command"] == '"${CLAUDE_PLUGIN_ROOT}"/hooks/contextgrens.sh begrenzen'
    assert groep["hooks"][0]["timeout"] <= 10


def test_uitvoer_die_claude_code_zelf_al_in_een_bestand_zette_blijft_staan(rem):
    """De agent ziet daarvan alleen het begin en het pad: ze telt bijna niet mee en hoeft niet vervangen."""
    s1 = [beurt("a", 150_000, opdracht("t1"), opdracht("t2", "Read"))]
    bash = {"stdout": GROOT, "stderr": "", "interrupted": False, "isImage": False, "noOutputExpected": False,
            "persistedOutputPath": "/x/uitvoer.txt", "persistedOutputSize": 42_000}

    assert rem("t1", bash, naam="Bash", s1=s1) is None
    assert rem("t2", gelezen(GROOT)) is None  # 21.000 van de 25.000 die nog mogen


def test_korte_regels_tellen_met_hun_regelnummers(rem):
    """Keuring 2: vier zulke bestanden naast elkaar vanaf 123.400 kwamen door, en het gesprek op ongeveer 214.700."""
    ids = ["t1", "t2", "t3", "t4"]
    s1 = [beurt("a", 123_400, *(opdracht(i, "Read") for i in ids))]

    assert [rem(i, gelezen(KORTE_REGELS), s1=s1) is None for i in ids] == [True, False, False, False]


def test_een_leesopdracht_heeft_geen_plafond_van_25000(rem):
    """Echt gemeten: 6.000 regels met één getal kostten in één leesopdracht 41.500 tokens, zonder allow_large."""
    s1 = [beurt("a", 140_000, opdracht("t1", "Read"))]

    assert rem("t1", gelezen("".join(f"{i % 40}.{i % 10}\n" for i in range(6_000))), s1=s1) is not None


def test_zeldzame_tekens_tellen_in_bytes(rem):
    """Echt gemeten: 9.000 tekens spijkerschrift kostten 37.000 tokens."""
    assert rem("t1", gelezen("\U00012000" * 9_000), s1=[beurt("a", 140_000, opdracht("t1", "Read"))]) is not None


def test_veel_korte_uitvoer_naast_elkaar_telt_ook(rem):
    """Eén korte uitvoer komt altijd door, tien naast elkaar niet: samen zijn ze groot."""
    ids = [f"t{i}" for i in range(10)]
    s1 = [beurt("a", 174_000, *(opdracht(i, "Read") for i in ids))]

    door = [rem(i, gelezen("woord " * 600), s1=s1) is None for i in ids]

    assert door == [True] + [False] * 9
    assert rem("t9", gelezen("ok")) is None  # korter dan de uitleg die in de plaats zou komen


def lees_volgens_de_raad(rem, bestand, nu, uitleg):
    """Leest zoals de agent: een deel per beurt, alleen, zo groot als de raad toelaat. Geeft het aantal beurten."""
    if m := re.search(r"hoogstens (\d+) regels", uitleg):
        regels, n = bestand.split("\n"), int(m[1])
        delen = [gelezen("\n".join(regels[i:i + n]), vanaf=i + 1) for i in range(0, len(regels), n)]
        naam = "Read"
    else:
        n = int(re.search(r"head -c (\d+)", uitleg)[1])
        ruw = bestand.encode()
        delen = [{"stdout": ruw[i:i + n].decode(), "stderr": ""} for i in range(0, len(ruw), n)]
        naam = "Bash"
    for i, deel in enumerate(delen):  # de context groeide door de uitleg en het antwoord
        assert rem(f"d{i}", deel, naam=naam, s1=[beurt(f"b{i}", nu + 900, opdracht(f"d{i}", naam))]) is None
    return len(delen)


@pytest.mark.parametrize("nu", [120_000, 160_000, 172_000, 174_900, 179_000])
@pytest.mark.parametrize("bestand", ["".join(f"{i % 40}.{i % 10}\n" for i in range(9_990)), GROOT * 3,
                                     "kort\n" * 500 + ("lang " * 180 + "\n") * 80], ids=["korte", "een-regel", "gemengd"])
def test_een_deel_volgens_de_raad_komt_altijd_door(rem, nu, bestand):
    """Anders vraagt de rem telkens opnieuw om hetzelfde te lezen."""
    uit = rem("t1", gelezen(bestand), s1=[beurt("a", nu, opdracht("t1", "Read"))])
    bash = rem("t1", {"stdout": bestand, "stderr": ""}, naam="Bash")

    # Zonder regelnummers past de uitvoer van Bash soms wel. Alleen dan mag ze zonder raad door.
    assert (bash is None) == (len(bestand.encode()) <= 175_000 - nu)
    for uitleg in [uit["file"]["content"]] + ([bash["stdout"]] if bash else []):
        assert 1 < lees_volgens_de_raad(rem, bestand, nu, uitleg) < 60


def test_de_raad_in_bytes_leest_het_gevraagde_deel(rem, tmp_path):
    """De opdracht uit de raad, echt uitgevoerd: samen geven de delen het bestand vanaf de gevraagde regel, zonder gat."""
    regels = "overslaan\n" * 40 + "kort\n" * 500 + ("lang " * 180 + "\n") * 80
    bestand = tmp_path / "gemengd.txt"
    bestand.write_text(regels)
    gevraagd = regels[len("overslaan\n") * 40:]

    uitleg = rem("t1", gelezen(gevraagd, vanaf=41), s1=[beurt("a", 174_000, opdracht("t1", "Read"))])["file"]["content"]
    commando, n = re.search(r"`(.*)`", uitleg)[1].replace("<bestand>", str(bestand)), int(re.search(r"head -c (\d+)", uitleg)[1])
    delen, begin = [], 1
    while deel := subprocess.run(commando.replace("<begin>", str(begin)), shell=True, capture_output=True, text=True).stdout:
        delen.append(deel)
        begin += n

    assert "".join(delen) == gevraagd and len(delen) < 60


def test_naast_andere_uitvoer_is_de_raad_eerst_alleen_te_lezen(rem):
    """Wat er dan nog mag, hangt af van de volgende beurt: de rem geeft het getal pas als de opdracht alleen staat."""
    s1 = [beurt("a", 130_000, opdracht("t1", "Read"), opdracht("t2", "Read"))]
    rem("t1", gelezen(KORTE_REGELS), s1=s1)

    uitleg = rem("t2", gelezen(KORTE_REGELS))["file"]["content"]

    assert "alleen" in uitleg and not re.search(r"\d+ regels", uitleg)
    assert rem("t3", gelezen(KORTE_REGELS), s1=[beurt("b", 60_000, opdracht("t3", "Read"))]) is None
