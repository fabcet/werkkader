"""De rijptijd (besluiten 116, 117, 143): scripts/vrijgeven.py kiest, scripts/bijwerken.sh volgt. Met een nep-gh."""
import datetime
import json
import re
import subprocess
import sys

import pytest
from test_werkplek import BIJWERKEN, PLUGINS_BIJGEWERKT, START, WERKKADER, blokken, plek, script  # noqa: F401

NU = datetime.datetime.now(datetime.timezone.utc)
VRIJGEVEN = WERKKADER / "scripts" / "vrijgeven.py"


def geleden(dagen):
    return (NU - datetime.timedelta(days=dagen)).isoformat(timespec="seconds")


class Rijp:
    """Een remote van werkkader, de clone van een werkplek, en de clone waarin de taak op GitHub loopt."""

    def __init__(self, plek):
        self.plek, self.git, self.map = plek, plek.git, plek.map
        self.bron, self.kloon, self.taak = (self.map / n for n in ("wk.git", "wk", "taak"))
        self.git(self.map, "init", "-q", "--bare", "-b", "main", "wk.git")
        self.git(self.map, "clone", "-q", "wk.git", "taak")
        for pad, tekst in ((".claude-plugin/plugin.json", '{ "name": "werkkader" }\n'), ("scripts/vrijgeven.py", ""),
                           ("hooks/controle", ""),
                           ("scripts/cloud-start.sh", (WERKKADER / "scripts/cloud-start.sh").read_text(encoding="utf-8"))):
            (self.taak / pad).parent.mkdir(exist_ok=True)
            (self.taak / pad).write_text(tekst, encoding="utf-8")
        self.git(self.taak, "add", ".")
        self.oud = self.versie("oud", 9)
        self.git(self.map, "clone", "-q", "wk.git", "wk")
        self.git(self.map, "config", "--global", "core.hooksPath", str(self.kloon / "hooks"))
        self.issues([])
        script(self.map / "bin" / "gh", 'case "$*" in *issues*) cat "$NEP_ISSUES";; *labels*) [ -z "$NEP_GEEN_LABEL" ];;'
                                        ' *) echo \'{"owner": {"id": 1, "login": "baas"}}\';; esac\n')

    def versie(self, naam, dagen, *opdracht):
        env = {**self.plek.env, "GIT_COMMITTER_DATE": geleden(dagen), "GIT_AUTHOR_DATE": geleden(dagen)}
        subprocess.run(["git", "-C", str(self.taak), *(opdracht or ("commit", "-q", "--allow-empty")), "-m", naam],
                       check=True, env=env, capture_output=True)
        self.git(self.taak, "push", "-q", "origin", "main")
        return self.git(self.taak, "rev-parse", "HEAD")

    def issues(self, lijst):
        # Twee pagina's, zoals gh --paginate --slurp ze geeft: wat telt, staat op de tweede.
        (self.map / "issues.json").write_text(json.dumps([[], lijst]), encoding="utf-8")

    def vrijgeven(self, **env):
        return subprocess.run([sys.executable, str(VRIJGEVEN)], cwd=self.taak, capture_output=True, text=True,
                              env={**self.plek.env, "NEP_ISSUES": str(self.map / "issues.json"),
                                   "GITHUB_REPOSITORY": "baas/werkkader", "GITHUB_EVENT_NAME": "schedule", **env})

    def dringend(self, reden, wie="baas"):
        return self.vrijgeven(GITHUB_EVENT_NAME="workflow_dispatch", VRIJGEVEN_REDEN=reden, GITHUB_TRIGGERING_ACTOR=wie)

    def tak(self):
        return self.git(self.bron, "for-each-ref", "--format=%(objectname)", "refs/heads/vrijgegeven")

    def bijwerken(self, kanarie):
        self.git(self.map, "config", "--global", "werkkader.kanarie", str(kanarie).lower())
        uit = self.plek.draai(BIJWERKEN, WERKKADER_BIJWERKEN="1", CLAUDE_PROJECT_DIR=str(self.plek.repo))
        assert (uit.returncode, uit.stderr) == (0, "") and len(uit.stdout.splitlines()) <= 1
        return uit.stdout

    def staat(self):
        return self.git(self.kloon, "rev-parse", "main")

    def claude(self):
        return [r.split(": ", 1)[1] for r in self.plek.log()]


