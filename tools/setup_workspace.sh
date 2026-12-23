#!/usr/bin/env bash
# Fetch the pinned sources and prepare a buildable Emerald Arena 0.13.0 tree.
# usage: tools/setup_workspace.sh WORKSPACE   (WORKSPACE must not exist yet)
set -euo pipefail
tools="$(cd "$(dirname "$0")" && pwd)"
ws="$1"
[ ! -e "$ws" ] || { echo "$ws already exists" >&2; exit 1; }
mkdir -p "$(dirname "$ws")"
ws="$(cd "$(dirname "$ws")" && pwd)/$(basename "$ws")"
src="$ws-sources"
mkdir -p "$src"
g() { git -c core.autocrlf=false -c advice.detachedHead=false "$@"; }

g clone -q --filter=blob:none --no-checkout https://github.com/pret/pokeemerald.git "$ws"
git -C "$ws" config core.autocrlf false
g -C "$ws" checkout -q 5eff78649e7170a877b961ef0b3da13b81a16038
[ -d "$src/agbcc" ] || g clone -q https://github.com/pret/agbcc.git "$src/agbcc"
g -C "$src/agbcc" checkout -q da598c1d918402c42c0c0d7128ba14567f3175e9
[ -d "$src/arena" ] || g clone -q --branch v0.13.0 --depth 1 https://github.com/GBurgardt/pokemon-emerald-arena.git "$src/arena"

(cd "$src/agbcc" && ./build.sh > "$src/agbcc.log" 2>&1 && ./install.sh "$ws")

cd "$ws"
g apply "$src/arena/game/native-engine.patch"
cp -R "$src/arena/game/overlay/." .
# Host-side asset packers need libm on Linux; newer compilers add warnings.
sed -i 's/-lpng -o/-lpng -lm -o/g; s/-Werror //g' tools/arena/dev.sh
# 0.13.0 uses this script label from C without declaring it.
sed -i '1i extern const unsigned char BattleScript_ArenaEvolutionLearn[];' src/arena_evolution.inc
if [ -n "${MSYSTEM:-}" ]; then
  # MinGW ld rejects INCLUDEd linker scripts, so link with one expanded script.
  python3 - "$(cygpath -m "$tools")/inline_linker_includes.py" <<'PY'
import sys
from pathlib import Path
path = Path("Makefile")
text = path.read_bytes().decode()
old = "@cd $(OBJ_DIR) && $(LD) $(LDFLAGS) -T ../../$< "
if text.count(old) != 1:
    raise SystemExit("unexpected Makefile link rule")
path.write_bytes(text.replace(old, f'@cd $(OBJ_DIR) && python3 "{sys.argv[1]}" ../../$< . > ld_inlined.ld '
                                   "&& $(LD) $(LDFLAGS) -T ld_inlined.ld ").encode())
PY
fi
./tools/arena/dev.sh assets > "$src/assets.log" 2>&1

g add -A 2> /dev/null
git -c user.name=local -c user.email=local@localhost commit -q -m "Emerald Arena 0.13.0 baseline"
echo "ready: $ws"
