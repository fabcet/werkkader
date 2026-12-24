"""Gedrag van scripts/bijwerken.sh en scripts/werkplek-start.sh, met een nep-claude die zijn argumenten noteert."""
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
BIJWERKEN = WERKKADER / "scripts" / "bijwerken.sh"
START = WERKKADER / "scripts" / "werkplek-start.sh"
UV = shutil.which("uv") or str(pathlib.Path.home() / ".local" / "bin" / "uv")


def script(pad, tekst):
    pad.write_text("#!/bin/sh\n" + tekst, encoding="utf-8")
    pad.chmod(0o755)


@pytest.fixture
def plek(tmp_path):
    """Een thuismap, een remote met main, een clone, en claude en sleep als nep."""
    bin_, thuis = tmp_path / "bin", tmp_path / "thuis"
    bin_.mkdir()
    thuis.mkdir()
    script(bin_ / "claude", 'echo "$PWD: $*" >> "$NEP_LOG"\n'
                            'case "$*" in "plugin list --json") echo "$NEP_PLUGINS";; esac\n'
                            'case "$*" in $NEP_FAALT) echo ruis; echo ruis >&2; exit 1;; esac\n')
    script(bin_ / "sleep", 'echo "sleep $*" >> "$NEP_LOG"\n')
    env = {k: v for k, v in os.environ.items() if not k.startswith(("WERKPLEK_", "WERKKADER_", "CLAUDE"))}
    env |= {"PATH": f"{bin_}:{env['PATH']}", "HOME": str(thuis), "NEP_LOG": str(tmp_path / "log"),
            "NEP_PLUGINS": "[]", "NEP_FAALT": "niets", "GIT_CONFIG_GLOBAL": str(thuis / ".gitconfig"),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    p = Plek(tmp_path, env)
    p.git(tmp_path, "init", "-q", "-b", "main", "bron")
    p.git(tmp_path / "bron", "commit", "-q", "--allow-empty", "-m", "een")
    p.git(tmp_path, "clone", "-q", "bron", "repo")
    # De tests in dit bestand gaan over de kanarie; een andere werkplek staat in test_rijptijd.py.
    p.git(tmp_path, "config", "--global", "werkkader.kanarie", "true")
    return p


class Plek:
    def __init__(self, map_, env):
        self.map, self.env, self.repo = map_, env, map_ / "repo"

    def git(self, map_, *opdracht):
        return subprocess.run(["git", "-C", str(map_), *opdracht], capture_output=True, text=True, env=self.env,
                              check=True).stdout.strip()

    def draai(self, pad, **env):
        return subprocess.run([str(pad)], cwd=self.repo, capture_output=True, text=True, env={**self.env, **env})

    def log(self):
        log = self.map / "log"
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def bijwerken(plek, **env):
    return plek.draai(BIJWERKEN, **{"WERKKADER_BIJWERKEN": "1", "CLAUDE_PROJECT_DIR": str(plek.repo), **env})


PLUGINS_BIJGEWERKT = [
    "plugin marketplace update werkkader", "plugin update werkkader@werkkader",
    "plugin update mattpocock-skills@werkkader", "plugin install caveman@werkkader",
    "plugin update caveman@werkkader"]


def test_bijwerken_zet_de_worktree_op_origin_main_en_werkt_de_plugins_bij(plek):
    plek.git(plek.map / "bron", "commit", "-q", "--allow-empty", "-m", "twee")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.git(plek.repo, "rev-parse", "HEAD") == plek.git(plek.map / "bron", "rev-parse", "HEAD")
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


@pytest.mark.parametrize("main_verder", [True, False], ids=["main-verder", "main-gelijk"])
def test_bijwerken_met_eigen_commits_slaat_alleen_de_merge_over(plek, main_verder):
    if main_verder:
        plek.git(plek.map / "bron", "commit", "-q", "--allow-empty", "-m", "twee")
    plek.git(plek.repo, "commit", "-q", "--allow-empty", "-m", "eigen werk")
    eigen = plek.git(plek.repo, "rev-parse", "HEAD")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.git(plek.repo, "rev-parse", "HEAD") == eigen
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


def test_bijwerken_doet_niets_zonder_de_schakelaar(plek):
    uit = bijwerken(plek, WERKKADER_BIJWERKEN="0")

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.log() == []


def faalt_fetch(plek):
    plek.git(plek.repo, "remote", "set-url", "origin", str(plek.map / "bestaat-niet"))


def faalt_merge(plek):
    """Geen eigen commits, wel een bestand buiten git dat de merge zou overschrijven."""
    (plek.map / "bron" / "bestand").write_text("van main\n", encoding="utf-8")
    plek.git(plek.map / "bron", "add", "bestand")
    plek.git(plek.map / "bron", "commit", "-q", "-m", "twee")
    (plek.repo / "bestand").write_text("van de sessie\n", encoding="utf-8")


@pytest.mark.parametrize("breek, faalt, reden", [
    (faalt_fetch, "niets", "git fetch"),
    (faalt_merge, "niets", "git merge --ff-only"),
    (None, "plugin marketplace*", "catalogus"),
    (None, "plugin update werkkader*", "plugin werkkader"),
    (None, "plugin update mattpocock*", "plugin mattpocock-skills"),
    (None, "plugin install caveman*", "plugin caveman"),
    (None, "plugin update caveman*", "plugin caveman"),
])
def test_bijwerken_mislukt_geeft_een_regel_en_exit_0(plek, breek, faalt, reden):
    if breek:
        breek(plek)
    commit = plek.git(plek.repo, "rev-parse", "--short", "HEAD")

    uit = bijwerken(plek, NEP_FAALT=faalt)

    assert uit.returncode == 0 and uit.stderr == ""
    assert uit.stdout == f"werkkader: bijwerken mislukt ({reden}), deze sessie werkt met {commit}\n"


def kloon_van_werkkader(plek):
    """Een clone van een nep-werkkader die een commit achterloopt, met core.hooksPath erop."""
    bron, kloon = plek.map / "werkkader-bron", plek.map / "kloon van werkkader"
    plek.git(plek.map, "init", "-q", "-b", "main", bron.name)
    (bron / ".claude-plugin").mkdir()
    (bron / ".claude-plugin" / "plugin.json").write_text('{ "name": "werkkader" }\n', encoding="utf-8")
    (bron / "hooks").mkdir()
    (bron / "hooks" / "controle").write_text("oud\n", encoding="utf-8")
    plek.git(bron, "add", ".")
    plek.git(bron, "commit", "-q", "-m", "een")
    plek.git(plek.map, "clone", "-q", bron.name, kloon.name)
    (bron / "hooks" / "controle").write_text("nieuw\n", encoding="utf-8")
    plek.git(bron, "commit", "-q", "-am", "twee")
    plek.git(plek.map, "config", "--global", "core.hooksPath", str(kloon / "hooks"))
    return bron, kloon


@pytest.mark.parametrize("sessie", ["ander-repo", "worktree-van-de-clone"])
def test_bijwerken_zet_de_clone_van_werkkader_op_origin_main(plek, sessie):
    bron, kloon = kloon_van_werkkader(plek)
    werk = kloon / ".claude" / "worktrees" / "werk"
    plek.git(kloon, "worktree", "add", "-q", "-b", "werk", str(werk))
    (kloon / "los").write_text("buiten git\n", encoding="utf-8")

    uit = bijwerken(plek, **({"CLAUDE_PROJECT_DIR": str(werk)} if sessie == "worktree-van-de-clone" else {}))

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.git(kloon, "rev-parse", "main") == plek.git(bron, "rev-parse", "main")
    assert plek.git(kloon, "symbolic-ref", "--short", "HEAD") == "main"
    assert (kloon / "hooks" / "controle").read_text(encoding="utf-8") == "nieuw\n"
    assert (kloon / "los").read_text(encoding="utf-8") == "buiten git\n"
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


@pytest.mark.parametrize("submap, naam", [("", "iets-anders"), ("kopie/", "werkkader")],
                         ids=["ander-repo", "kopie-in-ander-repo"])
def test_bijwerken_laat_een_ander_repo_achter_hookspath_met_rust(plek, submap, naam):
    bron, kloon = kloon_van_werkkader(plek)
    plek.git(bron, "rm", "-q", ".claude-plugin/plugin.json")
    plugin = bron / submap / ".claude-plugin"
    plugin.mkdir(parents=True, exist_ok=True)
    (plugin / "plugin.json").write_text(f'{{ "name": "{naam}" }}\n', encoding="utf-8")
    (bron / submap / "hooks").mkdir(exist_ok=True)
    (bron / submap / "hooks" / "controle").write_text("van dit repo\n", encoding="utf-8")
    plek.git(bron, "add", ".")
    plek.git(bron, "commit", "-q", "-m", "geen werkkader")
    plek.git(kloon, "pull", "-q", "--ff-only")
    plek.git(plek.map, "config", "--global", "core.hooksPath", str(kloon / submap / "hooks"))
    voor = plek.git(kloon, "rev-parse", "HEAD")
    plek.git(bron, "commit", "-q", "--allow-empty", "-m", "verder")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.git(kloon, "rev-parse", "HEAD") == voor
    assert plek.git(kloon, "rev-parse", "origin/main") == voor
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


@pytest.mark.parametrize("geval", ["niet-gezet", "map-bestaat-niet", "kopie-zonder-git"])
def test_bijwerken_zonder_clone_van_werkkader_geeft_geen_uitvoer(plek, geval):
    kopie = plek.map / "kopie"
    if geval != "niet-gezet":
        plek.git(plek.map, "config", "--global", "core.hooksPath", str(kopie / "hooks"))
    if geval == "kopie-zonder-git":
        (kopie / "hooks").mkdir(parents=True)
        (kopie / ".claude-plugin").mkdir()
        (kopie / ".claude-plugin" / "plugin.json").write_text('{ "name": "werkkader" }\n', encoding="utf-8")
    plek.git(plek.map / "bron", "commit", "-q", "--allow-empty", "-m", "twee")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")
    assert plek.git(plek.repo, "rev-parse", "HEAD") == plek.git(plek.map / "bron", "rev-parse", "HEAD")
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


def test_bijwerken_verplaatst_een_andere_branch_van_de_clone_niet(plek):
    _, kloon = kloon_van_werkkader(plek)
    plek.git(kloon, "switch", "-q", "-c", "voorstel")
    voor = plek.git(kloon, "rev-parse", "HEAD")

    uit = bijwerken(plek)

    assert uit.returncode == 0
    assert plek.git(kloon, "rev-parse", "voorstel", "main").split() == [voor, voor]
    assert plek.git(kloon, "symbolic-ref", "--short", "HEAD") == "voorstel"


def toestand(plek, kloon):
    """Alles van de clone wat niet mag veranderen: branches, waar HEAD staat, wijzigingen, stash en de controle."""
    return [plek.git(kloon, "for-each-ref", "refs/heads"), (kloon / ".git" / "HEAD").read_text(encoding="utf-8"),
            plek.git(kloon, "status", "--porcelain"), plek.git(kloon, "stash", "list"),
            (kloon / "hooks" / "controle").read_text(encoding="utf-8")]


def kloon_andere_branch(plek, kloon):
    plek.git(kloon, "switch", "-q", "-c", "voorstel")


def kloon_eigen_commit(plek, kloon):
    """De bron staat al een commit verder, dus fast-forward kan niet meer."""
    plek.git(kloon, "commit", "-q", "--allow-empty", "-m", "eigen werk")


def kloon_fetch_faalt(plek, kloon):
    plek.git(kloon, "remote", "set-url", "origin", str(plek.map / "bestaat-niet"))


def kloon_merge_faalt(plek, kloon):
    """Geen eigen commit, wel een wijziging die de merge zou overschrijven."""
    (kloon / "hooks" / "controle").write_text("eigen wijziging\n", encoding="utf-8")


@pytest.mark.parametrize("breek, reden", [
    (kloon_andere_branch, "staat niet op main"),
    (kloon_eigen_commit, "git merge --ff-only"),
    (kloon_fetch_faalt, "git fetch"),
    (kloon_merge_faalt, "git merge --ff-only"),
], ids=lambda w: getattr(w, "__name__", ""))
def test_bijwerken_meldt_in_een_regel_dat_de_clone_blijft_staan(plek, breek, reden):
    _, kloon = kloon_van_werkkader(plek)
    breek(plek, kloon)
    voor = toestand(plek, kloon)
    commit = plek.git(kloon, "rev-parse", "--short", "HEAD")
    assert commit != plek.git(plek.repo, "rev-parse", "--short", "HEAD")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stderr) == (0, "")
    assert uit.stdout == f"werkkader: clone {kloon} niet bijgewerkt ({reden}), de git-hooks draaien op {commit}\n"
    assert toestand(plek, kloon) == voor
    assert [r.split(": ", 1)[1] for r in plek.log()] == PLUGINS_BIJGEWERKT


