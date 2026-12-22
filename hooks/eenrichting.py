"""PreToolUse-hook van de plugin werkkader: weigert wat niet terug te draaien is. De eigenaar voert dat zelf uit.

De agent geeft de aanroep als JSON op stdin. Op stdout staat niets (laat door: de gewone permissies gelden) of
permissionDecision "deny" met de reden. Bij twijfel weigert de hook.

Grens: de hook leest de tekst van de opdracht. Een opdracht die zich verstopt (base64, een script dat een pad
samenstelt) komt erdoor. Hij vangt een vergissing, geen kwade wil.

Wat maar in één project geldt (welke push mag, een eigen proxy), staat in een eigen hook van dat project. De
strengste beslissing telt. Zo'n hook mag zonder_tekst_heredoc, voert_uit en
bestanden_met_tekst gebruiken; een test houdt ze vast.
Een les over de hook staat als comment bij de regel die eruit kwam.

Wie hem wijzigt: een hook in een project draait live uit de worktree van de sessie. Een fout erin weigert elke
opdracht in de shell. Wijzig in kleine stappen, en herstel een fout met de editor van de agent. Een vals positief
los je hier op, met een test erbij, nooit met een omweg.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# De tools die een opdracht in de shell uitvoeren, telkens in het veld "command". Zet een nieuwe ook in de matcher van
# hooks.json. Code Mode (REPL) hoort er niet bij: de tools die zijn code aanroept, komen elk apart langs de hook.
SHELL_TOOLS = ("Bash", "Monitor", "PowerShell")

# (patroon, reden). Gezocht in de hele opdracht, hoofdletters tellen niet.
WEIGER_BASH: tuple[tuple[str, str], ...] = (
    (r"\bgh\s+issue\s+(delete|transfer)\b", "een issue verwijderen of verhuizen"),
    (r"\bgh\s+repo\s+(delete|archive|unarchive|rename)\b", "de repo verwijderen, archiveren of hernoemen"),
    (r"--visibility\b", "de zichtbaarheid van de repo wijzigen"),
    (r"\bgh\s+release\s+(?!(list|view|download)\b)", "een release maken of wijzigen (publiceren)"),
    (r"\bgh\s+(secret|variable)\s+(?!list\b)", "een secret of variabele zetten of wissen"),
    (r"\bgh\s+pr\s+merge\b", "een pull request mergen"),
    (r"\bgh\s+pr\s+close\b[^|;&\n]*\s(-d|--delete-branch)\b", "een tak op GitHub wissen"),
    (r"\bgh\s+gist\s+(?!(list|view)\b)", "een gist publiceren of wissen"),
    (r"\bgh\s+auth\s+(token\b|refresh\b|logout\b|login\b|status\b[^|;&\n]*\s(-t|--show-token)\b)",
     "het token van GitHub tonen of wijzigen"),
    (r"\bgh\s+(label|project|run|cache|ssh-key|gpg-key|ruleset|workflow)\s+(delete|remove|disable)\b",
     "iets op GitHub verwijderen"),
    (r"\bgh\s+api\b[\s\S]*(-X|--method)\s*=?\s*['\"]?(DELETE|PUT|PATCH)\b", "gh api met DELETE, PUT of PATCH"),
    (r"\bgh\s+api\s+graphql\b[\s\S]*\bmutation\b[\s\S]*\b(delete|archive|transfer|merge)\w+",
     "iets op GitHub verwijderen, archiveren, verhuizen of mergen"),
    (r"\bgit\b[^|;&]*\bpush\b[^|;&]*(\s(-[nquv46]*[fd][nquvfd46]*|--force\S*|--delete|--mirror|--all|--tags|--prune)\b"
     r"|\s['\"]?[:+]\S)",
     "git push die geschiedenis overschrijft of een tak wist"),
)

# Een regel met alleen een ontvanger van tekst, een heredoc met de begrenzer tussen aanhalingstekens en hoogstens
# een omleiding naar een bestand (cat > bestand <<'EOF'). Dan voert de shell niets uit in de tekst: geen $(...),
# geen pipe, niets erna. Ontvangers: cat, tee naar een bestand, en een script oordeel.sh dat het oordeel van een
# verifier op stdin leest. Les: zonder deze uitzondering kan een comment of een test een push niet eens noemen.
BESTAND = r"""[^\s;&|<>'"]+"""
TEKST_HEREDOC = re.compile(rf"""^\s*(?:cat(?:\s+>>?\s*(?P<doel1>{BESTAND}))?|tee\s+(?P<doel2>{BESTAND})"""
                           rf"""|(?:[\w./-]*/)?oordeel\.sh\s+\d+\s+\w+(?:\s+--droog)?)"""
                           rf"""\s+<<-?\s*(?P<aanhaling>['"])(?P<einde>\w+)(?P=aanhaling)"""
                           rf"""(?:\s+>>?\s*(?P<doel3>{BESTAND}))?\s*$""")
# Wordt de tekst toch uitgevoerd (een interpreter na de heredoc, of het geschreven bestand als opdracht), dan
# blijft hij staan. "naam.sh" is zelf geen sh: ervoor staat een punt.
UITVOERDER = re.compile(r"(?<![\w./-])(?:bash|sh|zsh|dash|ksh|fish|python[\d.]*|perl|ruby|node|deno|eval|source"
                        r"|exec|xargs|uv|env|sudo|timeout|nohup|setsid)(?![\w.-])|(?:^|[;&|(])\s*\.\s+\S", re.MULTILINE)

# Ook (rm ...), /bin/rm, $(rm ...) en 'rm ...' na bash -c. Niet --rm en niet x.rm.
RM = re.compile(r"(?<![\w.-])rm\s+([^;&|]*)")

# Dezelfde opdracht, anders geschreven: over meer regels, of met de vlag voor de repo voor het subcommando
# (gh issue -R a/b delete 1). Les: een keuring vond dat zulke gewone vormen doorgingen.
VERVOLG = re.compile(r"\\\n\s*")
GH_REPO_VLAG = re.compile(r"\s(?:-R|--repo)(?:\s+|=)?\S+")

# Een agent schrijft met het account van de eigenaar. Zonder het merkteken (GLOSSARY.md) telt een comment als een
# opdracht van de eigenaar. Een cursieve regel met "door Claude" volstaat.
MERKTEKEN = re.compile(r"^[ \t]*(>[ \t]*)?\*[^*\n]*\bdoor Claude\b[^*\n]*\*[ \t\"'`)]*$", re.IGNORECASE | re.MULTILINE)
GH_COMMENT = re.compile(
    r"\bgh\s+(issue|pr)\s+(comment\b|(close|reopen)\b[^|;&\n]*\s(-c|--comment)\b|review\b[^|;&\n]*\s(-b|-F|--body))"
    r"|\bgh\s+api\b(?=[\s\S]*/(comments|reviews|replies)\b)"
    r"(?=[\s\S]*\s((-f|-F|--field|--raw-field)[\s=]*['\"]?body=|--input\b))"
    r"|\bgh\s+api\s+graphql\b[\s\S]*\b(addComment|addPullRequestReview|addDiscussionComment)",
    re.IGNORECASE)
# Bestanden die gh als tekst meestuurt: --body-file, -F, --input, veld=@bestand. -F met veld=waarde is geen bestand.
# Zonder aanhalingstekens stopt het pad bij een teken van de shell. Ertussen hoort dat teken bij het pad: anders leest
# de hook een ander bestand dan gh verstuurt.
GH_BESTAND = re.compile(
    r"""(?:--body-file(?:=|\s+)|--input(?:=|\s+)|\s-F\s+)(?:'([^'=]+)'|"([^"=]+)"|([^\s'"=;&|<>)]+)(?=[\s'";&|<>)]|$))"""
    r"""|'[^\s'"=]*=@([^']+)'|"[^\s'"=]*=@([^"]+)"|=@(?:'([^']+)'|"([^"]+)"|([^\s'";&|<>)]+))""")

# De verifier oordeelt en wijzigt niets. Dit telt voor een agent met de naam "verifier", ook uit een plugin
# ("werkkader:verifier"). Les: lezen moet hij wel kunnen, dus geen git merge-base, git tag --list of gh pr view.
VERIFIER = re.compile(r"(^|:)verifier$")
VERIFIER_SCHRIJFT = re.compile(
    r"\bgit\s+(?:-[cC]\s+\S+\s+|--\S+\s+)*(?:"
    r"(?:commit|push|pull|merge(?!-base\b)|rebase|reset|checkout|switch|add|rm|mv|restore|cherry-pick|revert|am"
    r"|update-ref|gc|prune|filter-branch)\b(?!-)"
    r"|tag\b(?!\s*(?:$|[|;&)\n])|\s+(?:-l|--list|-n\d*|--contains|--points-at|--merged)\b)"
    r"|stash\b(?![ \t]+(?:list|show)\b)|worktree[ \t]+(?!list\b)\w|clean\b(?![ \t]+(?:-n\b|--dry-run\b))"
    r"|apply\b(?![ \t]+--(?:check|stat|numstat|summary)\b)|remote[ \t]+(?!-|show\b|get-url\b)\w"
    r"|branch\b(?:[^|;&\n]*\s(?:-[dmcfu]|--(?:delete|move|copy|force|set-upstream-to|unset-upstream|edit-description))\b"
    r"|[ \t]+['\"$\w])"
    r"|config\b[^|;&\n]*\s--(?:add|unset|unset-all|replace-all|remove-section|rename-section|edit)\b"
    r"|config[ \t]+(?!get\b|list\b)(?:--(?:global|local|system|worktree)[ \t]+)?\w[\w.-]*[ \t]+[^\s|;&)<>\d-])"
    r"|\bgh\s+project\s+\S+"
    r"|\bgh\s+issue\s+(?!(list|view|status)\b)\w|\bgh\s+pr\s+(?!(list|view|diff|checks|status)\b)\S+"
    r"|\bgh\s+(label|run|workflow|cache|repo)\s+(?!(list|view|watch|download|clone)\b)\w"
    r"|\bgh\s+api\b[^|;&\n]*\s(-X|--method)[\s=]*['\"]?POST\b"
    r"|\bgh\s+api\b(?!\s+graphql\b)(?![^|;&\n]*\s(-X|--method)[\s=]*['\"]?GET\b)[^|;&\n]*\s(-f|--field|--raw-field|--input)\b"
    r"|\bgh\s+api\s+graphql\b[\s\S]*\bmutation\b"
    r"|\bsed\s+(-\w*i|--in-place)|\btee\b",
    re.IGNORECASE,
)

# Koppelingen (MCP): verwijderen mag nergens. Naar diensten buiten het project mag alleen lezen.
# Een naam met een streepje telt niet als lezen: het leeswoord vooraan zegt dan niet alles. Bij twijfel weigeren.
WEIGER_MCP_NAAM = re.compile(r"__(delete\w*|archive_session)$")
EXTERN = re.compile(r"^mcp__claude_ai_(Gmail|Google_Calendar|n8n|Canva)__")
LEZEN = re.compile(r"__(get|list|search|read|fetch|find|query)\w*$")


def voert_uit(zonder: str, doelen: list[str]) -> bool:
    """Voert de opdracht zonder de tekst toch iets uit: een interpreter, of een bestand waar de tekst in ging?"""
    if UITVOERDER.search(zonder):
        return True
    namen = (re.escape(doel.removeprefix("./")) for doel in doelen)
    return any(re.search(rf"(?:^|[;&|(])\s*(?:\./)?{naam}(?:\s|$|[;&|)])", zonder, re.MULTILINE) for naam in namen)


def zonder_tekst_heredoc(opdracht: str) -> str:
    """Haalt de tekst van een heredoc voor een ontvanger weg: data, geen opdracht.
    Alleen bij een regel die TEKST_HEREDOC helemaal past; al de rest blijft staan. Wordt de tekst
    daarna toch uitgevoerd, of sluit de heredoc niet: bij twijfel de hele opdracht ongewijzigd."""
    uit, einde, doelen = [], None, []
    for regel in opdracht.split("\n"):
        if einde is not None:
            if regel.strip() == einde:
                einde = None
            continue
        uit.append(regel)
        m = TEKST_HEREDOC.match(regel)
        if m:
            einde = m["einde"]
            doelen += [d for d in (m["doel1"], m["doel2"], m["doel3"]) if d]
    zonder = "\n".join(uit)
    return opdracht if einde is not None or voert_uit(zonder, doelen) else zonder


def _vormen(opdracht: str) -> str:
    """De opdracht zoals ze er staat, en nog eens op één regel zonder de vlag voor de repo. Een regel zoekt in
    beide: zo komt er nooit iets door dat zonder deze stap geweigerd werd."""
    een_regel = VERVOLG.sub(" ", opdracht)
    return "\n;\n".join(dict.fromkeys((opdracht, een_regel, GH_REPO_VLAG.sub("", een_regel))))


def _rm_buiten(opdracht: str, sessie: str) -> bool:
    """Een pad buiten de map van de sessie of /tmp: niet terug te halen. Zonder bekende map mag alleen /tmp."""
    mag = ("/tmp/",) + ((sessie.rstrip("/") + "/",) if sessie.rstrip("/") else ())
    for m in RM.finditer(opdracht):
        for pad in m.group(1).split():
            pad = pad.strip("'\"()`")
            if pad.startswith("-") or pad in (">", "2>", "/dev/null"):
                continue
            if pad.startswith(("~", "$HOME", "${HOME}")) or ".." in pad:
                return True
            if pad.startswith("/") and not pad.startswith(mag):
                return True
    return False


def bestanden_met_tekst(opdracht: str, sessie: str) -> list[Path]:
    """De bestanden die gh als tekst meestuurt. Een hook leest ze voor de opdracht loopt: een bestand dat dezelfde
    opdracht nog moet schrijven, bestaat dan nog niet. Schrijf het in een aparte opdracht."""
    return [Path(sessie or ".", m.group(m.lastindex)) for m in GH_BESTAND.finditer(opdracht)]


def _zonder_merkteken(opdracht: str, sessie: str) -> bool:
    """Staat het merkteken niet in de opdracht en niet in een bestand dat gh meestuurt? Onleesbaar: zonder."""
    if MERKTEKEN.search(opdracht):
        return False
    for pad in bestanden_met_tekst(opdracht, sessie):
        try:
            if MERKTEKEN.search(pad.read_text(encoding="utf-8", errors="replace")):
                return False
        except OSError:
            pass
    return True


def beslis_koppeling(tool: str) -> str:
    if WEIGER_MCP_NAAM.search(tool):
        return "niet terug te draaien: verwijderen of archiveren"
    if EXTERN.search(tool) and not LEZEN.search(tool):
        return "niet terug te draaien: versturen of wijzigen buiten dit project"
    return ""


def beslis_bash(opdracht: str, sessie: str, agent: str) -> str:
    # Tekst in een heredoc telt niet voor de vaste weigeringen. Voor rm wel: tekst die rm noemt is zeldzaam.
    zonder_tekst = _vormen(zonder_tekst_heredoc(opdracht))
    for patroon, reden in WEIGER_BASH:
        if re.search(patroon, zonder_tekst, re.IGNORECASE):
            return f"niet terug te draaien: {reden}"
    if _rm_buiten(opdracht, sessie):
        return "niet terug te draaien: rm buiten de map van de sessie of /tmp"
    # Een comment in de tekst van een heredoc is geen opdracht; het merkteken mag wel in een heredoc staan.
    if GH_COMMENT.search(zonder_tekst) and _zonder_merkteken(opdracht, sessie):
        return ("comment zonder het merkteken: zet onderaan de regel '> *Door Claude, in een sessie.*', anders telt ze "
                "als comment van de eigenaar")
    if VERIFIER.search(agent) and VERIFIER_SCHRIJFT.search(zonder_tekst):
        return "de verifier wijzigt niets: hij leest, draait tests en geeft zijn oordeel"
    return ""


def beslis(data: dict) -> str:
    """De reden om te weigeren, of leeg."""
    tool = data.get("tool_name") or ""
    if tool in SHELL_TOOLS:
        # Monitor op een WebSocket heeft geen opdracht.
        opdracht = (data.get("tool_input") or {}).get("command", "")
        if not isinstance(opdracht, str):
            return "onleesbare opdracht"
        return beslis_bash(opdracht, data.get("cwd") or "", data.get("agent_type") or "")
    if tool.startswith("mcp__"):
        return beslis_koppeling(tool)
    return ""


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
        if not isinstance(data, dict):
            raise ValueError("geen object")
    except ValueError:
        print("eenrichting: onleesbare invoer, opdracht geweigerd", file=sys.stderr)
        return 2
    reden = beslis(data)
    if reden:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"eenrichting (werkkader): {reden}. Bereid voor en toon het bewijs; de eigenaar "
                                        "voert uit. Omzeil dit nooit.",
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
