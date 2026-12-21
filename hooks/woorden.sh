# Gedeeld door pre-commit en commit-msg, met `. "$hooks/woorden.sh"`: de aanroeper zet eerst $hooks (de map
# van de hooks). Zet werkkader, uv en woorden, en de functie woordcontrole.
# De lijsten staan buiten git, per werkplek, in $WERKKADER_WOORDEN
# (standaard ~/.config/werkkader/woorden):
#   alle      verplicht: geldt in elke repo.
#   <repo>    optioneel: geldt alleen in de repo met die naam (de naam uit de url van origin, zonder .git).
werkkader=$(cd "$hooks/.." && pwd) || return 1
uv=${UV:-$HOME/.local/bin/uv}
woorden=${WERKKADER_WOORDEN:-$HOME/.config/werkkader/woorden}

# Leest de tekst op stdin. Het woord zelf komt nooit in de uitvoer: die kan in een log of bij de API belanden.
woordcontrole() {
  lijsten="$woorden/alle"
  repo=$(basename "$(git remote get-url origin 2>/dev/null)" .git)
  if [ -n "$repo" ] && [ -f "$woorden/$repo" ]; then lijsten="$lijsten:$woorden/$repo"; fi
  VERBODEN_WOORDEN=$lijsten "$uv" run --no-project --python 3.12 python "$werkkader/scripts/woordcontrole.py"
  status=$?
  if [ "$status" -eq 1 ]; then
    echo "$1: verboden woord (een naam). Gebruik de rol. Geen commit." >&2
    return 1
  fi
  if [ "$status" -ne 0 ]; then
    echo "$1: woordcontrole faalde ($status). Zonder controle geen commit." >&2
    return 1
  fi
}
