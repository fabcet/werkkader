#!/bin/bash
# Zet een werkplek in de cloud klaar. Het setup-script van de omgeving haalt werkkader op en start dit
# (docs/aansluiten.md). Verwacht de woordenlijst in ~/.config/werkkader/woorden/alle.
# Altijd exit 0: anders start de sessie niet en kan niemand zien wat er misging. De laatste regel van de log zegt of
# alles er staat; de skill aansluiten leest ze.
log=${WERKKADER_LOG:-/tmp/werkkader-setup.log}
exec > "$log" 2>&1
werkkader=$(cd "$(dirname "$0")/.." && pwd) || exit 0
bin=${WERKKADER_BIN:-/usr/local/bin}
export PATH="$bin:$HOME/.local/bin:$PATH"
mist=""

# probeer <naam> <opdracht...>: gaat door na een fout, en onthoudt wat er mist.
probeer() {
  naam=$1
  shift
  if "$@"; then echo "ok: $naam"; else echo "FOUT: $naam"; mist="$mist, $naam"; fi
}

lijst_gevuld() {
  grep -q '[[:alpha:]]' "$HOME/.config/werkkader/woorden/alle" && ! grep -q 'VUL HIER' "$HOME/.config/werkkader/woorden/alle"
}

# De git-hooks zoeken uv in ~/.local/bin.
zet_uv() {
  mkdir -p "$HOME/.local/bin"
  if [ ! -x "$HOME/.local/bin/uv" ]; then
    if command -v uv; then
      ln -s "$(command -v uv)" "$HOME/.local/bin/uv"
    else
      python3 -m pip install --quiet --user --break-system-packages uv==0.13.13
    fi
  fi
  # Haalt Python nu al op, zodat de eerste commit er niet op wacht.
  "$HOME/.local/bin/uv" run --no-project --python 3.12 python -c ""
}

zet_gitleaks() {
  command -v gitleaks && return 0
  [ "$(uname -m)" = x86_64 ] || return 1
  versie=8.30.1
  som=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
  map=$(mktemp -d) || return 1
  curl -fsSL -o "$map/gitleaks.tar.gz" \
    "https://github.com/gitleaks/gitleaks/releases/download/v$versie/gitleaks_${versie}_linux_x64.tar.gz" \
    && echo "$som  $map/gitleaks.tar.gz" | sha256sum -c - \
    && mkdir -p "$bin" \
    && tar -xzf "$map/gitleaks.tar.gz" -C "$bin" gitleaks
  uitslag=$?
  rm -rf "$map"
  return "$uitslag"
}

git -C "$werkkader" rev-parse -q --verify origin/vrijgegeven \
  || echo "let op: nog geen vrijgegeven versie, deze werkplek begint met de nieuwste main"
# De hooks eerst: ontbreekt er daarna iets, dan weigeren ze elke commit in plaats van stil weg te vallen.
probeer "git-hooks" git config --global core.hooksPath "$werkkader/hooks"
probeer "woordenlijst" lijst_gevuld
probeer "uv" zet_uv
probeer "gitleaks" zet_gitleaks
# De catalogus is de clone zelf: zo is er maar één login nodig, en werkt een nieuwe versie van de clone meteen.
probeer "catalogus" claude plugin marketplace add "$werkkader"
for plugin in werkkader mattpocock-skills caveman; do
  probeer "plugin $plugin" claude plugin install "$plugin@werkkader"
done

if [ -z "$mist" ]; then echo "werkkader: klaar"; else echo "werkkader: NIET klaar, er mist: ${mist#, }"; fi
exit 0
