#!/bin/sh
# SessionStart-hook van de plugin werkkader (hooks/hooks.json), alleen actief met WERKKADER_BIJWERKEN=1.
# Zet de worktree van de sessie op de laatste origin/main en werkt de catalogus en de plugins bij.
# Stopt bij de eerste stap die mislukt, met precies één regel. Altijd exit 0: de sessie gaat gewoon door.
[ "${WERKKADER_BIJWERKEN:-}" = 1 ] || exit 0
export GIT_TERMINAL_PROMPT=0

# stap <reden> <opdracht...>: de uitvoer van de opdracht zelf blijft weg, anders is het meer dan één regel.
# Vijf stappen van hoogstens 30 seconden blijven onder de timeout in hooks.json.
stap() {
  reden=$1
  shift
  timeout 30 "$@" </dev/null >/dev/null 2>&1 && return 0
  commit=$(git rev-parse --short HEAD 2>/dev/null) || commit=onbekend
  echo "werkkader: bijwerken mislukt ($reden), deze sessie werkt met $commit"
  exit 0
}

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || stap "map van de sessie" false
stap "git fetch" git fetch origin
stap "git merge --ff-only" git merge --ff-only origin/main
stap "catalogus" claude plugin marketplace update werkkader
stap "plugin werkkader" claude plugin update werkkader@werkkader
stap "plugin mattpocock-skills" claude plugin update mattpocock-skills@werkkader
exit 0
