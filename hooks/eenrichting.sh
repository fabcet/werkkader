#!/bin/sh
# PreToolUse-hook van de plugin werkkader (hooks/hooks.json): weigert wat niet terug te draaien is.
# De regels staan in eenrichting.py. Faalt gesloten: geen Python of een fout in de controle is exit 2, en dan
# gaat de opdracht niet door. Elke andere exitcode dan 2 laat de opdracht wel door.
hier=${0%/*}

controle() {
  "$@" "$hier/eenrichting.py" && exit 0
  echo "eenrichting: controle faalde, opdracht geweigerd" >&2
  exit 2
}

for py in "$EENRICHTING_PYTHON" "$HOME"/.local/bin/python3.[0-9]* "$(command -v python3)"; do
  if [ -n "$py" ] && [ -x "$py" ]; then controle "$py"; fi
done
# Een werkplek met alleen uv: zoals de git-hooks.
uv=${UV:-$HOME/.local/bin/uv}
if [ -x "$uv" ]; then controle "$uv" run --no-project --python 3.12 python; fi
echo "eenrichting: geen Python gevonden, opdracht geweigerd" >&2
exit 2
