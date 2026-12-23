#!/bin/sh
# SessionStart- en PreCompact-hook van de plugin werkkader (hooks/hooks.json): houdt de geheugensteun van een gesprek in
# de context als het zichzelf samenvat (besluit 146). De tekst staat in scripts/geheugensteun.py. Faalt open.
uv=${UV:-$HOME/.local/bin/uv}
[ -x "$uv" ] || exit 0
"$uv" run --no-project --python 3.12 python "${0%/*}/../scripts/geheugensteun.py"
exit 0
