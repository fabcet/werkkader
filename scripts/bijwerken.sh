#!/bin/sh
# SessionStart-hook van de plugin werkkader (hooks/hooks.json), alleen actief met WERKKADER_BIJWERKEN=1.
# Zet de worktree van de sessie op de laatste origin/main en werkt de catalogus en de plugins bij,
# en daarna de clone van werkkader op deze werkplek.
# Stopt bij de eerste stap die mislukt, met precies één regel. Altijd exit 0: de sessie gaat gewoon door.
[ "${WERKKADER_BIJWERKEN:-}" = 1 ] || exit 0
export GIT_TERMINAL_PROMPT=0

# kort <opdracht...>: hoogstens 30 seconden, zonder uitvoer.
# Acht keer 30 seconden (zes stappen, en twee voor de clone) blijft onder de timeout in hooks.json.
kort() {
  timeout 30 "$@" </dev/null >/dev/null 2>&1
}

# stap <reden> <opdracht...>: de uitvoer van de opdracht zelf blijft weg, anders is het meer dan één regel.
stap() {
  reden=$1
  shift
  kort "$@" && return 0
  commit=$(git rev-parse --short HEAD 2>/dev/null) || commit=onbekend
  echo "werkkader: bijwerken mislukt ($reden), deze sessie werkt met $commit"
  exit 0
}

# kloon_blijft <reden>: de clone blijft zoals ze was. Noemt haar eigen commit, niet die van de sessie.
kloon_blijft() {
  commit=$(git -C "$kloon" rev-parse --short HEAD 2>/dev/null) || commit=onbekend
  echo "werkkader: clone $kloon niet bijgewerkt ($1), de git-hooks draaien op $commit"
  exit 0
}

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || stap "map van de sessie" false
stap "git fetch" git fetch origin
# Exit 1: de sessie heeft eigen commits, normaal bij hervatten. Dan geen merge, wel de catalogus en de plugins.
# Bij een andere fout proberen we de merge toch: die meldt dan wat er misloopt.
git merge-base --is-ancestor HEAD origin/main >/dev/null 2>&1
[ $? -eq 1 ] || stap "git merge --ff-only" git merge --ff-only origin/main
stap "catalogus" claude plugin marketplace update werkkader
stap "plugin werkkader" claude plugin update werkkader@werkkader
stap "plugin mattpocock-skills" claude plugin update mattpocock-skills@werkkader
# Eerst installeren: op een werkplek van voor caveman mislukt een update. Staat hij er al, dan doet install niets.
stap "plugin caveman" sh -c "claude plugin install caveman@werkkader && claude plugin update caveman@werkkader"

# De git-hooks draaien uit de clone van werkkader (core.hooksPath), dus die gaat mee: alleen op main, alleen fast-forward.
# Geen clone van werkkader (bijvoorbeeld in de cloud): niets te doen.
hooks=$(git config --global --type=path core.hooksPath 2>/dev/null) || exit 0
kloon=$(dirname "$hooks")
grep -Eq '"name": *"werkkader"' "$kloon/.claude-plugin/plugin.json" 2>/dev/null || exit 0
# Leeg betekent: de map is zelf de clone, geen submap van een ander repo.
prefix=$(git -C "$kloon" rev-parse --show-prefix 2>/dev/null) || {
  [ -e "$kloon/.git" ] || exit 0
  kloon_blijft "git kan ze niet lezen"
}
[ -z "$prefix" ] || exit 0
[ "$(git -C "$kloon" symbolic-ref --short HEAD 2>/dev/null)" = main ] || kloon_blijft "staat niet op main"
kort git -C "$kloon" fetch origin || kloon_blijft "git fetch"
# --no-autostash: ook met merge.autoStash in de git-config wordt er nooit gestasht.
kort git -C "$kloon" merge --ff-only --no-autostash origin/main || kloon_blijft "git merge --ff-only"
exit 0
