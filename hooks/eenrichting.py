"""PreToolUse-hook van de plugin werkkader: weigert wat niet terug te draaien is. De eigenaar voert dat zelf uit.

De agent geeft de aanroep als JSON op stdin. Op stdout staat niets (laat door: de gewone permissies gelden) of
permissionDecision "deny" met de reden. Bij twijfel weigert de hook. Hij houdt ook het slot op
production en op de rijptijd dicht.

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
import posixpath
import re
import sys
import time
from pathlib import Path

# De tools die een opdracht in de shell uitvoeren, telkens in het veld "command". Zet een nieuwe ook in de matcher van
# hooks.json. Code Mode (REPL) hoort er niet bij: de tools die zijn code aanroept, komen elk apart langs de hook.
SHELL_TOOLS = ("Bash", "Monitor", "PowerShell")

# (patroon, reden). Gezocht in de hele opdracht, hoofdletters tellen niet.
WEIGER_BASH: tuple[tuple[str, str], ...] = (
    (r"\bgh\s+issue\s+(delete|transfer)\b", "een issue verwijderen of verhuizen"),
    (r"\bgh\s+repo\s+(delete|archive|unarchive|rename)\b", "de repo verwijderen, archiveren of hernoemen"),
    (r"--visibility\b|\bgh\s+repo\s+create\b[^|;&\n]*\s--public\b", "de zichtbaarheid van de repo wijzigen"),
    (r"\bgh\s+release\s+(?!(list|view|download)\b)", "een release maken of wijzigen (publiceren)"),
    (r"\bgh\s+(secret|variable)\s+(?!list\b)", "een secret of variabele zetten of wissen"),
    (r"\bgh\s+pr\s+merge\b", "een pull request mergen"),
    (r"\bgh\s+pr\s+close\b[^|;&\n]*\s(-c*d[cd]*|--delete-branch)\b", "een tak op GitHub wissen"),
    (r"\bgh\s+gist\s+(?!(list|view)\b)", "een gist publiceren of wissen"),
    (r"\bgh\s+auth\s+(token\b|refresh\b|logout\b|login\b|status\b[^|;&\n]*\s(-t|--show-token)\b)",
     "het token van GitHub tonen of wijzigen"),
    (r"\bgh\s+(label|project|run|cache|ssh-key|gpg-key|ruleset|workflow)\s+(\S+-)?(delete|remove|disable)\b"
     r"|\bgh\s+(codespace|repo\s+deploy-key|repo\s+autolink)\s+delete\b",
     "iets op GitHub verwijderen"),
    (r"\bgh\s+api\b.*(-X|--method)\s*=?\s*['\"]?(DELETE|PUT|PATCH)\b", "gh api met DELETE, PUT of PATCH"),
    (r"\bgit\b[^|;&\n]*\bpush\b[^|;&\n]*(\s(-[nquv46]*[fd][nquvfd46]*|--force\S*|--delete|--mirror|--all|--tags|--prune)\b"
     r"|\s['\"]?[:+]\S)",
     "git push die geschiedenis overschrijft of een tak wist"),
)

# Het slot op production, de tak van de echte site: alleen de eigenaar zet er iets op, met een merge op GitHub. Zonder
# uitschakelaar, in elk project. Een PR ernaartoe maken mag, en de tak een eerste keer maken op GitHub ook: dat kan een
# bestaande tak niet verzetten. Een push die de tak niet noemt (git push op production zelf), ziet alleen
# hooks/pre-push. Daarom mag geen push die git-hook overslaan.
SLOT = "het slot op production, want alleen de eigenaar zet daar iets op"
# Eén waarde achter een optie, met of zonder aanhalingstekens, of $(...) met spaties erin (git -C $(git rev-parse
# --show-toplevel) push). De vormen overlappen niet: anders wordt zoeken traag.
WAARDE = (r"""(?:'[^'\n]*'|"[^"\n]*"|`[^`\n]*`|\$\((?:[^()\n]|\([^()\n]*\))*\)|\$(?!\()|\\(?:[^\n'"]|(?=['"]))|[^\s'"`;&|$\\])+""")
MET_WAARDE = r"(?:-[cC]|--(?:git-dir|work-tree|namespace|config-env))\s"
GIT = rf"""\bgit(?P<opties>(?:\s+(?:{MET_WAARDE}+{WAARDE}|(?!{MET_WAARDE})-{WAARDE}))*)"""
GIT_PUSH = re.compile(GIT + r"""\s+push(?=[\s'"`)]|$)(?P<args>(?:[^|;&\n]|(?<=>)&|&(?=>))*)""", re.IGNORECASE)
NAAR_PRODUCTION = re.compile(r"""[\s:'"+](?:refs/)?(?:heads/)?production(?=$|[\s'"`)<>])""", re.IGNORECASE)
ZONDER_GIT_HOOKS = re.compile(r"\bcore\.hookspath\b", re.IGNORECASE)
# De git-hooks uitzetten blijft gelden voor elke push erna: de instelling wissen, leeg, /dev/null, .git/hooks of een map
# in het project zelf (.husky). Lezen mag. Een volledig pad of een variabele mag ook: zo zet een werkplek ze op het
# werkkader, en een proef op een wegwerprepo. Les: een strengere regel weigerde zes echte proeven uit eerdere sessies.
GIT_CONFIG = re.compile(GIT + r"\s+config(?P<args>\s[^|;&\n]*)", re.IGNORECASE)
HOOKS_PATH = re.compile(r"\bcore\.hookspath\b['\"]?(?P<rest>.*)", re.IGNORECASE)
CONFIG_WIST = re.compile(r"\s(?:--)?unset(?:-all)?(?=\s|$)", re.IGNORECASE)
CONFIG_WIST_CORE = re.compile(r"\s(?:--)?remove-section\s+['\"]?core\b(?!\.)", re.IGNORECASE)
NO_VERIFY = re.compile(r"\s['\"]?--no-veri\w*", re.IGNORECASE)
GH_PRODUCTION = re.compile(r"\bgh\s+(?:repo\s+sync\b[^|;&\n]*\s(?:-b|--branch)|workflow\s+run\b[^|;&\n]*\s(?:-r|--ref))"
                           r"[=\s]*['\"]?(?:refs/heads/)?production(?![\w./-])", re.IGNORECASE)

# Het slot op de rijptijd (besluit 144): alleen de eigenaar geeft een versie van het werkkader dringend vrij. De Action
# Vrijgeven starten, of haar tak zelf zetten of maken. Een herhaling (gh run rerun <nummer>) noemt de Action niet:
# scripts/vrijgeven.py weigert die zelf. Het getal is het nummer van de Action op GitHub.
SLOT_RIJPTIJD = "een versie dringend vrijgeven, want alleen de eigenaar slaat de rijptijd over"
ACTION_VRIJGEVEN = r"(?:vrijgeven(?:\.ya?ml)?|465122143)"
NAAR_VRIJGEGEVEN = re.compile(r"""[\s:'"+](?:refs/)?(?:heads/)?vrijgegeven(?=$|[\s'"`)<>])""", re.IGNORECASE)
# De Action is het eerste woord dat geen vlag of waarde van een vlag is: een andere Action mag "vrijgeven" als reden hebben.
GH_VRIJGEVEN = re.compile(rf"""\bgh\s+workflow\s+run(?:\s+-{WAARDE}(?:\s+(?!-){WAARDE})?)*\s+['"]?(?:[\w./-]*/)?"""
                          rf"""{ACTION_VRIJGEVEN}(?=$|[\s'"`);|&<>])"""
                          r"""|\bgh\s+repo\s+sync\b[^|;&\n]*\s(?:-b|--branch)[=\s]*['"]?vrijgegeven(?![\w./-])""", re.IGNORECASE)
API_VRIJGEVEN = re.compile(rf"/workflows/{ACTION_VRIJGEVEN}/dispatches\b"
                           r"|\bcreateRef\b.*refs/heads/vrijgegeven(?![\w./-])", re.IGNORECASE | re.DOTALL)
API_REFS = re.compile(r"/git/refs\b", re.IGNORECASE)
# (pad, veld met de tak): zet of maakt de tak via de API. Het veld mag voor of achter het pad staan.
API_NAAR_VRIJGEGEVEN = (
    (re.compile(r"/merge-upstream\b", re.IGNORECASE),
     re.compile(r"\bbranch=['\"]?vrijgegeven(?![\w./-])", re.IGNORECASE)),
    (API_REFS,
     re.compile(r"\bref=['\"]?refs/heads/vrijgegeven(?![\w./-])", re.IGNORECASE)),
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

RM = re.compile(r"(?:^|[;&|]\s*|\s)rm[ \t]+([^;&|\n]*)")
# Het begin van een opdracht: ook in (...), $(...), na then of sudo, en in de tekst van bash -c, eval en trap. Een rm
# elders in de regel (git rm, een commit over rm) is geen opdracht.
BEGIN = (r"(?:(?:^|[;&|\n])[ \t]*[({]?|\$\(|\b(?:then|do|else|sudo|exec|command|time|nohup|env)[ \t]"
         r"|(?:\s-\w*c|\beval|\btrap)[ \t]+(?P<aanhaling>['\"]))[ \t]*(?:\w+=\S*[ \t]+)*")
RM_OPDRACHT = re.compile(BEGIN + r"(?:\\|/(?:[\w.-]+/)*)?rm[ \t]+(?P<rest>[^;&|\n]*)")
CD = re.compile(BEGIN + r"(?:cd|pushd)(?![\w.-])(?P<rest>[^;&|\n)]*)")

# Dezelfde opdracht, anders geschreven: over meer regels, of met de vlag voor de repo voor het subcommando
# (gh issue -R a/b delete 1). Les: een keuring vond dat zulke gewone vormen doorgingen.
VERVOLG = re.compile(r"\\\n\s*")
GH_REPO_VLAG = re.compile(r"\s(?:-R|--repo)(?:\s+|=)?\S+")

# Een agent schrijft met het account van de eigenaar. Zonder het merkteken (GLOSSARY.md) telt een comment als een
# opdracht van de eigenaar. Een cursieve regel met "door Claude" volstaat.
MERKTEKEN = re.compile(r"^[ \t]*(>[ \t]*)?\*[^*\n]*\bdoor Claude\b[^*\n]*\*[ \t\"'`)]*$", re.IGNORECASE | re.MULTILINE)
GH_COMMENT = re.compile(
    r"\bgh\s+(issue|pr)\s+(comment\b|(close|reopen)\b[^|;&\n]*\s(-d*c[cd]*|--comment)\b|review\b[^|;&\n]*\s(-b|-F|--body))",
    re.IGNORECASE)
# Eén aanroep van gh api, met zijn argumenten: tot het einde van de opdracht. Tekst tussen aanhalingstekens mag over
# meer regels gaan.
GH_API = re.compile(r"""\bgh\s+api\b((?:'[^']*'|"(?:\\.|[^"\\])*"|[^'"\n;|&]|['"])*)""", re.IGNORECASE | re.DOTALL)
API_METHODE = re.compile(r"(?:-X|--method)[\s=]*['\"]?(\w+)", re.IGNORECASE)
API_VELD = re.compile(r"\s['\"]?(?:-f|--field|--raw-field|--input)", re.IGNORECASE)
# Een veld met zijn waarde. Een pad in die waarde, zoals in de tekst van een issue, is niet het pad van de aanroep. Een
# aanhalingsteken met een \ ervoor (in bash -c "...") blijft staan: daar is niet zeker waar de waarde eindigt.
API_VELDWAARDE = re.compile(r"""\s(?:-f|--field|--raw-field)[\s=]*(?:'[^']*'|"(?:\\.|[^"\\])*"|[^\s'"\\])*""", re.IGNORECASE | re.DOTALL)
# Een tak maken met de velden in een bestand: de hook ziet niet welke tak. De eigenaar aanvaardt dat dit ook een gewone
# tak treft (issue 50).
API_INPUT = re.compile(r"\s['\"]?--input\b", re.IGNORECASE)
API_COMMENT = re.compile(r"\s['\"]?[^\s'\"=]+/(?:comments|reviews|replies)\b", re.IGNORECASE)
API_TEKST = re.compile(r"\s(?:(?:-f|--field|--raw-field)[\s=]*['\"]?body=|--input\b)", re.IGNORECASE)
API_MUTATIE = re.compile(r"\bmutation\b", re.IGNORECASE)
API_WEG = re.compile(r"\b(?:delete|archive|transfer|merge)\w+", re.IGNORECASE)
# Zet een tak op een andere commit, of laat GitHub later mergen. Welke tak het is, staat er vaak niet leesbaar in.
API_TAK = re.compile(r"\b(?:updateRefs?|createCommitOnBranch|enablePullRequestAutoMerge|enqueuePullRequest)\b", re.IGNORECASE)
API_MERGES = re.compile(r"\s['\"]?[^\s'\"=]+/merges\b", re.IGNORECASE)
# Werkt een tak bij, of start een workflow op een tak. De tak staat voor of achter het pad, of in een bestand.
API_OP_TAK = re.compile(r"/(?:merge-upstream|dispatches)\b", re.IGNORECASE)
API_PRODUCTION = re.compile(r"\b(?:branch|ref)=['\"]?(?:refs/heads/)?production(?![\w./-])|\s--input\b", re.IGNORECASE)
API_MUTATIE_COMMENT = re.compile(r"\b(?:addComment|addPullRequestReview|addDiscussionComment)", re.IGNORECASE)
# Bestanden die gh als tekst meestuurt: --body-file, -F, --input, veld=@bestand. -F met veld=waarde is geen bestand.
# Zonder aanhalingstekens stopt het pad bij een teken van de shell. Ertussen hoort dat teken bij het pad: anders leest
# de hook een ander bestand dan gh verstuurt.
GH_BESTAND = re.compile(
    r"""(?:--body-file(?:=|\s+)|--input(?:=|\s+)|\s-F\s*)(?:'([^'=]+)'|"([^"=]+)"|([^\s'"=;&|<>)]+)(?=[\s'";&|<>)]|$))"""
    r"""|'[^\s'"=]*=@([^']+)'|"[^\s'"=]*=@([^"]+)"|=@(?:'([^']+)'|"([^"]+)"|([^\s'";&|<>)]+))""")

# De verifier oordeelt en wijzigt niets. Dit telt voor een agent met de naam "verifier", ook uit een plugin
# ("werkkader:verifier"). Les: lezen moet hij wel kunnen, dus geen git merge-base, git tag --list of gh pr view.
VERIFIER = re.compile(r"(^|:)verifier$")
VERIFIER_SCHRIJFT = re.compile(
    r"\bgit\s+(?:-[cC]\s+\S+\s+|--\S+\s+)*(?:"
    r"(?:commit|push|pull|merge(?!-base\b)|rebase|reset|checkout|switch|add|rm|mv|restore|cherry-pick|revert|am"
    r"|update-ref|gc|prune|filter-branch)\b"
    r"|tag\b(?!\s*(?:$|[|;&)\n])|\s+(?:-l|--list|-n\d*|--contains|--points-at|--merged)\b)"
    r"|stash\b(?![ \t]+(?:list|show)\b)|worktree[ \t]+(?!list\b)\w|clean\b(?![^|;&\n]*\s(?:-[dfqx]*n|--dry-run\b))"
    r"|apply\b(?![ \t]+--(?:check|stat|numstat|summary)\b)|remote[ \t]+(?!-|show\b|get-url\b)\w"
    r"|branch\b(?:[^|;&\n]*\s(?:-[arqv]*[dmcfu][a-z]*|--(?:delete|move|copy|force|set-upstream-to|unset-upstream|edit-description))\b"
    r"|[ \t]+(?!\d*[<>])['\"$\w])"
    r"|config\b[^|;&\n]*\s--(?:add|unset|unset-all|replace-all|remove-section|rename-section|edit)\b"
    r"|config[ \t]+(?!get\b|list\b)(?:--(?:global|local|system|worktree)[ \t]+)?\w[\w.-]*[ \t]+[^\s|;&)<>\d-])"
    r"|\bgh\s+project\s+\S+"
    r"|\bgh\s+issue\s+(?!(list|view|status)\b)\w|\bgh\s+pr\s+(?!(list|view|diff|checks|status)\b)\S+"
    r"|\bgh\s+(label|run|workflow|cache|repo)\s+(?!(list|view|watch|download|clone)\b)\w"
    r"|\bsed\s+(-\w*i|--in-place)|\bsed\b[^|;&\n]*\s(-[nersuz]*i|--in-place)|\btee\b",
    re.IGNORECASE,
)

# Koppelingen (MCP): verwijderen mag nergens. Naar diensten buiten het project mag alleen lezen.
# Een naam met een streepje telt niet als lezen: het leeswoord vooraan zegt dan niet alles. Bij twijfel weigeren.
WEIGER_MCP_NAAM = re.compile(r"__(([\w-]*[_-])?delete(?!d)[\w-]*|archive_session)$")
# De ene uitzondering (issue 75): een gesprek mag het gesprek archiveren waaruit het gestart is, als dat alles overdroeg.
# Een gearchiveerd gesprek is terug te halen: zie "Het oude gesprek archiveren" in de skill in-stukken.
SESSIES = "mcp__claude-code-remote__"
VOLLEDIG = "VOLLEDIGE OVERDRACHT: archiveer het gesprek dat dit startte."
DEELS = "GEEN VOLLEDIGE OVERDRACHT: laat het gesprek dat dit startte open."
KIES_OVERDRACHT = f"""kies hoe je overdraagt: zet in de opdracht aan het nieuwe gesprek een van deze twee regels, letterlijk en alleen op een regel, en probeer opnieuw.
{VOLLEDIG}
{DEELS}
De eerste mag alleen als het nieuwe gesprek al het resterende werk overneemt, als er geen vraag aan de eigenaar openstaat, er niets meer loopt (geen agent, geen opdracht op de achtergrond) en alles bewaard is (in de cloud: gepusht). Het nieuwe gesprek archiveert dan dit gesprek. In elk ander geval, bij twijfel en altijd vanuit een subagent: de tweede"""
ARCHIVEER_ANDERS = ("archiveren mag alleen voor het gesprek waaruit dit gesprek gestart is, als dat alles overdroeg, en "
                    "nooit door een subagent")
# Het verslag loopt soms even achter op het gesprek.
WACHT_OP_VERSLAG = (0, 0.3, 0.7)
EXTERN = re.compile(r"^mcp__claude_ai_(Gmail|Google_Calendar|n8n|Canva)__")
LEZEN = re.compile(r"__(get|list|search|read|fetch|find|query)\w*$")
# Voor het slot telt een leeswoord achteraan ook, zoals actions_list van de server van GitHub.
LEEST = re.compile(LEZEN.pattern + r"|__\w+_(?:get|list|search|read)$")
# Mergen op GitHub via een koppeling is gh pr merge. Een pdf samenvoegen heet ook merge: de naam moet dus over git gaan.
MCP_MERGE = re.compile(r"__merge$|^(?=.*(?:git|pull|branch|request|_pr(?:_|$))).*__[\w-]*merge[\w-]*$", re.IGNORECASE)
# Een tak of een PR maken verzet geen bestaande tak.
MCP_MAAKT = re.compile(r"__create_(?:branch|pull_request|merge_request)$")
# Het veld met de tak waar een koppeling op schrijft, zoals branch, ref of targetBranch. Niet waar ze van vertrekt.
TAKVELD = re.compile(r"^(?!from|base|source|head).*(?:branch(?:_?name)?|ref)$", re.IGNORECASE)
IS_PRODUCTION = re.compile(r"\s*(?:refs/)?(?:heads/)?production\s*", re.IGNORECASE)
IS_VRIJGEGEVEN = re.compile(r"\s*(?:refs/)?(?:heads/)?vrijgegeven\s*", re.IGNORECASE)
MCP_MAAKT_PR = re.compile(r"__create_(?:pull|merge)_request$")
ACTIONVELD = re.compile(r"workflow", re.IGNORECASE)
IS_ACTION_VRIJGEVEN = re.compile(rf"\s*(?:[\w./-]*/)?{ACTION_VRIJGEVEN}\s*", re.IGNORECASE)


def voert_uit(zonder: str, doelen: list[str]) -> bool:
    """Voert de opdracht zonder de tekst toch iets uit: een interpreter, of een bestand waar de tekst in ging?"""
    if UITVOERDER.search(zonder):
        return True
    namen = (re.escape(doel.removeprefix("./")) for doel in doelen)
    return any(re.search(rf"(?:^|[;&|(])\s*(?:(?:time|command|\w+=\S*)\s+)*(?:\./|/\S*/)?{naam}(?:\s|$|[;&|)])", zonder, re.MULTILINE) for naam in namen)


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


def _paden(rest: str) -> list[str]:
    paden = (pad.strip("'\"()`") for pad in rest.split())
    return [p for p in paden if p and not p.startswith("-") and p not in (">", "2>", "/dev/null", "\\")]


def _tot_aanhaling(m: re.Match) -> str:
    """In bash -c '...' eindigt de opdracht bij het aanhalingsteken waarmee ze begon."""
    return m["rest"].split(m["aanhaling"])[0] if m["aanhaling"] else m["rest"]


def _na_cd(nu: str, m: re.Match) -> str:
    """De map na deze cd. Leeg: onbekend."""
    woorden = [w.strip("'\"") for w in _tot_aanhaling(m).split()]
    doel = next((w for w in woorden if w == "-" or not w.startswith("-")), "~")
    if doel == "-" or doel.startswith(("~", "$HOME", "${HOME}")):
        return "~"
    if doel.startswith("$"):
        return ""  # een variabele, vaak uit mktemp: niet te lezen
    return posixpath.normpath(posixpath.join(nu, doel))


def _rm_met_map(opdracht: str, sessie: str) -> list[tuple[re.Match, str]]:
    """Elke rm die een opdracht is, met de map waarin ze loopt. Een cd in een subshell telt niet erna."""
    stappen = [(m.start(), m.group(), None) for m in re.finditer(r"[()]", opdracht)]
    stappen += [(m.start("rest"), "cd", m) for m in CD.finditer(opdracht)]
    stappen += [(m.start("rest"), "rm", m) for m in RM_OPDRACHT.finditer(opdracht)]
    uit, nu, buitenste = [], sessie, []
    for _, soort, m in sorted(stappen, key=lambda stap: stap[0]):
        if soort == "(":
            buitenste.append(nu)
        elif soort == ")":
            nu = buitenste.pop() if buitenste else nu
        elif soort == "cd":
            nu = _na_cd(nu, m)
        else:
            uit.append((m, nu))
    return uit


def _rm_buiten(opdracht: str, zonder_tekst: str, sessie: str) -> bool:
    """Een pad buiten de map van de sessie of /tmp: niet terug te halen. Zonder bekende map mag alleen /tmp."""
    sessie = sessie.rstrip("/")
    mag = ("/tmp/",) + ((sessie + "/",) if sessie else ())

    def buiten(pad: str) -> bool:
        return pad.startswith(("~", "$HOME", "${HOME}")) or ".." in pad or (pad.startswith("/") and not pad.startswith(mag))

    if any(buiten(pad) for m in RM.finditer(VERVOLG.sub(" ", opdracht)) for pad in _paden(m.group(1))):
        return True
    for m, hier in _rm_met_map(VERVOLG.sub(" ", zonder_tekst), sessie):
        paden = _paden(_tot_aanhaling(m))
        if any(buiten(pad) for pad in paden):
            return True
        # Een pad zonder / vooraan ligt in de map van de laatste cd.
        if hier and buiten(hier + "/") and any(not pad.startswith(("/", "$")) for pad in paden):
            return True
    return False


def _hooks_weg(args: str) -> bool:
    """Zet deze git config de git-hooks uit? De eerste waarde achter core.hooksPath telt; zonder waarde is het lezen."""
    if CONFIG_WIST_CORE.search(args):
        return True
    m = HOOKS_PATH.search(args)
    if not m:
        return False
    if CONFIG_WIST.search(args):
        return True
    for woord in re.finditer(WAARDE, m["rest"]):
        waarde = woord.group()
        if re.match(r"\d*[<>]|[#)]", waarde):
            return False
        if waarde.startswith("-") or waarde == "\\":
            continue
        waarde = waarde.strip("'\"")
        return not waarde.startswith(("/", "~", "$", "`")) or waarde.startswith("/dev/null") or ".git/hooks" in waarde
    return False


def _slot(opdracht: str) -> str:
    """Een push naar production, of een weg om de git-hooks over te slaan."""
    for m in GIT_PUSH.finditer(opdracht):
        if NAAR_PRODUCTION.search(m["args"]):
            return SLOT
        if NAAR_VRIJGEGEVEN.search(m["args"]):
            return SLOT_RIJPTIJD
        if ZONDER_GIT_HOOKS.search(m["opties"]) or NO_VERIFY.search(m["args"]):
            return "een push die de git-hooks overslaat, want die bewaken main en production"
    if any(_hooks_weg(m["args"]) for m in GIT_CONFIG.finditer(opdracht)):
        return "de git-hooks uitzetten, want die bewaken main en production"
    if GH_VRIJGEVEN.search(opdracht):
        return SLOT_RIJPTIJD
    return SLOT if GH_PRODUCTION.search(opdracht) else ""


def _noemt(waarde: object, veldnaam: re.Pattern[str], gezocht: re.Pattern[str], veld: str = "") -> bool:
    """Heeft een veld met die naam in de invoer van een koppeling de gezochte waarde, op elke diepte?"""
    if isinstance(waarde, dict):
        return any(_noemt(w, veldnaam, gezocht, str(v)) for v, w in waarde.items())
    if isinstance(waarde, list):
        return any(_noemt(w, veldnaam, gezocht, veld) for w in waarde)
    return (isinstance(waarde, (str, int)) and veldnaam.search(veld) is not None
            and gezocht.fullmatch(str(waarde)) is not None)


def _zet_vrijgegeven(args: str, zonder_velden: str) -> bool:
    """Zet of maakt deze aanroep van gh api de tak vrijgegeven, met het veld voor of achter het pad?"""
    for pad, veld in API_NAAR_VRIJGEGEVEN:
        eerste = pad.search(args)
        if eerste and (veld.search(args, eerste.end()) or (pad.search(zonder_velden) and veld.search(args))):
            return True
    return False


def _api(opdracht: str) -> tuple[str, bool, bool]:
    """Wat de aanroepen van gh api doen: (reden om te weigeren, een comment, een wijziging)."""
    reden, comment, wijzigt = "", False, False
    for m in GH_API.finditer(opdracht):
        args = m.group(1)
        methodes = {x.upper() for x in API_METHODE.findall(args)}
        graphql = re.match(r"\s+['\"]?graphql\b", args) is not None or " graphql" in args
        mutatie = graphql and API_MUTATIE.search(args) is not None
        if methodes & {"DELETE", "PUT", "PATCH"}:
            reden = "gh api met DELETE, PUT of PATCH"
        if mutatie and API_WEG.search(args):
            reden = "iets op GitHub verwijderen, archiveren, verhuizen of mergen"
        if mutatie and API_TAK.search(args):
            reden = "een tak op GitHub verzetten of een merge klaarzetten"
        if API_MERGES.search(args) and "GET" not in methodes and ("POST" in methodes or API_VELD.search(args)):
            reden = "een tak mergen"
        if API_OP_TAK.search(args) and API_PRODUCTION.search(args):
            reden = "production bijwerken, of er een workflow op starten"
        zonder_velden = API_VELDWAARDE.sub(" ", args)
        if API_REFS.search(zonder_velden) and API_INPUT.search(zonder_velden) and "GET" not in methodes:
            reden = ("een tak maken uit een bestand, want de hook ziet niet welke tak erin staat. Zonder bestand mag een "
                     "gewone tak wel: -f ref=refs/heads/<tak> -f sha=<commit>")
        if (API_VRIJGEVEN.search(args) or _zet_vrijgegeven(args, zonder_velden)) and "GET" not in methodes:
            reden = SLOT_RIJPTIJD
        comment |= bool(API_COMMENT.search(args) and API_TEKST.search(args) and "GET" not in methodes)
        comment |= mutatie and API_MUTATIE_COMMENT.search(args) is not None
        wijzigt |= mutatie or "POST" in methodes
        wijzigt |= not graphql and "GET" not in methodes and API_VELD.search(args) is not None
    return reden, comment, wijzigt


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


class Herstelbaar(str):
    """Een weigering die de agent zelf oplost, zonder de eigenaar."""


def _gelijk(een: object, ander: object) -> bool:
    """Hetzelfde gesprek? Het id staat er als session_... en op een werkplek ook als cse_..."""
    return (isinstance(een, str) and isinstance(ander, str) and bool(een)
            and re.sub(r"^cse_", "session_", een) == re.sub(r"^cse_", "session_", ander))


def _tekst(inhoud: object) -> str:
    if isinstance(inhoud, str):
        return inhoud
    blokken = inhoud if isinstance(inhoud, list) else []
    return "\n".join(b["text"] for b in blokken if isinstance(b, dict) and isinstance(b.get("text"), str))


def _uit_verslag(pad: str) -> tuple[str, list[tuple[dict, dict]]]:
    """De eerste opdracht van dit gesprek, en elk antwoord van get_session als (invoer, gesprek), in volgorde."""
    eerste, vragen, antwoorden = None, {}, []
    for regel in Path(pad).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            item = json.loads(regel)
        except ValueError:
            continue
        bericht = item.get("message") if isinstance(item, dict) else None
        if not isinstance(bericht, dict) or item.get("isMeta"):
            continue
        inhoud = bericht.get("content")
        blokken = [b for b in inhoud if isinstance(b, dict)] if isinstance(inhoud, list) else []
        if item.get("type") == "user" and eerste is None:
            eerste = _tekst(inhoud)
        for blok in blokken:
            if blok.get("type") == "tool_use" and blok.get("name") == SESSIES + "get_session":
                vragen[blok.get("id")] = blok.get("input") or {}
            elif blok.get("type") == "tool_result" and blok.get("tool_use_id") in vragen and not blok.get("is_error"):
                tekst = _tekst(blok.get("content"))
                begin = re.search(r'\{\s*"ccr"', tekst)
                try:
                    gesprek = json.JSONDecoder().raw_decode(tekst, begin.start())[0]["ccr"] if begin else None
                except ValueError:
                    continue
                if isinstance(gesprek, dict):
                    antwoorden.append((vragen[blok["tool_use_id"]], gesprek))
    return eerste or "", antwoorden


def _archiveren(doel: object, verslag: object) -> str:
    """De reden om dit gesprek niet te archiveren, of leeg. Wat niet in het verslag staat, telt als nee."""
    try:
        opdracht, antwoorden = _uit_verslag(verslag if isinstance(verslag, str) else "")
    except OSError:
        return f"{ARCHIVEER_ANDERS}; het verslag van dit gesprek is niet te lezen"
    zelf = [gesprek for invoer, gesprek in antwoorden if not invoer.get("session_id")]
    if not zelf:
        return Herstelbaar(f"{ARCHIVEER_ANDERS}; vraag eerst get_session zonder session_id, dan blijkt wie dit gesprek startte")
    if not _gelijk(zelf[-1].get("parent_session_id"), doel) or _gelijk(zelf[-1].get("id"), doel):
        return f"{ARCHIVEER_ANDERS}; dit gesprek is niet uit dat gesprek gestart"
    regels = [regel.strip() for regel in opdracht.splitlines()]
    if VOLLEDIG not in regels or DEELS in regels:
        return f"{ARCHIVEER_ANDERS}; de eerste opdracht verklaart geen volledige overdracht"
    stand = [gesprek for _, gesprek in antwoorden if _gelijk(gesprek.get("id"), doel)]
    if not stand:
        return Herstelbaar(f"{ARCHIVEER_ANDERS}; vraag eerst get_session van dat gesprek, dan blijkt of het stil ligt")
    if stand[-1].get("session_status") != "SESSION_STATUS_IDLE" or "BLOCKED" in str(stand[-1].get("status_bucket")):
        return Herstelbaar(f"{ARCHIVEER_ANDERS}; dat gesprek werkt nog of wacht op de eigenaar. Werkt het nog, vraag dan later "
                           "opnieuw get_session. Wacht het op de eigenaar, laat het dan open")
    return ""


def beslis_gesprek(tool: str, invoer: object, verslag: object, subagent: bool) -> str:
    """Een gesprek starten of archiveren."""
    invoer = invoer if isinstance(invoer, dict) else {}
    if tool == SESSIES + "create_session" and invoer.get("prompt"):
        regels = [regel.strip() for regel in str(invoer["prompt"]).splitlines()]
        if (VOLLEDIG in regels) == (DEELS in regels) or (subagent and VOLLEDIG in regels):
            return Herstelbaar(KIES_OVERDRACHT)
    if tool == SESSIES + "archive_session":
        if subagent:
            return ARCHIVEER_ANDERS
        for wacht in WACHT_OP_VERSLAG:
            time.sleep(wacht)
            reden = _archiveren(invoer.get("session_id"), verslag)
            if not reden:
                break
        return reden
    return ""


def beslis_koppeling(tool: str, invoer: object = None) -> str:
    if WEIGER_MCP_NAAM.search(tool) and tool != SESSIES + "archive_session":  # die beslist beslis_gesprek
        return "niet terug te draaien: verwijderen of archiveren"
    # Anders dan bij production telt de tak maken ook: dan krijgt elk project die versie.
    if not LEEST.search(tool) and not MCP_MAAKT_PR.search(tool) and (
            _noemt(invoer, TAKVELD, IS_VRIJGEGEVEN) or _noemt(invoer, ACTIONVELD, IS_ACTION_VRIJGEVEN)):
        return SLOT_RIJPTIJD
    if not LEEST.search(tool) and not MCP_MAAKT.search(tool):
        if MCP_MERGE.search(tool):
            return "niet terug te draaien: een pull request mergen"
        if _noemt(invoer, TAKVELD, IS_PRODUCTION):
            return SLOT
    if EXTERN.search(tool) and not LEZEN.search(tool):
        return "niet terug te draaien: versturen of wijzigen buiten dit project"
    return ""


def beslis_bash(opdracht: str, sessie: str, agent: str) -> str:
    # Tekst in een heredoc telt niet voor de vaste weigeringen. Voor rm wel: tekst die rm noemt is zeldzaam.
    zonder_heredoc = zonder_tekst_heredoc(opdracht)
    zonder_tekst = _vormen(zonder_heredoc)
    for patroon, reden in WEIGER_BASH:
        if re.search(patroon, zonder_tekst, re.IGNORECASE):
            return f"niet terug te draaien: {reden}"
    slot = _slot(zonder_tekst)
    if slot:
        return slot
    api_reden, api_comment, api_wijzigt = _api(zonder_tekst)
    if api_reden:
        return f"niet terug te draaien: {api_reden}"
    if _rm_buiten(opdracht, zonder_heredoc, sessie):
        return "niet terug te draaien: rm buiten de map van de sessie of /tmp"
    # Een comment in de tekst van een heredoc is geen opdracht; het merkteken mag wel in een heredoc staan.
    if (api_comment or GH_COMMENT.search(zonder_tekst)) and _zonder_merkteken(opdracht, sessie):
        return ("comment zonder het merkteken: zet onderaan de regel '> *Door Claude, in een sessie.*', anders telt ze "
                "als comment van de eigenaar")
    if VERIFIER.search(agent) and (api_wijzigt or VERIFIER_SCHRIJFT.search(zonder_tekst)):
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
        # Een subagent heeft een agent_id. agent_type alleen kan ook een gesprek zijn dat als agent gestart is: bij twijfel nee.
        subagent = bool(data.get("agent_id") or data.get("agent_type"))
        return (beslis_koppeling(tool, data.get("tool_input"))
                or beslis_gesprek(tool, data.get("tool_input"), data.get("transcript_path"), subagent))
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
        slot = ("" if isinstance(reden, Herstelbaar) else
                " Bereid voor en toon het bewijs; de eigenaar voert uit. Omzeil dit nooit.")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"eenrichting (werkkader): {reden}.{slot}",
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
