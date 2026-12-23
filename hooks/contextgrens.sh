#!/bin/sh
# PostToolBatch-hook van de plugin werkkader (hooks/hooks.json): meldt een sessie of agent dat hij de grens op de
# context haalt (besluit 145). Met `begrenzen` is het de PostToolUse-hook, die uitvoer achterhoudt die de beurt over de
# bovengrens zou duwen (besluit 146). Het meten staat in scripts/context.py. Faalt open: zonder meting gaat het werk door.
uv=${UV:-$HOME/.local/bin/uv}
[ -x "$uv" ] || exit 0
[ $# -gt 0 ] || set -- melden
"$uv" run --no-project --python 3.12 python "${0%/*}/../scripts/context.py" "$@"
exit 0
