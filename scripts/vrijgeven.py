"""Kiest welke versie van het werkkader een werkplek krijgt die geen kanarie is, en zet ze op de tak `vrijgegeven`.

Loopt op GitHub (.github/workflows/vrijgeven.yml), in een volledige clone. Elke dag: de nieuwste versie die 7 dagen op
`main` staat, tenzij een issue met het label `probleem` open staat of minder dan 7 dagen geleden dichtging. Met de hand
(workflow_dispatch): meteen de nieuwste `main`, met een reden van de eigenaar in VRIJGEVEN_REDEN. Die reden blijft staan
in een tag `dringend/<datum>-<commit>`. Zo'n vrijgave herhalen (Re-run) kan niet.

De tak gaat alleen vooruit. Exitcode 1: er liep iets mis en er is niets vrijgegeven.
"""
import datetime
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

RIJPTIJD = datetime.timedelta(days=7)
TAK = "vrijgegeven"
LABEL = "probleem"
# Een versie van voor de rijptijd zet een werkplek bij de volgende sessie toch op de nieuwste main.
NODIG = "scripts/vrijgeven.py"


class Fout(Exception):
    pass


def draai(*opdracht):
    uit = subprocess.run(opdracht, capture_output=True, text=True)
    if uit.returncode:
        raise Fout(f"{' '.join(opdracht[:3])} mislukte: {uit.stderr.strip()}")
    return uit.stdout.strip()


def lukt(*opdracht):
    return subprocess.run(opdracht, capture_output=True).returncode == 0


def tijd(tekst):
    return datetime.datetime.fromisoformat(tekst)


def houdt_tegen(repo, nu):
    """De reden waarom nu niets vrijkomt, of None. Elk issue met het label telt, wie het ook opende:
    een label zetten kan alleen wie rechten op het repo heeft."""
    draai("gh", "api", f"repos/{repo}/labels/{LABEL}")  # zonder het label geeft GitHub een lege lijst, geen fout
    paginas = json.loads(draai("gh", "api", "--paginate", "--slurp",
                               f"repos/{repo}/issues?labels={LABEL}&state=all&per_page=100"))
    for issue in [i for pagina in paginas for i in pagina]:
        if "pull_request" in issue:
            continue
        if issue["state"] != "closed":
            return f"issue {issue['number']} met het label {LABEL} staat open"
        if nu - tijd(issue["closed_at"]) < RIJPTIJD:
            return f"issue {issue['number']} met het label {LABEL} ging minder dan 7 dagen geleden dicht"
    return None


def nieuwste_rijpe(nu):
    """Een versie is een commit op de eerste lijn van main; haar tijd is die van de merge, nooit voor haar voorganger."""
    kandidaat, op_main = None, None
    for regel in draai("git", "log", "--first-parent", "--reverse", "--format=%H %cI", "origin/main").splitlines():
        sha, datum = regel.split()
        op_main = max(op_main or tijd(datum), tijd(datum))
        if nu - op_main >= RIJPTIJD and lukt("git", "cat-file", "-e", f"{sha}:{NODIG}"):
            kandidaat = sha
    return kandidaat


def vrijgeven():
    nu = datetime.datetime.now(datetime.timezone.utc)
    repo = os.environ["GITHUB_REPOSITORY"]
    eigenaar = json.loads(draai("gh", "api", f"repos/{repo}"))["owner"]
    refs = []
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch":
        reden = os.environ.get("VRIJGEVEN_REDEN", "").strip()
        if not reden:
            raise Fout("een dringende herstelling vraagt een reden")
        # Een agent werkt met het account van de eigenaar, en zijn hook ziet niet welke Action hij herhaalt (besluit 144).
        if os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
            raise Fout("een dringende vrijgave herhalen kan niet, start ze opnieuw met Run workflow")
        if os.environ.get("GITHUB_TRIGGERING_ACTOR") != eigenaar["login"]:
            raise Fout("alleen de eigenaar slaat de rijptijd over")
        sha = draai("git", "rev-parse", "origin/main")
    else:
        reden = None
        if tegen := houdt_tegen(repo, nu):
            return f"niets vrijgegeven: {tegen}"
        sha = nieuwste_rijpe(nu)
        if not sha:
            return "niets vrijgegeven: nog geen versie is 7 dagen oud"

    if draai("git", "ls-remote", "origin", f"refs/heads/{TAK}"):
        draai("git", "fetch", "origin", f"+refs/heads/{TAK}:refs/remotes/origin/{TAK}")
        if lukt("git", "merge-base", "--is-ancestor", sha, f"origin/{TAK}"):
            return f"niets te doen: {sha[:12]} was al vrijgegeven"
        if not lukt("git", "merge-base", "--is-ancestor", f"origin/{TAK}", sha):
            raise Fout(f"de tak {TAK} staat niet op de lijn van main")
    if reden:
        tag = f"dringend/{nu.astimezone(ZoneInfo('Europe/Brussels')):%Y-%m-%d}-{sha[:12]}"
        draai("git", "-c", "user.name=vrijgeven", "-c", "user.email=vrijgeven@users.noreply.github.com",
              "tag", "-f", "-a", "--cleanup=verbatim", tag, "-m", reden, sha)  # anders schrapt git elke regel met #
        refs = [f"refs/tags/{tag}"]
    # Zonder force: GitHub weigert als de tak intussen verder staat. De tag en de tak komen er samen of niet.
    draai("git", "push", "--atomic", "origin", f"{sha}:refs/heads/{TAK}", *refs)
    return f"vrijgegeven: {sha[:12]}"


if __name__ == "__main__":
    try:
        print(vrijgeven())
    except (Fout, OSError, ValueError, KeyError, TypeError, AttributeError) as fout:
        sys.exit(f"vrijgeven mislukt, er is niets vrijgegeven: {type(fout).__name__}: {fout}")
