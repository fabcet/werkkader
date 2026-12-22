"""scripts/cloud-start.sh: zet een werkplek in de cloud klaar, met een nep-claude. Niets komt van het internet."""
import os
import pathlib
import re
import shutil
import subprocess

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
START = WERKKADER / "scripts" / "cloud-start.sh"
UV = os.environ.get("UV") or shutil.which("uv") or str(pathlib.Path.home() / ".local/bin/uv")
HANDLEIDING = (WERKKADER / "docs" / "aansluiten.md").read_text(encoding="utf-8")


def script(pad, tekst):
    pad.write_text("#!/bin/sh\n" + tekst, encoding="utf-8")
    pad.chmod(0o755)


@pytest.fixture
def plek(tmp_path):
    """Een thuismap met een woordenlijst, en claude, uv, gitleaks en curl als nep."""
    bin_, thuis = tmp_path / "bin", tmp_path / "thuis"
    bin_.mkdir()
    (thuis / ".config/werkkader/woorden").mkdir(parents=True)
    (thuis / ".config/werkkader/woorden/alle").write_text("Zonnebloem\n", encoding="utf-8")
    script(bin_ / "claude", 'echo "$*" >> "$NEP_LOG"\ncase "$*" in $NEP_FAALT) exit 1;; esac\n')
    for naam in ("uv", "gitleaks"):
        script(bin_ / naam, "exit 0\n")
    script(bin_ / "curl", "exit 1\n")
    env = {"PATH": f"{bin_}:/usr/bin:/bin", "HOME": str(thuis), "NEP_LOG": str(tmp_path / "log"), "NEP_FAALT": "niets",
           "WERKKADER_LOG": str(tmp_path / "setup.log"), "WERKKADER_BIN": str(tmp_path / "doel")}
    return tmp_path, env


def draai(plek, **env):
    map_, basis = plek
    r = subprocess.run(["bash", str(START)], cwd=map_, capture_output=True, text=True, env={**basis, **env})
    assert r.returncode == 0, r.stderr  # een setup-script dat faalt, houdt de sessie tegen
    log = (map_ / "setup.log").read_text(encoding="utf-8")
    return log, log.splitlines()[-1]


def hooks(plek):
    return subprocess.run(["git", "config", "--global", "core.hooksPath"], capture_output=True, text=True,
                          env=plek[1]).stdout.strip()


def test_zet_alles_klaar(plek):
    log, einde = draai(plek)

    assert einde == "werkkader: klaar", log
    assert hooks(plek) == str(WERKKADER / "hooks")
    assert (plek[0] / "log").read_text().splitlines() == [
        f"plugin marketplace add {WERKKADER}",  # de clone zelf: zo is er geen tweede login nodig
        "plugin install werkkader@werkkader",
        "plugin install mattpocock-skills@werkkader",
        "plugin install caveman@werkkader",
    ]
    assert (pathlib.Path(plek[1]["HOME"]) / ".local/bin/uv").exists()  # daar zoeken de git-hooks


def test_een_tweede_keer_mag(plek):
    draai(plek)

    assert draai(plek)[1] == "werkkader: klaar"


@pytest.mark.parametrize("inhoud", [None, "", "\n \n", "VUL HIER DE NAMEN IN, een per regel\n"])
def test_zonder_woordenlijst_niet_klaar(plek, inhoud):
    lijst = pathlib.Path(plek[1]["HOME"]) / ".config/werkkader/woorden/alle"
    lijst.unlink()
    if inhoud is not None:
        lijst.write_text(inhoud, encoding="utf-8")

    log, einde = draai(plek)

    assert einde.startswith("werkkader: NIET klaar") and "woordenlijst" in einde, log


def test_de_log_noemt_geen_verboden_woord(plek):
    assert "zonnebloem" not in draai(plek)[0].lower()


def test_een_plugin_die_faalt_houdt_de_rest_niet_tegen(plek):
    log, einde = draai(plek, NEP_FAALT="plugin install mattpocock*")

    assert einde.startswith("werkkader: NIET klaar") and "mattpocock-skills" in einde, log
    assert "plugin install caveman@werkkader" in (plek[0] / "log").read_text()
    assert hooks(plek)  # de git-hooks staan er altijd: zonder gereedschap weigeren ze, en dat is de bedoeling


