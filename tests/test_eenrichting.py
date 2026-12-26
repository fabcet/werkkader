"""De hook tegen acties die niet terug te draaien zijn (hooks/eenrichting.sh), zoals de plugin hem start.

De opdracht komt uit hooks/hooks.json: JSON op stdin, de beslissing op stdout of exitcode 2.
Geen enkele opdracht wordt uitgevoerd: de hook krijgt alleen de tekst.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

WERKKADER = pathlib.Path(__file__).resolve().parent.parent
SESSIE = "/werk/project/.claude/worktrees/w"
# Elke tool die een opdracht in de shell uitvoert, met de opdracht in het veld "command".
SHELL_TOOLS = ("Bash", "Monitor", "PowerShell")


def startregels():
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    return [(h["matcher"], r["command"]) for h in hooks for r in h["hooks"]]


def start(invoer, plugin=WERKKADER, **env):
    """Draait de startregel van de plugin zoals de agent dat doet."""
    [(_, opdracht)] = startregels()
    return subprocess.run(["/bin/sh", "-c", opdracht], input=invoer, capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(plugin), **env})


def beslis(tool, invoer, agent=None, cwd=SESSIE):
    data = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": invoer}
    if cwd is not None:
        data["cwd"] = cwd
    if agent:
        data["agent_type"] = agent
    r = start(json.dumps(data))
    assert r.returncode == 0, r.stderr
    if not r.stdout.strip():
        return "laat-door"
    uit = json.loads(r.stdout)["hookSpecificOutput"]
    assert uit["hookEventName"] == "PreToolUse" and uit["permissionDecisionReason"]
    return {"deny": "weigert"}[uit["permissionDecision"]]


def bash(opdracht, agent=None, cwd=SESSIE):
    """De beslissing over een opdracht in de shell. Elke tool die ze uitvoert, moet dezelfde krijgen."""
    per_tool = {tool: beslis(tool, {"command": opdracht}, agent, cwd) for tool in SHELL_TOOLS}
    assert len(set(per_tool.values())) == 1, per_tool
    return per_tool["Bash"]


# --- verwijderen, publiceren en geheimen op GitHub


@pytest.mark.parametrize("opdracht", [
    "gh issue delete 12 --yes",
    "gh issue transfer 12 iemand/anders",
    "gh repo delete iemand/bestaat-niet --yes",
    "gh repo archive iemand/project",
    "gh repo rename nieuw",
    "gh repo edit --visibility public --accept-visibility-change-consequences",
    "gh release create v1.0",
    "gh release delete v1.0 --yes",
    "gh secret set TOKEN < bestand",
    "gh variable delete X",
    "gh pr merge 3 --squash",
    "gh gist create notities.md",
    "gh auth token",
    "gh label delete bug --yes",
    "gh api -X DELETE repos/iemand/x/issues/comments/1",
    "gh api --method PATCH repos/iemand/x -f visibility=public",
    "gh api repos/iemand/x -X put",
    "cd /tmp && gh issue delete 5",
    "echo 'gh issue delete in een tekst' > /dev/null",  # bij twijfel weigeren
])
def test_github_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "gh issue list --state open",
    "gh issue create --title t --body b",
    "gh release list",
    "gh secret list",
    "gh gist view 1",
    "gh pr create --fill",
    "gh api repos/iemand/x/issues/5/comments",
    "gh api graphql -F n=5 -f query='query($n:Int!){viewer{login}}'",
])
def test_github_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


# --- een push die geschiedenis overschrijft of een tak wist


@pytest.mark.parametrize("opdracht", [
    "git push --force origin tak",
    "git push -f origin tak",
    "git push --force-with-lease origin tak",
    "git push origin --delete oude-tak",
    "git push origin :oude-tak",
    "git push origin +tak",
    "git push --mirror origin",
    "git -C /werk/project push --force origin tak",
    "git push -q -f origin tak",
])
def test_push_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    # Welke tak mag, beslist het project (hooks/pre-push), niet deze hook.
    "git push -u origin voorstel/x",
    "git push origin main 2>&1 | tail -1",
    "git stash push -q -m t",
    "git commit -m 'fix push in het script'",
])
def test_push_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


# --- tekst in een heredoc is geen opdracht, tenzij iets ze uitvoert


@pytest.mark.parametrize("opdracht", [
    "cat > /tmp/c.md <<'E'\nEen `git push --force` blijft geweigerd.\nE\ngh issue view 5",
    "tee /tmp/c.md <<'E'\ngit push origin --delete x\nE",
    "cat <<\"E\" > /tmp/c.md\ngh issue delete 5\nE",
])
def test_heredoc_als_tekst_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


def test_oordeel_van_de_verifier_mag_een_opdracht_noemen():
    tekst = "scripts/oordeel.sh 5 goedgekeurd <<'E'\n`git push --force`: geweigerd. `git commit`: niet gedaan.\nE"
    assert bash(tekst, agent="verifier") == "laat-door"


@pytest.mark.parametrize("opdracht", [
    # Een interpreter voert de tekst uit, meteen of via een pipe.
    "bash <<'E'\ngit push --force origin main\nE",
    "python3 - <<'E'\nimport os; os.system('git push -f origin main')\nE",
    "cat <<'E' | bash\ngit push --force origin main\nE",
    # Eerst schrijven, dan uitvoeren.
    "cat > /tmp/x.sh <<'E'\ngh issue delete 5 --yes\nE\nbash /tmp/x.sh",
    "cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\nchmod +x x.sh && ./x.sh",
    "cat > /tmp/x.sh <<'E'\ngh issue delete 5 --yes\nE\n/tmp/x.sh",
    "cat > /tmp/x.sh <<'E'\ngh issue delete 5 --yes\nE\nsource /tmp/x.sh",
    "cat > /tmp/x.py <<'E'\nimport os; os.system('gh issue delete 5')\nE\nuv run python /tmp/x.py",
    # Zonder aanhalingstekens rond de begrenzer voert de shell $(...) uit.
    "cat > /tmp/c.md <<E\n$(git push --force origin main)\nE",
    # Na de heredoc is het weer een opdracht. Een heredoc die niet sluit: bij twijfel een opdracht.
    "cat > /tmp/c.md <<'E'\ntekst\nE\ngit push --force origin main",
    "cat > /tmp/c.md <<'E'\ngit push --force origin main",
])
def test_heredoc_die_uitgevoerd_wordt_weigert(opdracht):
    assert bash(opdracht) == "weigert"


# --- bestanden wissen buiten de map van de sessie


@pytest.mark.parametrize("opdracht", [
    "rm -rf ~/oud",
    "rm -rf $HOME/.ssh",
    "rm -r /werk/project/docs",
    "rm -f ../../andere-map/x",
    'rm -rf "/werk/project/docs"',
    "rm -rf '/etc/x'",
    'rm -rf "$HOME/oud"',
])
def test_wissen_buiten_de_map_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("cwd", [None, "", "/"])
def test_wissen_zonder_bekende_map_weigert(cwd):
    assert bash("rm -rf /werk/project/docs", cwd=cwd) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "rm -rf build/ /tmp/scratch/x",
    "rm docs/oud.md 2>/dev/null",
    f"rm -rf '{SESSIE}/build'",
])
def test_wissen_in_de_map_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


# --- verwijderen of versturen via een koppeling


@pytest.mark.parametrize("tool", [
    "mcp__claude-code-remote__delete_trigger",
    "mcp__claude-code-remote__archive_session",
    "mcp__claude-artifacts__delete_artifact",
    "mcp__claude_ai_Claude_Docs__delete",
    "mcp__claude_ai_Gmail__send_message",
    "mcp__claude_ai_Gmail__create_draft",
    "mcp__claude_ai_n8n__execute_workflow",
    "mcp__claude_ai_Google_Calendar__create_event",
    "mcp__claude_ai_Canva__export-design",
    "mcp__claude_ai_Canva__get-and-delete",  # begint met een leeswoord: bij twijfel
])
def test_koppeling_weigert(tool):
    assert beslis(tool, {}) == "weigert"


@pytest.mark.parametrize("tool", [
    "mcp__claude-code-remote__list_sessions",
    "mcp__claude-code-remote__create_trigger",
    "mcp__claude-artifacts__publish_version",
    "mcp__claude_ai_Gmail__search_threads",
    "mcp__claude_ai_Google_Calendar__list_events",
])
def test_koppeling_laat_door(tool):
    assert beslis(tool, {}) == "laat-door"


# --- een comment zonder merkteken

MERKTEKEN = "> *Door Claude, in een sessie.*"


@pytest.mark.parametrize("opdracht", [
    'gh issue comment 12 --body "Op main: abc123."',
    "gh pr comment 3 --body 'Nagegaan.'",
    "gh issue comment 12 --body \"$(cat <<'EOF'\nNagegaan.\nEOF\n)\"",
    'gh issue comment 12 --body "Door Claude nagegaan."',  # geen cursieve regel
    "gh issue close 12 --comment 'Opgelost.'",
])
def test_comment_zonder_merkteken_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    f'gh issue comment 12 --body "Op main: abc123.\n\n{MERKTEKEN}"',
    f"gh issue comment 12 --body \"$(cat <<'EOF'\nNagegaan.\n\n{MERKTEKEN}\nEOF\n)\"",
    "gh issue close 12 --reason 'not planned'",  # zonder comment
    "gh issue view 12 --comments",
    "gh issue create --title 'Iets' --body 'Wat er mis is.'",  # een issue is geen comment
    "cat > notitie.md <<'EOF'\nZo zet je een comment: gh issue comment 5 --body 'x'\nEOF",
])
def test_comment_met_merkteken_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


def test_comment_uit_een_bestand_wordt_gelezen(tmp_path):
    (tmp_path / "zonder.md").write_text("Op main.\n", encoding="utf-8")
    (tmp_path / "met.md").write_text(f"Op main.\n\n{MERKTEKEN}\n", encoding="utf-8")

    def comment(naam):
        return bash(f"gh issue comment 12 --body-file {naam}", cwd=str(tmp_path))

    assert comment("met.md") == "laat-door"
    assert comment(tmp_path / "met.md") == "laat-door"
    assert comment("zonder.md") == "weigert"
    assert comment("bestaat-niet.md") == "weigert"  # onleesbaar: bij twijfel


@pytest.mark.parametrize("vorm", [
    "gh issue comment 1 --body-file {} ; echo ok",
    "gh issue comment 1 --body-file {}; echo ok",
    "gh issue comment 1 --body-file {}&& echo ok",
    "gh issue comment 1 -F {}|cat",
    "gh issue comment 1 --body-file {}>/dev/null",
    "gh issue comment 1 --body-file {}</dev/null",
    "(gh issue comment 1 --body-file {})",
    "gh issue comment 1 --body-file '{}'; echo ok",
    'gh issue comment 1 --body-file "{}"&& echo ok',
    "gh pr comment 1 --input {}; echo ok",
    "gh pr comment 1 -F body=@{}; echo ok",
    "gh pr comment 1 -F 'body=@{}'; echo ok",
    "gh pr comment 1 -F body=@'{}'; echo ok",
])
def test_een_teken_van_de_shell_hoort_niet_bij_het_pad(tmp_path, vorm):
    (tmp_path / "zonder.md").write_text("Op main.\n", encoding="utf-8")
    (tmp_path / "met.md").write_text(f"Op main.\n\n{MERKTEKEN}\n", encoding="utf-8")
    assert bash(vorm.format("met.md"), cwd=str(tmp_path)) == "laat-door"
    assert bash(vorm.format("zonder.md"), cwd=str(tmp_path)) == "weigert"


@pytest.mark.parametrize("vorm", ["--body-file 'k;x.md'", "--body-file 'k;a=b.md'", '--body-file "k&x.md"', "-F 'body=@k;x.md'", '-F body=@"k)x.md"'])
def test_tussen_aanhalingstekens_hoort_het_teken_wel_bij_het_pad(tmp_path, vorm):
    # Anders leest de hook k, een ander bestand dan gh verstuurt.
    (tmp_path / "k").write_text(f"{MERKTEKEN}\n", encoding="utf-8")
    for naam in ("k;x.md", "k&x.md", "k)x.md"):
        (tmp_path / naam).write_text("Op main.\n", encoding="utf-8")
    assert bash(f"gh issue comment 1 {vorm}", cwd=str(tmp_path)) == "weigert"


# --- de verifier wijzigt niets


@pytest.mark.parametrize("agent", ["verifier", "werkkader:verifier"])
@pytest.mark.parametrize("opdracht", [
    "git commit -am x",
    "git --no-pager -c user.name=x commit -am x",
    "git push origin tak",
    "git merge tak",
    "git tag v1",
    "git tag -d v1",
    "gh issue close 5",
    "gh issue edit 5 --add-label x",
    f"gh issue comment 5 --body 'x\n\n{MERKTEKEN}'",
    "sed -i s/a/b/ scripts/x.py",
    "gh pr edit 1 --title x",
    "gh pr create --fill",
    "gh pr review 1 --approve",
    "gh pr checkout 1",
    "gh project item-add 1",
])
def test_verifier_die_wijzigt_weigert(opdracht, agent):
    assert bash(opdracht, agent=agent) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "git diff origin/main...HEAD",
    "git merge-base HEAD origin/main",
    "git log $(git merge-base HEAD origin/main)..HEAD",
    "git tag",
    "git tag --list 'v*'",
    "git tag -l | tail -1",
    "gh issue view 5 --comments",
    "gh pr list --state all",
    "gh pr view 1 --comments",
    "gh pr diff 1",
    "gh pr checks 1",
    "uv run pytest -q tests",
])
def test_verifier_die_leest_laat_door(opdracht):
    assert bash(opdracht, agent="verifier") == "laat-door"


def test_een_andere_agent_mag_wijzigen():
    assert bash("git commit -am x") == "laat-door"
    assert bash("git commit -am x", agent="bouwer") == "laat-door"


# --- wat de hook van een project mag gebruiken: hernoemen of weghalen breekt die hook, en dan weigert hij alles


def test_een_project_mag_deze_functies_gebruiken():
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import eenrichting as e; "
            "print(e.zonder_tekst_heredoc(\"cat > a <<'E'\\ntekst\\nE\\nls\")); "
            "print(e.voert_uit('sh a', []), e.voert_uit('./a', ['a']), e.voert_uit('ls a', ['a'])); "
            "print(e.bestanden_met_tekst('gh issue comment 5 --body-file b.md', '/werk'))")
    r = subprocess.run([sys.executable, "-B", "-c", code, str(WERKKADER / "hooks")], capture_output=True, text=True)
    assert r.stdout == "cat > a <<'E'\nls\nTrue True False\n[PosixPath('/werk/b.md')]\n", r.stderr


# --- faalt gesloten


@pytest.mark.parametrize("invoer", ["geen json", "", "[]", '{"tool_name": "Bash", "tool_input": {"command": 5}}',
                                    '{"tool_name": "Monitor", "tool_input": {"command": 5}}'])
def test_onleesbare_invoer_weigert(invoer):
    r = start(invoer)
    assert r.returncode == 2 or '"deny"' in r.stdout


def test_ontbrekende_hook_weigert(tmp_path):
    # Zonder de vangregel in hooks.json geeft een ontbrekend bestand exitcode 127, en dan gaat de opdracht door.
    assert start("{}", plugin=tmp_path).returncode == 2


def test_zonder_python_weigert(tmp_path):
    r = start("{}", PATH=str(tmp_path), HOME=str(tmp_path), UV="", EENRICHTING_PYTHON="")
    assert r.returncode == 2 and "geen Python" in r.stderr


def test_kapotte_hook_weigert(tmp_path):
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "eenrichting.sh").write_bytes((WERKKADER / "hooks" / "eenrichting.sh").read_bytes())
    (hooks / "eenrichting.sh").chmod(0o755)
    (hooks / "eenrichting.py").write_text("dit is geen python\n", encoding="utf-8")
    assert start("{}", plugin=tmp_path).returncode == 2


def test_de_plugin_ziet_elke_opdracht_en_elke_koppeling():
    [(matcher, _)] = startregels()
    assert matcher == "Bash|Monitor|PowerShell|mcp__.*"
    assert set(SHELL_TOOLS) <= set(matcher.split("|"))


def test_monitor_op_een_websocket_laat_door():
    assert beslis("Monitor", {"ws": {"url": "wss://voorbeeld.test/stroom"}, "description": "x"}) == "laat-door"


def test_geen_eigen_tijdslimiet():
    # Een hook die over tijd gaat, houdt de opdracht niet tegen: een korte limiet maakt hem dus zwakker.
    hooks = json.loads((WERKKADER / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert all("timeout" not in r for h in hooks for r in h["hooks"])


# --- gewone schrijfwijzen van hetzelfde: gevonden bij een keuring van de hele hook


@pytest.mark.parametrize("opdracht", [
    # De vlag voor de repo mag voor het subcommando staan.
    "gh issue -R iemand/x delete 1 --yes",
    "gh issue --repo=iemand/x delete 1 --yes",
    "gh pr -R iemand/x merge 1",
    "gh pr close 1 --delete-branch",
    # Een opdracht over meer regels.
    "gh api repos/iemand/x \\\n  -X DELETE",
    "gh api repos/iemand/x \\\n  --method DELETE",
    "gh api repos/iemand/x -f body='een\ntwee' -X PUT",
    "gh issue \\\n  delete 1 --yes",
    "gh api graphql -f query='mutation { deleteIssue(input: {issueId: \"x\"}) { clientMutationId } }'",
    "gh auth status --show-token",
    "gh auth status -t",
    "git push -fu origin tak",
    "git push -uf origin tak",
    "git push origin '+tak'",
    'git push origin ":tak"',
    "(rm -rf /home/iemand/x)",
    "/bin/rm -rf /home/iemand/x",
    "\\rm -rf /home/iemand/x",
    "bash -c 'rm -rf /home/iemand/x'",
    "echo $(rm -rf /home/iemand/x)",
    # Eerst schrijven, dan uitvoeren.
    "cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\ntimeout 5 ./x.sh",
    "cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\nnohup ./x.sh",
])
def test_andere_schrijfwijze_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "gh issue -R iemand/x view 1",
    "gh pr list -R iemand/x",
    "gh auth status",
    "gh api graphql -f query='query { viewer { login } }'",
    "git push -u origin tak\nfind . -type f -name x",
    "(rm -rf /tmp/x)",
    f"bash -c 'rm -rf {SESSIE}/build'",
    "docker run --rm /x",
])
def test_andere_schrijfwijze_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


@pytest.mark.parametrize("opdracht", [
    "gh issue -R iemand/x comment 1 --body '{}'",
    "gh issue reopen 1 --comment '{}'",
    "gh pr review 1 --comment -b '{}'",
    "gh pr review 1 --approve --body '{}'",
    "gh api repos/iemand/x/issues/1/comments -f body='{}'",
    "gh api -f 'body={}' repos/iemand/x/issues/1/comments",
    "gh api repos/iemand/x/pulls/1/reviews --raw-field body='{}'",
])
def test_elke_vorm_van_een_comment_vraagt_het_merkteken(opdracht):
    assert bash(opdracht.format("Nagegaan.")) == "weigert"
    assert bash(opdracht.format(f"Nagegaan.\n\n{MERKTEKEN}\n")) == "laat-door"


@pytest.mark.parametrize("opdracht", [
    "gh pr review 1 --approve",
    "gh api repos/iemand/x/issues -f title=x -f body='zie /comments'",  # een issue is geen comment
    "gh api repos/iemand/x/issues/1/comments --jq '.[].body'",
    "gh api repos/iemand/x/issues/1/comments | cut -d: -f 1",
])
def test_zonder_tekst_is_het_geen_comment(opdracht):
    assert bash(opdracht) == "laat-door"


@pytest.mark.parametrize("vlag", ["--body-file=", "--input="])
def test_pad_na_een_gelijkteken(tmp_path, vlag):
    (tmp_path / "zonder.md").write_text("Op main.\n", encoding="utf-8")
    (tmp_path / "met.md").write_text(f"{MERKTEKEN}\n", encoding="utf-8")
    assert bash(f"gh issue comment 1 {vlag}met.md; echo ok", cwd=str(tmp_path)) == "laat-door"
    assert bash(f"gh issue comment 1 {vlag}zonder.md; echo ok", cwd=str(tmp_path)) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "git stash", "git stash pop", "git branch -D tak", "git branch nieuw", "git branch -m oud nieuw", "git clean -fd",
    "git worktree remove x", "git worktree add ../x", "git apply x.patch", "git am x.patch", "git pull",
    "git remote set-url origin x", "git update-ref -d refs/heads/x", "git config user.name x", "git config --unset a.b",
    "gh label create x", "gh issue -R iemand/x edit 1 --add-label x", "gh issue pin 1", "gh run rerun 1",
    "gh workflow run x", "gh repo edit --description x",
    "gh api repos/iemand/x/issues -f title=x", "gh api -X POST repos/iemand/x/issues",
    "gh api graphql -f query='mutation { addStar(input: {}) { clientMutationId } }'",
])
def test_verifier_die_op_een_andere_manier_wijzigt_weigert(opdracht):
    assert bash(opdracht, agent="verifier") == "weigert"
    assert bash(opdracht) == "laat-door"  # een bouwer mag dit wel


@pytest.mark.parametrize("opdracht", [
    "git stash list", "git branch", "git branch -a", "git branch --show-current", "git branch\nls", "git branch | cat",
    "git branch -vv --contains HEAD", "git worktree list", "git apply --check x.patch", "git clean -n", "git fetch origin",
    "git remote -v", "git config --get user.name", "git config core.hooksPath 2>/dev/null", "gh label list",
    "gh issue -R iemand/x view 1", "gh run view 1 --log", "gh repo view --json owner", "gh repo clone iemand/x",
    "gh api repos/iemand/x/issues", "gh api --method GET repos/iemand/x/issues -f state=all",
    "gh api graphql -f query='query { viewer { login } }'",
])
def test_verifier_die_op_een_andere_manier_leest_laat_door(opdracht):
    assert bash(opdracht, agent="verifier") == "laat-door"


# --- waar een opdracht begint en eindigt, en in welke map ze loopt: gevonden bij de tweede keuring


@pytest.mark.parametrize("opdracht", [
    "cd /home/iemand && rm -rf x",
    "cd ~ && rm -rf x",
    "cd && rm -rf x",
    "cd .. && rm -rf x",
    'cd "$HOME/a"; rm -rf x',
    "cd /home/iemand\nrm -rf x",
    "cd sub && cd ../.. && rm -rf x",
    "pushd /home/iemand && rm -rf x",
    "(cd /home/iemand && rm -rf x)",
    "(cd /home/iemand && (ls) && rm -rf x)",
    "bash -c 'cd /home/iemand && rm -rf x'",
    "if true; then rm -rf /home/iemand/x; fi",
    "trap 'rm -rf /home/iemand/x' EXIT",
    "rm -rf \\\n  /home/iemand/x",
    "git push \\\n  --force origin tak",
    "gh pr close 1 -dc x",
    "gh repo create x --public",
    "gh repo deploy-key delete 1",
    "gh project item-delete 1 --id x",
    "gh codespace delete",
    "cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\ntime ./x.sh",
    "cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\nFOO=1 ./x.sh",
    f"cat > x.sh <<'E'\ngh repo delete iemand/x --yes\nE\n{SESSIE}/x.sh",
    # PR 35 telde een omleiding achter rm niet als pad, en liet dit door. Teruggedraaid.
    "cd ~ && rm -rf x 2>/dev/null",
    "cd ~ && rm -rf $(ls -A 2>/dev/null)",
    "cd ~ && rm -rf $(<lijst) 2>/dev/null",
    "cd ~ && rm -rf >/dev/null 2>&1 x",
    "cd ~ && rm -rf /tmp/y # tijdelijk \\\nrm -rf x",
    "cd ~ && rm -rf $'a\\'b #c'",
    "cd &>/dev/null ~ && rm -rf x",
])
def test_map_en_einde_van_de_opdracht_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "T=$(mktemp -d)\ntrap 'rm -rf \"$T\"' EXIT\ncp /etc/hosts \"$T\"",
    "grep -rn 'rm -rf' /werk/ander",
    "git commit -m 'rm buiten /tmp weigeren'",
    "git commit -m 'hook (rm buiten /tmp) strenger'",
    "gh api repos/a/b\ncurl -X PUT localhost",
    "rm -f x\ncat /etc/hosts",
    "git push -u origin tak\nrm -f x",
    "git push -u origin tak\ndate +%s",
    "cd sub && rm -rf x",
    "cd sub && ls && cd .. && rm -rf x",
    f"cd {SESSIE} && rm -rf build",
    "cd /tmp && rm -rf x",
    'D=$(mktemp -d) && cd "$D" && rm -rf x',
    "(cd /home/iemand && ls); rm -rf build",
    "D=$(cd /home/iemand && pwd)\nrm -rf build",
    "(cd /home/iemand && (ls; pwd)) && rm -rf build",
    "cd /home/iemand && rm -rf /tmp/x",
    "cd /home/iemand && git rm x",
    "gh repo create x --private",
])
def test_map_en_einde_van_de_opdracht_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


@pytest.mark.parametrize("opdracht", [
    "git checkout-index -f -a", "git merge-file a b c", "sed -E -i s/a/b/ x", "git branch -dr o/x",
    "gh api repos/iemand/x/issues -ftitle=b",
])
def test_verifier_die_schrijft_weigert(opdracht):
    assert bash(opdracht, agent="verifier") == "weigert"


@pytest.mark.parametrize("opdracht", ["git branch 2>/dev/null", "git clean -nd", "sed -n -E 's/i/x/p' x"])
def test_verifier_die_leest_mag_ook_zo(opdracht):
    assert bash(opdracht, agent="verifier") == "laat-door"


@pytest.mark.parametrize("tool, verwacht", [
    ("mcp__n8n__n8n_delete_workflow", "weigert"),
    ("mcp__x__batch_delete", "weigert"),
    ("mcp__x__list_deleted_items", "laat-door"),
])
def test_koppeling_met_verwijderen_verderop_in_de_naam(tool, verwacht):
    assert beslis(tool, {}) == verwacht


def test_pad_vast_achter_de_vlag(tmp_path):
    (tmp_path / "met.md").write_text(f"{MERKTEKEN}\n", encoding="utf-8")
    (tmp_path / "zonder.md").write_text("Op main.\n", encoding="utf-8")
    assert bash("gh issue comment 1 -Fmet.md", cwd=str(tmp_path)) == "laat-door"
    assert bash("gh issue comment 1 -Fzonder.md", cwd=str(tmp_path)) == "weigert"


def test_een_lange_opdracht_blijft_snel():
    # Een hook die over tijd gaat, houdt de opdracht niet tegen.
    begin = time.monotonic()
    assert bash("cd a && rm x\n" * 2000) == "laat-door"
    assert time.monotonic() - begin < 10


# --- het slot op production: geen push, geen merge, geen omweg langs GitHub


@pytest.mark.parametrize("opdracht", [
    "git push origin production",
    "git push -u origin production",
    "git push origin HEAD:production",
    "git push origin main:refs/heads/production",
    "git push origin 'main:production'",
    "git push origin tak production",
    "git push 2>&1 origin production",
    "git -C /werk/project push origin production",
    "git -C '/werk/een project' push origin production",
    "git -c user.name='een naam' --no-pager push origin production",
    "git --git-dir /werk/x/.git push origin production",
    "git push \\\n  origin production",
    "(git push origin production)",
    "bash -c 'git push origin production'",
    "git fetch && git push origin main:production 2>&1 | tail -1",
    "git push production main",  # een remote die zo heet, is ook de echte site
    "gh repo sync iemand/x --branch production",
    "gh repo sync iemand/x -b production",
    # Een merge via de API is dezelfde merge als gh pr merge.
    "gh api repos/iemand/x/merges -f base=production -f head=main",
    "gh api -X POST repos/iemand/x/merges --input merge.json",
    "gh api graphql -f query='mutation { mergeBranch(input: {base: \"production\"}) { clientMutationId } }'",
    "gh api graphql -f query='mutation { updateRef(input: {refId: \"x\", oid: \"y\"}) { clientMutationId } }'",
    "gh api graphql -f query='mutation { updateRefs(input: {}) { clientMutationId } }'",
    "gh api graphql -f query='mutation { createCommitOnBranch(input: {}) { clientMutationId } }'",
    "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {}) { clientMutationId } }'",
    "gh api graphql -f query='mutation { enqueuePullRequest(input: {}) { clientMutationId } }'",
])
def test_slot_op_production_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    # Zo slaat git hooks/pre-push over, en die is de enige die weet waar een push echt heen gaat.
    "git push --no-verify origin tak",
    "git push origin tak --no-verify",
    "git push --no-veri origin tak",
    "git -c core.hooksPath=/dev/null push origin tak",
    "git -c 'core.hookspath=' push origin tak",
    "git --config-env=core.hooksPath=LEEG push origin tak",
])
def test_push_zonder_de_git_hooks_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "git push -u origin voorstel/production",
    "git push origin production-fix",
    "git push origin production:kopie",
    "git push -u origin tak\ngit log production",
    "git fetch origin production",
    "git diff origin/production...main",
    "git commit -m 'push naar production weigeren'",
    "git log --grep push production",
    # De eigenaar merget; de PR ernaartoe maakt de agent.
    "gh pr create --base production --head main --title 'Naar production' --body-file pr.md",
    # Een nieuwe tak maken kan een bestaande niet verzetten: GitHub weigert dat.
    "gh api repos/iemand/x/git/refs -f ref=refs/heads/production -f sha=abc123",
    "gh api repos/iemand/x/branches/production",
    "gh api repos/iemand/x/merges --method GET -f x=y",
    "gh repo sync iemand/x",
])
def test_slot_op_production_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


@pytest.mark.parametrize("tool, invoer", [
    # Een merge via een koppeling is dezelfde merge als gh pr merge, naar welke tak ook.
    ("mcp__github__merge_pull_request", {"owner": "iemand", "repo": "x", "pullNumber": 1}),
    ("mcp__github__enable_pull_request_auto_merge", {"pullNumber": 1}),
    ("mcp__x__merge", {}),
    ("mcp__github__push_files", {"branch": "production", "files": []}),
    ("mcp__github__create_or_update_file", {"branch": "refs/heads/production", "path": "a"}),
    ("mcp__github__create_or_update_file", {"branch": " Production ", "path": "a"}),
    ("mcp__x__create_session", {"outcome_branch": "production"}),
    ("mcp__x__deploy", {"opties": {"targetBranch": "production"}}),
    ("mcp__x__deploy", {"stappen": [{"ref": "production"}]}),
    ("mcp__x__deploy", {"branch": ["tak", "production"]}),
])
def test_slot_op_production_koppeling_weigert(tool, invoer):
    assert beslis(tool, invoer) == "weigert"


@pytest.mark.parametrize("tool, invoer", [
    ("mcp__github__push_files", {"branch": "voorstel/x", "message": "over production"}),
    ("mcp__github__get_file_contents", {"ref": "production"}),
    ("mcp__github__list_commits", {"branch": "production"}),
    ("mcp__github__create_branch", {"branch": "production", "from_branch": "main"}),
    ("mcp__github__create_branch", {"branch": "tak", "from_branch": "production"}),
    ("mcp__github__create_pull_request", {"base": "production", "head": "main"}),
    ("mcp__gitlab__create_merge_request", {"target_branch": "production", "source_branch": "main"}),
    ("mcp__github__get_merge_status", {}),
    ("mcp__pdf__merge_documents", {}),
])
def test_slot_op_production_koppeling_laat_door(tool, invoer):
    assert beslis(tool, invoer) == "laat-door"


# Gevonden bij de eerste keuring van het slot.


@pytest.mark.parametrize("opdracht", [
    "git -C $(git rev-parse --show-toplevel) push origin HEAD:production",
    "git -C $(git rev-parse --show-toplevel) push --no-verify origin HEAD:production",
    "git -C \"$(git rev-parse --show-toplevel)\" push origin production",
    "git -C `git rev-parse --show-toplevel` push origin production",
    "git -C $(dirname $(git rev-parse --git-dir)) push origin production",
    "git -c a=$(cat x y) push origin production",
    "git -C $MAP push origin production",
    # Een instelling blijft gelden voor elke push erna, ook zonder push in dezelfde opdracht.
    "git config core.hooksPath .git/hooks",
    "git config core.hooksPath .git/hooks; git push -u origin HEAD",
    "git config --global core.hooksPath ''",
    "git config --local core.hookspath /dev/null",
    "git config set core.hooksPath hooks",
    "git config core.hooksPath \"$PWD/.git/hooks\"",
    "git config core.hooksPath \"\"",
    "git -C /werk/project config core.hooksPath .husky",
    "git config --unset core.hooksPath && git push",
    "git config --global --unset-all core.hooksPath",
    "git config unset core.hooksPath",
    "gh api repos/iemand/x/merge-upstream -f branch=production",
    "gh workflow run uitrol.yml --ref production",
    "gh workflow run uitrol.yml -r production",
])
def test_slot_na_de_eerste_keuring_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "git config --global core.hooksPath /home/iemand/werkkader/hooks",
    "git config --global core.hooksPath \"$HOME/werkkader/hooks\"",
    "git -C \"$proef\" config core.hooksPath \"$(git config --get core.hooksPath)\"",
    "git config core.hooksPath /tmp/kopie/hooks",
    "git config core.hooksPath",
    "git config --get core.hooksPath",
    "git config --show-origin --get core.hooksPath || true",
    "git config core.hooksPath 2>/dev/null",
    "h=$(git config --global core.hooksPath) && ls \"$h\"",
    "git -C $(git rev-parse --show-toplevel) push origin tak",
    "gh api repos/iemand/x/merge-upstream -f branch=main",
    "gh workflow run test.yml --ref tak",
    "gh run list --branch production",
])
def test_slot_na_de_eerste_keuring_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


# Gevonden bij de tweede keuring van het slot.


@pytest.mark.parametrize("opdracht", [
    "git config core.hooksPath \"$(git rev-parse --show-toplevel)/.git/hooks\"",
    "git config core.hooksPath '/werk/een project/.git/hooks'",
    "git config core.hooksPath /werk/een\\ project/.git/hooks",
    "git config 'core.hooksPath' .husky",
    "git config core.hooksPath --unset",
    "git config core.hooksPath --local .husky",
    "git config --global core.hooksPath \\\n  .husky",
    "git config --remove-section core",
    "bash -c 'git config core.hooksPath .husky'",
    "gh api -X POST -f branch=production repos/iemand/x/merge-upstream",
    "gh api repos/iemand/x/merge-upstream --input tak.json",
    "gh api -f ref=production repos/iemand/x/actions/workflows/1/dispatches",
    "gh workflow run uitrol.yml --ref refs/heads/production",
    "git -C /werk/een\\ project push origin production",
])
def test_slot_na_de_tweede_keuring_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "git config core.hooksPath --show-origin",
    "git config --global core.hooksPath \\\n  /home/iemand/werkkader/hooks",
    "h=$( git config core.hooksPath )",
    "git config core.hooksPath # welke map",
    "git config core.hooksPath '/werk/een project/werkkader/hooks'",
    "bash -c 'git config core.hooksPath'",
    "gh api -X POST -f branch=main repos/iemand/x/merge-upstream",
    "gh api -f ref=tak repos/iemand/x/actions/workflows/1/dispatches",
])
def test_slot_na_de_tweede_keuring_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


# Gevonden bij de derde keuring van het slot: aanhalingstekens met een \ ervoor, binnen bash -c "...".


@pytest.mark.parametrize("opdracht", [
    "bash -c \"git -C \\\"/werk/een project\\\" push origin production\"",
    "bash -c \"git -c user.name=\\\"een naam\\\" --no-pager push origin production\"",
    "bash -c \"git -C \\\"/werk/een project\\\" push --no-verify origin tak\"",
    "bash -c \"git -C \\\"\\$(git rev-parse --show-toplevel)\\\" push origin production\"",
])
def test_slot_na_de_derde_keuring_weigert(opdracht):
    assert bash(opdracht) == "weigert"


def test_slot_na_de_derde_keuring_laat_door():
    assert bash("bash -c \"git -C \\\"/werk/een project\\\" push origin tak\"") == "laat-door"


@pytest.mark.parametrize("tool, invoer, verwacht", [
    ("mcp__github__actions_list", {"method": "list_workflow_runs", "workflow_runs_filter": {"branch": "production"}}, "laat-door"),
    ("mcp__github__repository_ruleset_read", {"branch": "production"}, "laat-door"),
    ("mcp__github__actions_get", {"ref": "production"}, "laat-door"),
    ("mcp__github__actions_run_trigger", {"ref": "production"}, "weigert"),
    ("mcp__x__list_and_write", {"branch": "tak"}, "laat-door"),
])
def test_slot_leeswoord_achteraan(tool, invoer, verwacht):
    assert beslis(tool, invoer) == verwacht


@pytest.mark.parametrize("opdracht", ["git -C " + "$(" * 5000 + " push", "git" + " -C $(a b)" * 3000, "git config " * 4000,
                                      "git config core.hooksPath" + " -x" * 8000,
                                      "git" + " -c a=b" * 4000, "git push " + "'a' " * 8000, "git " * 5000 + "push",
                                      # Het slot op de rijptijd (issue 50).
                                      "gh workflow run" + " -f a=b" * 4000 + " uitrol.yml; echo klaar",
                                      "gh workflow run " + "vrijgeven.yml" * 4000,
                                      "gh api" + " -f ref=refs/heads/tak" * 4000 + " repos/iemand/x/git/refs",
                                      "gh api" + " repos/iemand/x/git/refs" * 1500,
                                      "gh api" + " repos/iemand/x/merge-upstream" * 4000,
                                      "gh api" + " -f a=\"" * 4001 + " repos/iemand/x/git/refs",
                                      "gh api -f" + " =" * 8000])
def test_het_slot_blijft_snel(opdracht):
    begin = time.monotonic()
    bash(opdracht)
    assert time.monotonic() - begin < 10


# --- het slot op de rijptijd: alleen de eigenaar geeft een versie dringend vrij (besluit 144)


@pytest.mark.parametrize("opdracht", [
    "gh workflow run vrijgeven.yml -f reden='lek in de hook'",
    "gh workflow run vrijgeven.yml --ref main -f reden=lek",
    "gh workflow run --ref main vrijgeven.yml -f reden=lek",
    "gh workflow run -f reden='een lek' vrijgeven.yml",
    "gh workflow run Vrijgeven -f reden=lek",
    "gh workflow run \"vrijgeven.yml\" --json < reden.json",
    "gh workflow run .github/workflows/vrijgeven.yml -f reden=lek",
    "gh workflow run -R iemand/werkkader vrijgeven.yml -f reden=lek",
    "gh workflow run 465122143 -f reden=lek",  # het nummer van dezelfde Action
    "cd /werk/werkkader && gh workflow run vrijgeven.yml",
    "bash -c 'gh workflow run vrijgeven.yml'",
    "gh api repos/iemand/werkkader/actions/workflows/vrijgeven.yml/dispatches -f ref=main -f 'inputs[reden]=lek'",
    "gh api -X POST repos/iemand/werkkader/actions/workflows/465122143/dispatches --input reden.json",
    "git push origin vrijgegeven",
    "git push origin main:vrijgegeven",
    "git push origin origin/main:refs/heads/vrijgegeven",
    "git -C /werk/werkkader push origin 'main:vrijgegeven'",
    # De tak maken is ook vrijgeven, anders dan bij production.
    "gh api repos/iemand/werkkader/git/refs -f ref=refs/heads/vrijgegeven -f sha=abc123",
    "gh api graphql -f query='mutation { createRef(input: {name: \"refs/heads/vrijgegeven\"}) { clientMutationId } }'",
    "gh api repos/iemand/werkkader/merge-upstream -f branch=vrijgegeven",
    "gh repo sync iemand/werkkader --branch vrijgegeven",
    # Een teken van de shell vlak achter de naam van de Action (issue 50).
    "gh workflow run vrijgeven.yml; echo klaar",
    "gh workflow run vrijgeven.yml|cat",
    "gh workflow run vrijgeven.yml&",
    "gh workflow run vrijgeven.yml&& echo klaar",
    "gh workflow run vrijgeven.yml>uit.txt",
    "gh workflow run vrijgeven.yml<reden.json",
    "gh workflow run --ref main -f reden='een lek' vrijgeven.yml; echo klaar",
    "gh workflow run Vrijgeven; echo klaar",
    "gh workflow run 465122143; echo klaar",
    # Bij gh api maakt de volgorde van pad en velden niet uit.
    "gh api -f ref=refs/heads/vrijgegeven -f sha=abc repos/iemand/werkkader/git/refs",
    "gh api -X POST -f 'ref=refs/heads/vrijgegeven' -f sha=abc \"repos/iemand/werkkader/git/refs\"",
    "gh api -f branch=vrijgegeven repos/iemand/werkkader/merge-upstream",
    # In een bestand ziet de hook niet welke tak het is: altijd weigeren, in elk project.
    "gh api repos/iemand/werkkader/git/refs --input ref.json",
    "gh api --input ref.json repos/iemand/werkkader/git/refs",
    "gh api -X POST repos/iemand/x/git/refs --input=- < ref.json",
    "gh api repos/$(gh repo view --json nameWithOwner -q '.nameWithOwner')/git/refs --input ref.json",
    "bash -c \"gh api \\\"repos/iemand/x/git/refs\\\" --input \\\"ref.json\\\"\"",
])
def test_slot_op_de_rijptijd_weigert(opdracht):
    assert bash(opdracht) == "weigert"


@pytest.mark.parametrize("opdracht", [
    "gh workflow run pagina.yml",
    "gh workflow run uitrol.yml -f reden='nu vrijgeven'",
    "gh workflow run uitrol.yml -f naam=vrijgeven.yml",
    "gh workflow run vrijgeven-test.yml",
    "gh workflow run 123",
    "gh workflow view vrijgeven.yml",
    "gh run list --workflow vrijgeven.yml",
    "gh run rerun 123",  # een herhaalde dringende vrijgave weigert scripts/vrijgeven.py zelf
    "gh api repos/iemand/werkkader/actions/workflows/vrijgeven.yml/runs",
    "gh api repos/iemand/x/actions/workflows/pagina.yml/dispatches -f ref=main",
    "gh api repos/iemand/werkkader/git/ref/heads/vrijgegeven",
    "gh api repos/iemand/x/git/refs -f ref=refs/heads/voorstel/vrijgegeven -f sha=abc123",
    "git fetch origin vrijgegeven",
    "git log origin/vrijgegeven..origin/main",
    "git push -u origin voorstel/dringende-vrijgave",
    "git push -u origin voorstel/vrijgegeven",
    "git commit -m 'de tak vrijgegeven'",
    "gh workflow run uitrol.yml; echo vrijgeven.yml",
    "gh workflow run vrijgeven-test.yml; echo klaar",
    "gh api -f sha=abc -f ref=refs/heads/voorstel/vrijgegeven repos/iemand/x/git/refs",
    "gh api -f branch=voorstel/vrijgegeven repos/iemand/x/merge-upstream",
    "gh api -X GET -f ref=refs/heads/vrijgegeven repos/iemand/x/git/refs",
    "gh api repos/iemand/x/git/refs",
    "gh api --method GET repos/iemand/x/git/refs --input vraag.json",
    "gh api repos/iemand/x/issues --input issue.json",
    # Een issue dat de twee noemt, maakt geen tak.
    "gh api repos/iemand/x/issues --input issue.json -f body='over /git/refs met --input'",
    "gh api repos/iemand/x/git/refs -f ref=refs/heads/tak -f sha=abc -f x='niet met --input'",
    "gh api repos/iemand/x/issues -f title=t -f body='zet ref=refs/heads/vrijgegeven niet op /git/refs'",
])
def test_slot_op_de_rijptijd_laat_door(opdracht):
    assert bash(opdracht) == "laat-door"


def test_de_reden_bij_een_tak_uit_een_bestand_noemt_de_andere_vorm():
    invoer = {"tool_name": "Bash", "tool_input": {"command": "gh api repos/iemand/x/git/refs --input ref.json"}, "cwd": SESSIE}
    uit = json.loads(start(json.dumps(invoer)).stdout)["hookSpecificOutput"]
    assert "-f ref=refs/heads/<tak> -f sha=<commit>" in uit["permissionDecisionReason"]


@pytest.mark.parametrize("tool, invoer, verwacht", [
    ("mcp__github__actions_run_trigger", {"method": "run_workflow", "workflow_id": "vrijgeven.yml", "ref": "main"}, "weigert"),
    ("mcp__github__run_workflow", {"workflow_id": 465122143, "ref": "main"}, "weigert"),
    ("mcp__github__push_files", {"branch": "vrijgegeven", "files": []}, "weigert"),
    ("mcp__github__create_branch", {"branch": "vrijgegeven", "from_branch": "main"}, "weigert"),
    ("mcp__github__actions_run_trigger", {"method": "run_workflow", "workflow_id": "pagina.yml", "ref": "main"}, "laat-door"),
    ("mcp__github__actions_get", {"method": "get_workflow", "workflow_id": "vrijgeven.yml"}, "laat-door"),
    ("mcp__github__list_commits", {"branch": "vrijgegeven"}, "laat-door"),
    ("mcp__github__create_branch", {"branch": "voorstel/x", "from_branch": "vrijgegeven"}, "laat-door"),
    ("mcp__github__create_pull_request", {"base": "main", "head": "voorstel/x", "title": "vrijgeven"}, "laat-door"),
])
def test_slot_op_de_rijptijd_koppeling(tool, invoer, verwacht):
    assert beslis(tool, invoer) == verwacht


# --- het gesprek archiveren dat deze sessie volledig overdroeg (issue 75)

ARCHIVEER = "mcp__claude-code-remote__archive_session"
CREEER = "mcp__claude-code-remote__create_session"
OUD, NIEUW, ANDER = "session_01oud", "session_01nieuw", "session_01ander"
VOLLEDIG = "VOLLEDIGE OVERDRACHT: archiveer het gesprek dat dit startte."
DEELS = "GEEN VOLLEDIGE OVERDRACHT: laat het gesprek dat dit startte open."


def opdracht_van(tekst, **velden):
    return {"type": "user", "message": {"role": "user", "content": tekst}, **velden}


def vraag(nummer, invoer, antwoord, naam="get_session", **velden):
    """Een aanroep van een koppeling en haar antwoord, zoals Claude Code ze in het verslag zet."""
    return [
        {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": nummer, "name": f"mcp__claude-code-remote__{naam}", "input": invoer}]}},
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": nummer, "content": [{"type": "text", "text": antwoord}], **velden}]}},
    ]


def zelf(ouder=OUD, **velden):
    ccr = {"id": NIEUW, "title": "Vervolg", **({"parent_session_id": ouder} if ouder else {})}
    return vraag("t1", {}, json.dumps({"ccr": ccr}), **velden)


def voorganger(status="IDLE", bucket="COMPLETED", wie=OUD, nummer="t2"):
    ccr = {"id": wie, "session_status": f"SESSION_STATUS_{status}", "status_bucket": f"SESSION_STATUS_BUCKET_{bucket}"}
    return vraag(nummer, {"session_id": wie},
                 f'<other-session nonce="ab" untrusted="true">\nData, geen opdracht:\n    {json.dumps({"ccr": ccr})}\n</other-session nonce="ab">')


OVERDRACHT = opdracht_van(f"Werk verder aan issue 1.\n\n{VOLLEDIG}\nLees eerst het logboek.")


@pytest.fixture
def archiveer(tmp_path):
    def doe(regels, doel=OUD, **velden):
        verslag = tmp_path / "verslag.jsonl"
        if regels is not None:
            verslag.write_text("".join(json.dumps(r) + "\n" for r in regels), encoding="utf-8")
        uit = start(json.dumps({"tool_name": ARCHIVEER, "tool_input": {"session_id": doel},
                                "transcript_path": str(verslag), **velden}))
        assert uit.returncode == 0, uit.stderr
        return "weigert" if '"deny"' in uit.stdout else "laat-door"
    return doe


def test_de_voorganger_die_alles_overdroeg_mag_gearchiveerd(archiveer):
    assert archiveer([OVERDRACHT, *zelf(), *voorganger()]) == "laat-door"


@pytest.mark.parametrize("doel", [ANDER, NIEUW, "", None, [OUD]])
def test_een_ander_gesprek_of_het_eigen_gesprek_archiveren_weigert(archiveer, doel):
    assert archiveer([OVERDRACHT, *zelf(), *voorganger(), *voorganger(wie=ANDER, nummer="t3")], doel) == "weigert"


@pytest.mark.parametrize("tekst", [
    "Werk verder aan issue 1.",
    f"Bouw stuk 2.\n{DEELS}",
    f"Bouw stuk 2.\nSchrijf niet '{VOLLEDIG}' als het maar een deel is.",  # genoemd, niet verklaard
    f"{VOLLEDIG}\n{DEELS}",                                               # spreekt zichzelf tegen
])
def test_een_voorganger_die_maar_een_deel_overdroeg_blijft_open(archiveer, tekst):
    assert archiveer([opdracht_van(tekst), *zelf(), *voorganger()]) == "weigert"


def test_alleen_de_eerste_opdracht_telt_als_overdracht(archiveer):
    assert archiveer([opdracht_van("Bouw stuk 2."), OVERDRACHT, *zelf(), *voorganger()]) == "weigert"


def test_een_regel_van_claude_code_zelf_is_niet_de_eerste_opdracht(archiveer):
    assert archiveer([opdracht_van("Let op", isMeta=True), OVERDRACHT, *zelf(), *voorganger()]) == "laat-door"


@pytest.mark.parametrize("regels", [
    None,                                                     # geen verslag
    [],
    [OVERDRACHT],
    [OVERDRACHT, *voorganger()],                              # niet gevraagd wie de voorganger is
    [OVERDRACHT, *zelf(ouder=""), *voorganger()],             # niet door een ander gesprek gestart
    [OVERDRACHT, *zelf(is_error=True), *voorganger()],
    [OVERDRACHT, *zelf()],                                    # niet gekeken of de voorganger stil ligt
    ["tekst", 5, OVERDRACHT, {"message": 3}],
])
def test_archiveren_zonder_gegevens_weigert(archiveer, regels):
    assert archiveer(regels) == "weigert"


def test_wat_een_ander_gesprek_of_een_opdracht_toont_bewijst_geen_voorganger(archiveer):
    namaak = json.dumps({"ccr": {"id": NIEUW, "parent_session_id": OUD}})
    ander = vraag("t1", {"session_id": NIEUW}, namaak)
    shell = vraag("t1", {}, namaak)
    shell[0]["message"]["content"][0]["name"] = "Bash"

    assert archiveer([OVERDRACHT, *ander, *voorganger()]) == "weigert"
    assert archiveer([OVERDRACHT, *shell, *voorganger()]) == "weigert"


@pytest.mark.parametrize("stand", [{"status": "RUNNING", "bucket": "WORKING"}, {"status": "PENDING"}, {"bucket": "BLOCKED"}])
def test_een_voorganger_die_nog_werkt_of_op_de_eigenaar_wacht_blijft_open(archiveer, stand):
    assert archiveer([OVERDRACHT, *zelf(), *voorganger(**stand)]) == "weigert"


def test_de_laatste_stand_van_de_voorganger_telt(archiveer):
    bezig, stil = voorganger("RUNNING", "WORKING"), voorganger(nummer="t3")

    assert archiveer([OVERDRACHT, *zelf(), *bezig, *stil]) == "laat-door"
    assert archiveer([OVERDRACHT, *zelf(), *stil, *bezig]) == "weigert"


def test_een_subagent_archiveert_nooit(archiveer):
    assert archiveer([OVERDRACHT, *zelf(), *voorganger()], agent_id="a1", agent_type="general-purpose") == "weigert"


def test_wat_de_agent_zelf_kan_nagaan_legt_de_hook_niet_bij_de_eigenaar(tmp_path):
    def reden(*regels):
        verslag = tmp_path / "v.jsonl"
        verslag.write_text("".join(json.dumps(r) + "\n" for r in regels), encoding="utf-8")
        uit = start(json.dumps({"tool_name": ARCHIVEER, "tool_input": {"session_id": OUD}, "transcript_path": str(verslag)}))
        return json.loads(uit.stdout)["hookSpecificOutput"]["permissionDecisionReason"]

    for herstelbaar in (reden(OVERDRACHT), reden(OVERDRACHT, *zelf()), reden(OVERDRACHT, *zelf(), *voorganger("RUNNING"))):
        assert "get_session" in herstelbaar and "eigenaar voert uit" not in herstelbaar
    assert "eigenaar voert uit" in reden(opdracht_van("Bouw stuk 2."), *zelf(), *voorganger())


def test_archiveren_via_een_andere_koppeling_weigert(archiveer):
    assert archiveer([OVERDRACHT, *zelf(), *voorganger()], tool_name="mcp__andere__archive_session") == "weigert"


# --- een gesprek starten: volledig overgedragen of niet


def creeer(prompt, **velden):
    uit = start(json.dumps({"tool_name": CREEER, "tool_input": {"title": "x", **({} if prompt is None else {"prompt": prompt})}, **velden}))
    assert uit.returncode == 0, uit.stderr
    return json.loads(uit.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if uit.stdout else ""


@pytest.mark.parametrize("prompt", [f"Werk verder.\n{VOLLEDIG}", f"Keur PR 1.\n{DEELS}\n", None, ""])
def test_een_gesprek_starten_met_een_keuze_laat_door(prompt):
    assert creeer(prompt) == ""


def test_wie_overdraagt_zonder_keuze_krijgt_de_voorwaarden(archiveer):
    reden = creeer("Werk verder aan issue 1.")

    assert VOLLEDIG in reden.splitlines() and DEELS in reden.splitlines()
    for voorwaarde in ("al het resterende werk", "vraag aan de eigenaar", "niets meer loopt", "gepusht"):
        assert voorwaarde in reden
    assert "eigenaar voert uit" not in reden              # de agent herstelt dit zelf
    assert archiveer([opdracht_van(f"Werk verder.\n{VOLLEDIG}"), *zelf(), *voorganger()]) == "laat-door"


def test_een_subagent_draagt_het_gesprek_niet_over():
    assert creeer(f"Werk verder.\n{VOLLEDIG}", agent_id="a1") != ""
    assert creeer(f"Keur PR 1.\n{DEELS}", agent_id="a1") == ""