def test_bijwerken_meldt_een_clone_die_git_niet_kan_lezen(plek):
    """Zoals bij een clone van een andere gebruiker: er is een .git, maar git weigert."""
    _, kloon = kloon_van_werkkader(plek)
    (kloon / ".git" / "HEAD").write_text("kapot\n", encoding="utf-8")

    uit = bijwerken(plek)

    assert (uit.returncode, uit.stderr) == (0, "")
    assert uit.stdout == (f"werkkader: clone {kloon} niet bijgewerkt (git kan ze niet lezen), "
                          "de git-hooks draaien op onbekend\n")


def test_bijwerken_stasht_nooit_in_de_clone(plek):
    """Ook niet als de eigenaar merge.autoStash aanzette."""
    _, kloon = kloon_van_werkkader(plek)
    plek.git(plek.map, "config", "--global", "merge.autoStash", "true")
    voor = plek.git(kloon, "rev-parse", "HEAD")
    (kloon / "hooks" / "controle").write_text("eigen wijziging\n", encoding="utf-8")

    uit = bijwerken(plek)

    assert uit.returncode == 0
    assert plek.git(kloon, "rev-parse", "HEAD") == voor
    assert (kloon / "hooks" / "controle").read_text(encoding="utf-8") == "eigen wijziging\n"
    assert plek.git(kloon, "stash", "list") == ""