@pytest.fixture
def rijp(plek):  # noqa: F811
    return Rijp(plek)


def probleem(open_=True, dicht=None, wie=1, **extra):
    return {"number": 5, "state": "open" if open_ else "closed", "closed_at": dicht, "user": {"id": wie}, **extra}


def test_een_ander_project_krijgt_de_versie_van_7_dagen_en_de_kanarie_de_nieuwste(rijp):
    rijp_genoeg, nieuw = rijp.versie("rijp", 7.01), rijp.versie("nieuw", 6.9)
    uit = rijp.vrijgeven()
    assert uit.returncode == 0 and rijp.tak() == rijp_genoeg, uit.stderr

    assert rijp.bijwerken(kanarie=False) == ""
    assert rijp.staat() == rijp_genoeg
    # De catalogus is de clone zelf, dus de plugins hebben dezelfde versie.
    assert rijp.claude() == ["plugin list --json", f"plugin marketplace add {rijp.kloon}", *PLUGINS_BIJGEWERKT[1:]]

    assert rijp.bijwerken(kanarie=True) == ""
    assert rijp.staat() == nieuw
    assert rijp.claude()[-5:] == PLUGINS_BIJGEWERKT


def test_een_open_probleem_houdt_alleen_de_kanarie_niet_tegen(rijp):
    rijp.vrijgeven()
    nieuw = rijp.versie("nieuw", 8)
    rijp.issues([probleem()])
    assert rijp.vrijgeven().returncode == 0 and rijp.tak() == rijp.oud
    rijp.bijwerken(kanarie=False)
    assert rijp.staat() == rijp.oud
    rijp.bijwerken(kanarie=True)
    assert rijp.staat() == nieuw


def test_zonder_open_probleem_gaat_de_versie_door(rijp):
    nieuw = rijp.versie("nieuw", 8)
    rijp.vrijgeven()
    rijp.bijwerken(kanarie=False)
    assert rijp.staat() == nieuw


@pytest.mark.parametrize("issue, vrij", [
    (probleem(False, geleden(6.9)), False), (probleem(False, geleden(7.1)), True),
    (probleem(wie=2), False), (probleem(False, geleden(6.9), wie=2), False), (probleem(pull_request={}), True)],
    ids=["pas-gesloten", "lang-gesloten", "van-een-ander", "van-een-ander-pas-gesloten", "een-pr"])
def test_welk_issue_telt(rijp, issue, vrij):
    rijp.issues([issue])
    assert rijp.vrijgeven().returncode == 0
    assert bool(rijp.tak()) == vrij


@pytest.mark.parametrize("inhoud, env", [("geen json", {}), ('{"message": "fout"}', {}), ('[[{"number": 5}]]', {}),
                                         ("[[]]", {"NEP_GEEN_LABEL": "1"})])
def test_issues_niet_leesbaar_dan_faalt_de_taak(rijp, inhoud, env):
    (rijp.map / "issues.json").write_text(inhoud, encoding="utf-8")
    uit = rijp.vrijgeven(**env)
    assert uit.returncode == 1 and uit.stderr and not rijp.tak()


def test_de_merge_telt_niet_de_losse_commit(rijp):
    rijp.git(rijp.taak, "switch", "-q", "-c", "voorstel")
    env = {**rijp.plek.env, "GIT_COMMITTER_DATE": geleden(8)}
    subprocess.run(["git", "-C", str(rijp.taak), "commit", "-q", "--allow-empty", "-m", "los"], check=True, env=env)
    rijp.git(rijp.taak, "switch", "-q", "main")
    rijp.versie("merge", 1, "merge", "-q", "--no-ff", "voorstel")
    rijp.vrijgeven()
    assert rijp.tak() == rijp.oud


