#!/bin/sh
# Start een werkplek: plugins en git-hooks klaarzetten, daarna Remote Control vanuit het repo.
#   WERKPLEK_REPO        het repo van de werkplek (standaard de clone waar dit script staat)
#   WERKPLEK_NAAM        de naam in de app (standaard de mapnaam van het repo)
#   WERKPLEK_CAPACITEIT  hoeveel sessies tegelijk (standaard 4)
# Zonder ~/.werkplek-klaar of zonder .git in het repo wacht het script, zodat de setup in de container kan.
set -u
werkkader=$(cd "$(dirname "$0")/.." && pwd) || exit 1
repo=${WERKPLEK_REPO:-$werkkader}
naam=${WERKPLEK_NAAM:-$(basename "$repo")}
capaciteit=${WERKPLEK_CAPACITEIT:-4}

# .git is een bestand in een worktree, een map in een gewone clone.
if [ ! -e "$HOME/.werkplek-klaar" ] || [ ! -e "$repo/.git" ]; then
  echo "werkplek: setup niet klaar"
  exec sleep infinity
fi

# Een plugin die niet lukt houdt de werkplek niet tegen: zonder Remote Control kan niemand het herstellen.
# De kanarie neemt de catalogus van GitHub, elke andere werkplek die van de clone (besluit 143).
catalogus=$werkkader
[ "$(git config --global --type=bool werkkader.kanarie)" = true ] && catalogus=fabcet/werkkader
geinstalleerd=$(claude plugin list --json </dev/null)
for plugin in werkkader mattpocock-skills caveman; do
  if printf '%s\n' "$geinstalleerd" | grep -Eq "\"id\": *\"$plugin@werkkader\""; then continue; fi
  # Toevoegen van een catalogus die er al is, verandert niets.
  claude plugin marketplace add "$catalogus" </dev/null \
    && claude plugin install "$plugin@werkkader" </dev/null \
    || echo "werkplek: plugin $plugin niet geinstalleerd" >&2
done

# Zonder hooks geen controle op geheimen en namen: dan start de werkplek niet.
git config --global core.hooksPath "$werkkader/hooks" || exit 1

cd "$repo" || exit 1
exec claude remote-control --spawn worktree --name "$naam" --capacity "$capaciteit"
