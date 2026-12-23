#!/bin/sh
# SessionStart-hook van de plugin werkkader (hooks/hooks.json), alleen actief met WERKKADER_BIJWERKEN=1.
# Zet de worktree van de sessie op de laatste origin/main, dan de clone van werkkader op deze werkplek, en werkt
# daarna de catalogus en de plugins bij.
# De kanarie volgt de nieuwste main van werkkader, elke andere werkplek de tak `vrijgegeven` (scripts/vrijgeven.py).
# Een stap die mislukt geeft hoogstens één regel. Altijd exit 0: de sessie gaat gewoon door.
[ "${WERKKADER_BIJWERKEN:-}" = 1 ] || exit 0
export GIT_TERMINAL_PROMPT=0

# kort <opdracht...>: hoogstens 30 seconden, zonder uitvoer.
# Negen keer 30 seconden (zoveel stappen heeft een werkplek die geen kanarie is) blijft onder de timeout in hooks.json.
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
# De plugins van de kanarie gaan wel verder; die van een andere werkplek volgen de clone en blijven dus ook staan.
kloon_blijft() {
  commit=$(git -C "$kloon" rev-parse --short HEAD 2>/dev/null) || commit=onbekend
  melding="werkkader: clone $kloon niet bijgewerkt ($1), de git-hooks draaien op $commit"
  [ "$kanarie" = true ] && return 0
  echo "$melding"
  exit 0
}

# zoek_kloon: de clone is de map boven core.hooksPath. Faalt als er geen clone van werkkader is.
zoek_kloon() {
  hooks=$(git config --global --type=path core.hooksPath 2>/dev/null) || return 1
  kloon=$(dirname "$hooks")
  grep -Eq '"name": *"werkkader"' "$kloon/.claude-plugin/plugin.json" 2>/dev/null || return 1
  [ -e "$kloon/.git" ] || return 1
}

# De werkplek van het werkkader zelf bouwt op main en volgt dus main: daar hoort de sessie bij de clone.
is_kanarie() {
  [ "$(git config --global --type=bool werkkader.kanarie 2>/dev/null)" = true ] && return 0
  [ -n "$kloon" ] || return 1
  gedeeld=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || return 1
  [ "$gedeeld" = "$(git -C "$kloon" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)" ]
}

# De git-hooks draaien uit de clone, dus die gaat mee: alleen op main, alleen fast-forward.
werk_kloon_bij() {
  git -C "$kloon" rev-parse --git-dir >/dev/null 2>&1 || { kloon_blijft "git kan ze niet lezen"; return; }
  [ "$(git -C "$kloon" symbolic-ref --short HEAD 2>/dev/null)" = main ] || { kloon_blijft "staat niet op main"; return; }
  kort git -C "$kloon" fetch origin || { kloon_blijft "git fetch"; return; }
  # Nooit stil terugvallen op main: zonder vrijgegeven versie blijft de werkplek waar ze is.
  git -C "$kloon" rev-parse -q --verify "origin/$tak" >/dev/null 2>&1 || { kloon_blijft "nog geen vrijgegeven versie"; return; }
  # --no-autostash: ook met merge.autoStash in de git-config wordt er nooit gestasht.
  # Staat de clone al verder dan de tak, dan doet de merge niets.
  kort git -C "$kloon" merge --ff-only --no-autostash "origin/$tak" || kloon_blijft "git merge --ff-only"
}

# plugin_staat_verder: de plugin is nieuwer dan de clone, bijvoorbeeld van voor de rijptijd. Dan niet achteruit.
plugin_staat_verder() {
  versie=$(timeout 30 claude plugin list --json </dev/null 2>/dev/null | tr -d '\n' \
    | sed -n 's/.*"id": *"werkkader@werkkader"[^}]*"version": *"\([0-9a-f]\{7,40\}\)".*/\1/p')
  [ -n "$versie" ] && ! git -C "$kloon" merge-base --is-ancestor "$versie" HEAD 2>/dev/null \
    && git -C "$kloon" merge-base --is-ancestor HEAD "$versie" 2>/dev/null
}

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || stap "map van de sessie" false
stap "git fetch" git fetch origin
# Exit 1: de sessie heeft eigen commits, normaal bij hervatten. Dan geen merge, wel de catalogus en de plugins.
# Bij een andere fout proberen we de merge toch: die meldt dan wat er misloopt.
git merge-base --is-ancestor HEAD origin/main >/dev/null 2>&1
[ $? -eq 1 ] || stap "git merge --ff-only" git merge --ff-only origin/main

melding=""
kloon=""
zoek_kloon || kloon=""
# Leeg betekent: de map is zelf de clone, geen submap van een ander repo.
[ -z "$kloon" ] || [ -z "$(git -C "$kloon" rev-parse --show-prefix 2>/dev/null)" ] || kloon=""
kanarie=false
tak=vrijgegeven
if is_kanarie; then
  kanarie=true
  tak=main
elif [ -z "$kloon" ]; then
  echo "werkkader: geen clone van werkkader op deze werkplek, de plugins blijven zoals ze zijn"
  exit 0
fi
[ -z "$kloon" ] || werk_kloon_bij

if [ "$kanarie" = true ]; then
  stap "catalogus" claude plugin marketplace update werkkader
else
  plugin_staat_verder && exit 0
  # De catalogus is de clone zelf: zo hebben de plugins altijd dezelfde versie. Staat ze er al, dan verandert dit niets.
  stap "catalogus" claude plugin marketplace add "$kloon"
fi
stap "plugin werkkader" claude plugin update werkkader@werkkader
stap "plugin mattpocock-skills" claude plugin update mattpocock-skills@werkkader
# Eerst installeren: op een werkplek van voor caveman mislukt een update. Staat hij er al, dan doet install niets.
stap "plugin caveman" sh -c "claude plugin install caveman@werkkader && claude plugin update caveman@werkkader"
[ -z "$melding" ] || echo "$melding"
exit 0