def test_dringend_slaat_rijptijd_en_probleem_over_en_bewaart_de_reden(rijp):
    rijp.vrijgeven()
    nieuw = rijp.versie("fix", 0)
    rijp.issues([probleem()])
    reden = 'lek dicht; $(touch "gevaar")'
    assert rijp.dringend(reden).returncode == 0 and rijp.tak() == nieuw
    assert reden in rijp.git(rijp.bron, "for-each-ref", "--format=%(contents)", "refs/tags/dringend")
    assert rijp.dringend(reden).returncode == 0 and rijp.vrijgeven().returncode == 0  # opnieuw draaien mag
    assert rijp.tak() == nieuw
    rijp.bijwerken(kanarie=False)
    assert rijp.staat() == nieuw


@pytest.mark.parametrize("reden", ["#41 lek in de hook", "lek\n#41\n\n\n# einde", "# "])
def test_een_reden_met_een_hekje_blijft_volledig_leesbaar(rijp, reden):
    nieuw = rijp.versie("fix", 0)
    assert rijp.dringend(reden).returncode == 0 and rijp.tak() == nieuw
    assert rijp.git(rijp.bron, "for-each-ref", "--format=%(contents)", "refs/tags/dringend") == reden.strip()
    # De leesopdracht letterlijk uit README.md; git springt elke volgende regel in.
    [lees] = re.findall(r"`(git tag [^`]*)`", (WERKKADER / "README.md").read_text(encoding="utf-8"))
    uit = subprocess.run(["bash", "-c", lees], cwd=rijp.bron, env=rijp.plek.env, capture_output=True, text=True, check=True)
    naam, tekst = uit.stdout.split(maxsplit=1)
    assert naam.startswith("dringend/")
    assert [r.strip() for r in tekst.strip().splitlines()] == reden.strip().splitlines()


@pytest.mark.parametrize("reden, wie", [("", "baas"), (" \n", "baas"), ("lek", "vreemde")])
def test_dringend_zonder_reden_of_door_een_ander_wordt_geweigerd(rijp, reden, wie):
    assert rijp.dringend(reden, wie).returncode == 1 and not rijp.tak()


def test_de_tak_wordt_nooit_overschreven(rijp):
    vreemd = rijp.git(rijp.taak, "commit-tree", "HEAD^{tree}", "-m", "vreemd")
    rijp.git(rijp.taak, "push", "-q", "origin", f"{vreemd}:refs/heads/vrijgegeven")
    assert rijp.vrijgeven().returncode == 1 and rijp.tak() == vreemd


def test_een_versie_die_de_rijptijd_niet_kent_komt_niet_vrij(rijp):
    rijp.git(rijp.taak, "rm", "-q", "scripts/vrijgeven.py")
    rijp.versie("zonder", 8)
    rijp.vrijgeven()
    assert rijp.tak() == rijp.oud


@pytest.mark.parametrize("geval", ["geen-tak", "geen-remote"])
def test_zonder_vrijgegeven_versie_blijft_alles_staan(rijp, geval):
    rijp.versie("nieuw", 0)
    if geval == "geen-remote":
        rijp.git(rijp.kloon, "remote", "set-url", "origin", str(rijp.map / "weg"))
    assert "niet bijgewerkt" in rijp.bijwerken(kanarie=False)
    assert rijp.staat() == rijp.oud and rijp.claude() == []


def test_zonder_clone_blijven_de_plugins_staan(rijp):
    rijp.git(rijp.map, "config", "--global", "--unset", "core.hooksPath")
    assert "geen clone" in rijp.bijwerken(kanarie=False)
    assert rijp.claude() == []


def test_wie_verder_staat_gaat_niet_achteruit(rijp):
    rijp.vrijgeven()
    nieuw = rijp.versie("nieuw", 1)
    rijp.plek.env["NEP_PLUGINS"] = json.dumps([{"id": "werkkader@werkkader", "version": nieuw[:12]}], indent=2)
    rijp.bijwerken(kanarie=False)  # de plugin staat verder dan de clone
    assert rijp.claude() == ["plugin list --json"]
    rijp.bijwerken(kanarie=True)
    assert rijp.bijwerken(kanarie=False) == "" and rijp.staat() == nieuw


def test_zonder_instelling_geen_kanarie_behalve_de_werkplek_van_het_werkkader(rijp):
    rijp.vrijgeven()
    nieuw = rijp.versie("nieuw", 1)
    rijp.git(rijp.map, "config", "--global", "--unset", "werkkader.kanarie")
    for project, verwacht in ((rijp.plek.repo, rijp.oud), (rijp.kloon, nieuw)):
        rijp.plek.draai(BIJWERKEN, WERKKADER_BIJWERKEN="1", CLAUDE_PROJECT_DIR=str(project))
        assert rijp.staat() == verwacht