def test_gitleaks_die_niet_te_halen_is(plek):
    (plek[0] / "bin" / "gitleaks").unlink()

    log, einde = draai(plek, PATH=f"{plek[0] / 'bin'}:/usr/bin:/bin")

    if shutil.which("gitleaks", path="/usr/bin:/bin"):
        pytest.skip("gitleaks staat in /usr/bin")
    assert einde.startswith("werkkader: NIET klaar") and "gitleaks" in einde, log


def test_gitleaks_met_een_ander_controlegetal_komt_er_niet_op(plek):
    (plek[0] / "bin" / "gitleaks").unlink()
    script(plek[0] / "bin" / "curl", 'while [ "$1" != -o ]; do shift; done\necho vals > "$2"\n')

    log, einde = draai(plek)

    if shutil.which("gitleaks", path="/usr/bin:/bin"):
        pytest.skip("gitleaks staat in /usr/bin")
    assert "gitleaks" in einde, log
    assert not (plek[0] / "doel" / "gitleaks").exists()


# --- het setup-script dat de eigenaar plakt, letterlijk uit de handleiding


def setup_script():
    [tekst] = re.findall(r"```bash\n(#!/bin/bash\n.*?)```", HANDLEIDING, flags=re.S)
    return tekst


def test_mislukt_de_clone_dan_zegt_de_log_het(plek):
    # Dan is er geen cloud-start.sh: het geplakte script moet het zelf zeggen. Gevonden bij de eerste keuring.
    map_, env = plek
    subprocess.run(["git", "config", "--global", f"url.{map_ / 'bestaat-niet'}.insteadOf",
                    "https://github.com/fabcet/werkkader.git"], check=True, env=env)

    r = subprocess.run(["bash", "-c", setup_script().replace("VUL HIER DE SLEUTEL IN", "geheim-123")], cwd=map_,
                       capture_output=True, text=True, env=env)

    log = (map_ / "setup.log").read_text(encoding="utf-8")
    assert r.returncode == 0 and log.splitlines()[-1].startswith("werkkader: NIET klaar"), r.stderr + log
    assert len(log.splitlines()) > 1  # ook de fout van git zelf
    assert "geheim-123" not in r.stdout + r.stderr + log


def test_het_setup_script_uit_de_handleiding(plek):
    map_, env = plek
    thuis = pathlib.Path(env["HOME"])
    shutil.rmtree(thuis / ".config")
    # GitHub is hier een lokale kopie van dit repo, met wat nog niet gecommit is.
    bron = map_ / "bron"
    shutil.copytree(WERKKADER, bron, ignore=shutil.ignore_patterns(".git", "__pycache__", "_site"))
    git = {**env, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for opdracht in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", str(bron), *opdracht], check=True, env=git)
    subprocess.run(["git", "config", "--global", f"url.{bron}.insteadOf", "https://github.com/fabcet/werkkader.git"],
                   check=True, env=env)
    tekst = setup_script().replace("VUL HIER DE SLEUTEL IN", "geheim-123").replace("VUL HIER DE NAMEN IN, een per regel", "Zonnebloem")
    assert "VUL HIER" not in tekst

    r = subprocess.run(["bash", "-c", tekst], cwd=map_, capture_output=True, text=True, env=env)

    log = (map_ / "setup.log").read_text(encoding="utf-8")
    assert r.returncode == 0 and log.splitlines()[-1] == "werkkader: klaar", r.stderr + log
    assert "geheim-123" not in r.stdout + r.stderr + log
    assert (thuis / ".config/werkkader/woorden/alle").read_text(encoding="utf-8") == "Zonnebloem\n"
    sleutel = thuis / ".config/werkkader/sleutel"
    assert sleutel.stat().st_mode & 0o077 == 0
    # De clone haalt haar sleutel uit dat bestand, ook later bij het bijwerken, en ze staat niet in de url.
    kloon = thuis / "werkkader"
    config = (kloon / ".git/config").read_text(encoding="utf-8")
    assert "geheim-123" not in config and f"--file={sleutel}" in config
    invoer = "protocol=https\nhost=github.com\n\n"
    uit = subprocess.run(["git", "-C", str(kloon), "credential", "fill"], input=invoer, capture_output=True, text=True,
                         env={**env, "GIT_TERMINAL_PROMPT": "0"}).stdout
    assert "password=geheim-123" in uit
