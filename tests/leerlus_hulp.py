"""Hulp voor test_oogst.py en test_maandronde.py: een nep-GitHub (gh) en een echt git-repo als werkkader."""
import json
import os
import pathlib
import subprocess
import sys

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
LES = "- **{titel}** Uitleg. Bron: {bron}, 2026-11. Laatst bevestigd: {datum}."
OUDE_SHA = "a" * 40
CATALOGUS = """{
  "name": "werkkader",
  "plugins": [
    { "name": "werkkader", "source": "./" },
    {
      "name": "mattpocock-skills",
      "source": { "source": "url", "url": "https://github.com/voorbeeld/basis.git", "sha": "%s" },
      "description": "De basis, vastgezet op v1.3.2 (2026-10-29)"
    }
  ]
}
""" % OUDE_SHA

# Antwoordt per opdracht uit $NEP_GH/<naam>.json. Een ander gh-commando faalt.
NEP_GH = """#!{python}
import os, pathlib, sys
a = sys.argv[1:]
if a[:2] == ["repo", "view"]:
    naam = "repo"
elif a[:2] == ["issue", "list"]:
    assert a[a.index("--label") + 1] == "les" and a[a.index("--state") + 1] == "open"
    naam = "issues-" + a[a.index("--repo") + 1].replace("/", "-")
elif a[0] == "api":
    naam = "api-" + a[1].split("?")[0].split("/", 3)[3].replace("/", "-")
else:
    sys.exit("onbekend: " + " ".join(a))
pad = pathlib.Path(os.environ["NEP_GH"]) / (naam + ".json")
if not pad.exists():
    sys.exit("geen antwoord voor " + naam)
print(pad.read_text(encoding="utf-8"))
"""


class Opstelling:
    def __init__(self, map_):
        self.map = map_
        for naam in ("bin", "gh", "thuis", "woorden", "project"):
            (map_ / naam).mkdir()
        gh = map_ / "bin" / "gh"
        gh.write_text(NEP_GH.format(python=sys.executable), encoding="utf-8")
        gh.chmod(0o755)
        (map_ / "woorden" / "alle").write_text("Zilverberg\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "WERK", "GH_"))} | {
            "PATH": f"{map_ / 'bin'}:{os.environ['PATH']}", "HOME": str(map_ / "thuis"), "NEP_GH": str(map_ / "gh"),
            "WERKKADER_WOORDEN": str(map_ / "woorden"), "GIT_CONFIG_GLOBAL": str(map_ / "thuis" / ".gitconfig"),
            "WERKKADER_KLANTPROJECTEN": str(map_ / "klantprojecten"),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.git(map_, "init", "-q", "--bare", "-b", "main", "remote.git")
        self.git(map_, "clone", "-q", "remote.git", "werkkader")
        self.clone = map_ / "werkkader"
        self.git(self.clone, "symbolic-ref", "HEAD", "refs/heads/main")
        self.git(self.map / "project", "init", "-q", "-b", "main")
        self.zet("best-practices/scripts.md", "# Scripts\n\n" + LES.format(
            titel="Lees elke vorm.", bron="het huis", datum="2026-12-22") + "\n")
        self.zet("skills/voorbeeld/SKILL.md", "---\nname: voorbeeld\ndescription: x\n---\n\nStart een aparte sessie.\n")
        self.zet(".claude-plugin/marketplace.json", CATALOGUS)
        self.op_main()

    def git(self, map_, *opdracht):
        return subprocess.run(["git", "-C", str(map_), *opdracht], capture_output=True, text=True, env=self.env,
                              check=True).stdout.strip()

    def zet(self, pad, tekst):
        doel = self.clone / pad
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_text(tekst, encoding="utf-8")

    def op_main(self):
        self.git(self.clone, "add", "-A")
        self.git(self.clone, "commit", "-q", "-m", "stand")
        self.git(self.clone, "push", "-q", "origin", "main")
        self.main = self.git(self.clone, "rev-parse", "main")

    def gh(self, naam, data):
        (self.map / "gh" / f"{naam}.json").write_text(json.dumps(data), encoding="utf-8")

    def issues(self, repo, *issues):
        self.gh("issues-" + repo.replace("/", "-"), [
            {"number": nr, "title": titel, "body": "tekst", "createdAt": tijd, "author": {"login": auteur}}
            for nr, titel, tijd, auteur in issues])

    def draai(self, script, *args, oordelen=None):
        if oordelen is not None:
            pad = self.map / "oordelen.json"
            pad.write_text(json.dumps(oordelen), encoding="utf-8")
            args += ("--oordelen", str(pad), "--tekst", str(self.map / "voorstel.md"))
        return subprocess.run([sys.executable, str(WERKKADER / "scripts" / script), *args,
                               "--werkkader", str(self.clone)], capture_output=True, text=True, env=self.env)

    def tekst(self):
        return (self.map / "voorstel.md").read_text(encoding="utf-8")

    def takken(self):
        uit = self.git(self.map / "remote.git", "for-each-ref", "--format=%(refname:short)", "refs/heads")
        return sorted(uit.splitlines())

    def lees(self, tak, pad):
        return self.git(self.map / "remote.git", "show", f"{tak}:{pad}")

    def main_ongemoeid(self):
        return self.git(self.map / "remote.git", "rev-parse", "main") == self.main


def oordeel(id_, **anders):
    return {"id": id_, "elders": True, "ervaring": True, "werkwijze": True, "reden": "", "onderwerp": "scripts",
            "titel": "Meet eerst.", "les": "Dan pas wijzigen.", **anders}