def test_de_timeout_volstaat_ook_zonder_kanarie(rijp):
    script(rijp.map / "bin" / "timeout", 'echo "$1" >> "$NEP_LOG.timeout"; shift; exec "$@"\n')
    rijp.vrijgeven()
    blokken(rijp.plek.repo, "oud\n")
    rijp.bijwerken(kanarie=False)
    stappen = [int(r) for r in (rijp.map / "log.timeout").read_text().split()]
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert len(stappen) == 10 and hooks["SessionStart"][0]["hooks"][0]["timeout"] > sum(stappen)


def test_een_eerste_start_op_een_server_neemt_de_clone_als_catalogus(plek):  # noqa: F811
    plek.git(plek.map, "config", "--global", "--unset", "werkkader.kanarie")
    (plek.map / "thuis" / ".werkplek-klaar").touch()
    plek.draai(START, WERKPLEK_REPO=str(plek.repo))
    assert any(r.endswith(f"marketplace add {WERKKADER}") for r in plek.log())
    assert not any("fabcet/werkkader" in r for r in plek.log())


@pytest.mark.parametrize("vrij", [True, False])
def test_een_eerste_installatie_in_de_cloud(rijp, vrij):
    """Het deel van het setup-script dat de clone ophaalt, letterlijk uit de handleiding."""
    if vrij:
        rijp.vrijgeven()
    nieuw = rijp.versie("nieuw", 1)
    tekst = (WERKKADER / "docs" / "aansluiten.md").read_text(encoding="utf-8")
    [setup] = re.findall(r"```bash\n(#!/bin/bash\n.*?)```", tekst, flags=re.S)
    rijp.git(rijp.map, "config", "--global", f"url.{rijp.bron}.insteadOf", "https://github.com/fabcet/werkkader.git")
    log = rijp.map / "setup.log"
    for naam in ("uv", "gitleaks", "curl"):
        script(rijp.map / "bin" / naam, "exit 0\n")
    subprocess.run(["bash", "-c", setup], env={**rijp.plek.env, "WERKKADER_LOG": str(log)}, check=True)
    kloon = rijp.map / "thuis" / "werkkader"
    assert rijp.git(kloon, "rev-parse", "main") == (rijp.oud if vrij else nieuw)
    assert rijp.git(kloon, "symbolic-ref", "--short", "HEAD") == "main"
    assert ("nog geen vrijgegeven versie" in log.read_text(encoding="utf-8")) != vrij


def test_de_taak_op_github_heeft_kleine_rechten_en_geen_reden_in_de_shell():
    taak = (WERKKADER / ".github" / "workflows" / "vrijgeven.yml").read_text(encoding="utf-8")
    assert re.findall(r"^ +(\S+): (?:read|write)$", taak, flags=re.M) == ["contents", "issues"]
    assert all(re.search(r"@[0-9a-f]{40} ", r) for r in taak.splitlines() if "uses:" in r)
    assert [r.strip() for r in taak.splitlines() if "inputs." in r] == ["VRIJGEVEN_REDEN: ${{ inputs.reden }}"]


def test_een_herhaalde_dringende_vrijgave_geeft_niets_vrij(rijp):
    # Een agent kan een vroegere vrijgave herhalen: dan staat er intussen een nieuwere main.
    rijp.vrijgeven()
    rijp.versie("fix", 0)
    uit = rijp.vrijgeven(GITHUB_EVENT_NAME="workflow_dispatch", VRIJGEVEN_REDEN="lek", GITHUB_TRIGGERING_ACTOR="baas",
                         GITHUB_RUN_ATTEMPT="2")
    assert uit.returncode == 1 and "Run workflow" in uit.stderr
    assert rijp.tak() == rijp.oud


def test_de_dagelijkse_vrijgave_mag_herhaald_worden(rijp):
    assert rijp.vrijgeven(GITHUB_RUN_ATTEMPT="2").returncode == 0
    assert rijp.tak() == rijp.oud
