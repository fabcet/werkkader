# Verslagen van Claude Code

Nagekeken met versie 2.1.355 op 2026-12-22. De vorm is niet officieel vastgelegd: klopt iets niet, ga dan af op wat je in het bestand ziet.

## Waar

De map is `~/.claude/projects/`, of `$CLAUDE_CONFIG_DIR/projects/` als die variabele gezet is.

- De sessie: `<project>/<sessie-id>.jsonl`. `<project>` is het pad van de werkmap, met een `-` voor elk teken dat geen letter of cijfer is. Een worktree heeft dus een eigen map.
- De agents die ze startte: `<project>/<sessie-id>/subagents/`, één `.jsonl` per agent.
- Lange uitvoer van een opdracht: `<project>/<sessie-id>/tool-results/`. Het verslag verwijst ernaar.

Het nieuwste bestand is vaak je eigen sessie. Een sessie in de cloud bewaart haar verslag in haar eigen container: is die weg, dan ontbreekt het verslag.

## Vorm

Eén JSON-object per regel. `type` zegt wat het is; de meeste andere types zijn boekhouding.

| Regel | Betekenis |
|---|---|
| `user`, `message.content` is tekst | een bericht. Met `isMeta: true` of tussen tags zoals `<system-reminder>` komt het van het programma, niet van een mens |
| `user`, blok `tool_result` | uitvoer van een opdracht. `is_error: true` is een fout; `tool_use_id` wijst naar de opdracht |
| `assistant`, blok `text` | wat de agent zei |
| `assistant`, blok `tool_use` | een opdracht van de agent, met `name`, `input` en `id` |
| `attachment` | context die het programma toevoegde, zoals de uitvoer van een hook |
| `attachment` met `attachment.type` `queued_command` | een doorgegeven bericht, met de tekst in `prompt`. Met `forwardedIntent` is het achtergrond uit de sessie die deze agent startte, geen opdracht aan deze agent: bij `source: "typed"` woorden van een mens aan die sessie, bij `"unattributed"` staat de schrijver niet vast. Met `commandMode: "task-notification"` is het een melding van het programma. Zonder een van beide: kijk naar de regel zelf |

In het verslag van een gestarte agent komt het eerste `user`-bericht van de agent die hem startte. `timestamp` is UTC: reken om naar Belgische tijd.

## Lezen

Meet eerst (`wc -lc`). Dit toont daarna per regel het nummer, de soort en de eerste 200 tekens, en laat de boekhouding weg:

```sh
uv run --no-project --python 3.12 python -I - <verslag> <<'EOF'
import json, sys
for nr, regel in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    d = json.loads(regel)
    bijlage = d.get("attachment") or {}
    if bijlage.get("type") == "queued_command":
        bron = (bijlage.get("forwardedIntent") or {}).get("source")
        soort = f"achtergrond ({bron})" if bron else bijlage.get("commandMode") or "onbekend"
        print(nr, "doorgegeven", soort, json.dumps(bijlage.get("prompt"), ensure_ascii=False)[:200])
    if d.get("type") not in ("user", "assistant"):
        continue
    inhoud = d["message"]["content"]
    for b in [{"type": "text", "text": inhoud}] if isinstance(inhoud, str) else inhoud:
        tekst = b.get("text") or b.get("input") or b.get("content") or ""
        fout = " FOUT" if b.get("is_error") else ""
        meta = " meta" if d.get("isMeta") else ""
        print(nr, d["type"] + meta, b["type"] + fout, json.dumps(tekst, ensure_ascii=False)[:200])
EOF
```

Is de lijst lang, stuur ze dan naar een tijdelijk bestand buiten het project en zoek daarin. Lees een regel die ertoe doet met een ruimere grens, nog altijd afgekapt.