def blokken(repo, inhoud, venster='{"autoCompactWindow": 185000}'):
    (repo / ".claude").mkdir(exist_ok=True)
    (repo / ".claude" / "settings.json").write_text(venster, encoding="utf-8")
    (repo / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text(f"<!-- werkkader:begin alle -->\n{inhoud}<!-- werkkader:end alle -->\n", encoding="utf-8")


def melding_blokken(plek, sync):
    return ("werkkader: de blokken in AGENTS.md wijken af van het werkkader op deze werkplek. Kijk eerst na of ze niet "
            f"nieuwer zijn. Zo niet, bijwerken: \"{sync}\" \"{plek.repo}\"\n")


def test_bijwerken_meldt_een_verouderd_blok_en_zwijgt_als_het_klopt(plek):
    blokken(plek.repo, "oud\n")
    assert bijwerken(plek, UV=UV).stdout == melding_blokken(plek, WERKKADER / "scripts" / "sync.py")

    blokken(plek.repo, (WERKKADER / "afspraken" / "alle.md").read_text(encoding="utf-8"))
    uit = bijwerken(plek, UV=UV)
    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")


def test_bijwerken_vraagt_de_agent_om_een_ontbrekend_venster_zelf_te_zetten(plek):
    blokken(plek.repo, (WERKKADER / "afspraken" / "alle.md").read_text(encoding="utf-8"), venster="{}")

    uit = bijwerken(plek, UV=UV)

    [regel] = uit.stdout.splitlines()
    assert ".claude/settings.json" in regel and "zonder te vragen" in regel
    assert regel.endswith(f'"{WERKKADER / "scripts" / "sync.py"}" "{plek.repo}"')


def test_bijwerken_vergelijkt_de_blokken_met_de_bijgewerkte_clone(plek):
    bron, kloon = kloon_van_werkkader(plek)
    (bron / "scripts").mkdir()
    shutil.copy(WERKKADER / "scripts" / "sync.py", bron / "scripts")
    (bron / "afspraken").mkdir()
    (bron / "afspraken" / "alle.md").write_text("nieuw\n", encoding="utf-8")
    plek.git(bron, "add", ".")
    plek.git(bron, "commit", "-q", "-m", "drie")

    blokken(plek.repo, "nieuw\n")
    assert bijwerken(plek, UV=UV).stdout == ""
    blokken(plek.repo, "oud\n")
    assert bijwerken(plek, UV=UV).stdout == melding_blokken(plek, kloon / "scripts" / "sync.py")


def test_bijwerken_meldt_een_verouderd_blok_ook_als_een_stap_mislukt(plek):
    faalt_fetch(plek)
    blokken(plek.repo, "oud\n")

    uit = bijwerken(plek, UV=UV)

    assert uit.returncode == 0 and uit.stderr == ""
    assert "bijwerken mislukt (git fetch)" in uit.stdout
    assert uit.stdout.endswith(melding_blokken(plek, WERKKADER / "scripts" / "sync.py"))


def test_bijwerken_zwijgt_over_de_blokken_zonder_uv(plek):
    blokken(plek.repo, "oud\n")

    uit = bijwerken(plek, UV="/bestaat/niet")

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")


def hooks_bij(bron):
    """De hooks die Claude Code bij deze start van een sessie draait, volgens hooks.json, op de geheugensteun na.

    Die loopt bij elke start en werkt niets bij: tests/test_geheugensteun.py."""
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    return [h for groep in hooks["SessionStart"] if re.fullmatch(groep.get("matcher", ".*"), bron) for h in groep["hooks"]
            if h["command"] != '"${CLAUDE_PLUGIN_ROOT}"/hooks/geheugensteun.sh']


def na_clear(plek, **env):
    (hook,) = hooks_bij("clear")
    return subprocess.run(["sh", "-c", hook["command"]], cwd=plek.repo, capture_output=True, text=True,
                          env={**plek.env, "CLAUDE_PLUGIN_ROOT": str(WERKKADER), "WERKKADER_BIJWERKEN": "1",
                               "CLAUDE_PROJECT_DIR": str(plek.repo), "UV": UV, **env})


def test_na_clear_komt_de_regel_bij_een_verouderd_blok_en_niets_als_het_klopt(plek):
    blokken(plek.repo, "oud\n")
    uit = na_clear(plek)
    assert (uit.returncode, uit.stdout, uit.stderr) == (
        0, melding_blokken(plek, WERKKADER / "scripts" / "sync.py"), "")

    blokken(plek.repo, (WERKKADER / "afspraken" / "alle.md").read_text(encoding="utf-8"))
    uit = na_clear(plek)
    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")


def test_na_clear_verandert_er_niets_aan_de_worktree_de_clone_of_de_plugins(plek):
    """De worktree en de clone lopen allebei achter op hun origin/main, en die op de remote: een merge en een fetch zouden
    allebei te zien zijn. Een andere sessie kan al een fetch gedaan hebben, dus ook een merge alleen telt."""
    bron_kloon, kloon = kloon_van_werkkader(plek)
    for bron, map_ in ((plek.map / "bron", plek.repo), (bron_kloon, kloon)):
        plek.git(bron, "commit", "-q", "--allow-empty", "-m", "al opgehaald")
        plek.git(map_, "fetch", "-q", "origin")
        (map_ / ".git" / "FETCH_HEAD").unlink()
        plek.git(bron, "commit", "-q", "--allow-empty", "-m", "nog niet opgehaald")
    blokken(plek.repo, "oud\n")

    def momentopname():
        return [(plek.git(map_, "for-each-ref"), plek.git(map_, "rev-parse", "HEAD"),
                 plek.git(map_, "status", "--porcelain"), (map_ / ".git" / "FETCH_HEAD").exists())
                for map_ in (plek.repo, kloon)] + [(plek.repo / "AGENTS.md").read_text(encoding="utf-8")]

    voor = momentopname()
    uit = na_clear(plek)

    assert uit.stdout == melding_blokken(plek, WERKKADER / "scripts" / "sync.py")
    assert momentopname() == voor
    assert plek.log() == []

    # Tegenproef: dezelfde toestand verandert wel bij de start van een sessie.
    bijwerken(plek, UV=UV)
    assert momentopname() != voor and plek.log() != []


def test_na_clear_gebeurt_er_niets_zonder_de_schakelaar(plek):
    blokken(plek.repo, "oud\n")

    uit = na_clear(plek, WERKKADER_BIJWERKEN="0")

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")


def test_na_clear_zwijgt_de_hook_als_de_map_van_de_sessie_weg_is(plek):
    uit = na_clear(plek, CLAUDE_PROJECT_DIR=str(plek.map / "bestaat-niet"))

    assert (uit.returncode, uit.stdout, uit.stderr) == (0, "", "")


def test_de_timeout_na_clear_is_groter_dan_de_vergelijking(plek):
    blokken(plek.repo, "oud\n")
    script(plek.map / "bin" / "timeout", 'echo "$1" >> "$NEP_LOG.timeout"; shift; exec "$@"\n')

    na_clear(plek)

    stappen = [int(r) for r in (plek.map / "log.timeout").read_text(encoding="utf-8").split()]
    assert len(stappen) == 1
    assert hooks_bij("clear")[0]["timeout"] > sum(stappen)


@pytest.mark.parametrize("bron", ["startup", "resume"])
def test_bij_de_start_van_een_sessie_loopt_alleen_het_volledige_bijwerken(bron):
    assert [h["command"] for h in hooks_bij(bron)] == ['"${CLAUDE_PLUGIN_ROOT}"/scripts/bijwerken.sh']


def test_de_timeout_van_de_hook_is_groter_dan_alle_stappen_samen(plek):
    """Een nep-timeout noteert hoelang elke stap hoogstens mag duren; alle stappen lopen."""
    kloon_van_werkkader(plek)
    blokken(plek.repo, "oud\n")
    script(plek.map / "bin" / "timeout", 'echo "$1" >> "$NEP_LOG.timeout"; shift; exec "$@"\n')
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    bijwerken(plek, UV=UV)

    stappen = [int(r) for r in (plek.map / "log.timeout").read_text(encoding="utf-8").split()]
    assert len(stappen) == 9
    assert hooks["SessionStart"][0]["hooks"][0]["timeout"] > sum(stappen)


def test_de_plugin_start_bijwerken_bij_het_begin_van_een_sessie():
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    opdracht = hooks["SessionStart"][0]["hooks"][0]["command"]

    assert opdracht == '"${CLAUDE_PLUGIN_ROOT}"/scripts/bijwerken.sh'
    assert os.access(BIJWERKEN, os.X_OK)


def test_caveman_staat_standaard_aan(tmp_path):
    catalogus = json.loads((WERKKADER / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    caveman = next(p for p in catalogus["plugins"] if p["name"] == "caveman")
    (tmp_path / "SKILL.md").write_text("de skill\n", encoding="utf-8")

    uit = subprocess.run(["sh", "-c", caveman["hooks"]["SessionStart"][0]["hooks"][0]["command"]],
                         capture_output=True, text=True, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(tmp_path)})

    assert uit.returncode == 0, uit.stderr
    assert uit.stdout.startswith("Caveman staat standaard aan.") and uit.stdout.endswith("\nde skill\n")
    assert len(caveman["source"]["sha"]) == 40


def test_elke_plugin_van_buiten_komt_via_https():
    """De werkplek laat alleen http(s) door, en de bron "github" haalt een plugin via ssh op."""
    catalogus = json.loads((WERKKADER / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    bronnen = [p["source"] for p in catalogus["plugins"] if p["source"] != "./"]

    assert bronnen
    assert all(b.get("url", "").startswith("https://") for b in bronnen), bronnen


@pytest.mark.parametrize("klaar, repo", [(False, "repo"), (True, "leeg")], ids=["geen-klaar", "geen-git"])
def test_start_wacht_zonder_setup(plek, klaar, repo):
    (plek.map / "leeg").mkdir()
    if klaar:
        (plek.map / "thuis" / ".werkplek-klaar").touch()

    uit = plek.draai(START, WERKPLEK_REPO=str(plek.map / repo))

    assert uit.stdout == "werkplek: setup niet klaar\n"
    assert plek.log() == ["sleep infinity"]


def test_start_installeert_wat_ontbreekt_en_start_remote_control(plek):
    (plek.map / "thuis" / ".werkplek-klaar").touch()

    uit = plek.draai(START, WERKPLEK_REPO=str(plek.repo), WERKPLEK_NAAM="mijn plek",
                     NEP_PLUGINS='[{"id": "werkkader@werkkader"}]')

    assert uit.returncode == 0, uit.stderr
    assert [r.split(": ", 1)[1] for r in plek.log()] == [
        "plugin list --json", "plugin marketplace add fabcet/werkkader", "plugin install mattpocock-skills@werkkader",
        "plugin marketplace add fabcet/werkkader", "plugin install caveman@werkkader",
        "remote-control --spawn worktree --name mijn plek --capacity 4"]
    assert plek.log()[-1].startswith(f"{plek.repo}: ")
    assert plek.git(plek.repo, "config", "--global", "core.hooksPath") == str(WERKKADER / "hooks")


def test_start_gaat_door_als_een_plugin_niet_lukt(plek):
    (plek.map / "thuis" / ".werkplek-klaar").touch()

    uit = plek.draai(START, WERKPLEK_REPO=str(plek.repo), WERKPLEK_CAPACITEIT="2", NEP_FAALT="plugin install*")

    assert "plugin werkkader niet geinstalleerd" in uit.stderr
    assert plek.log()[-1].endswith("remote-control --spawn worktree --name repo --capacity 2")
