#!/usr/bin/env bash
# Build Emerald 3DS, in Vietnamese or English (GAME_LANG=en). Run in MSYS2 UCRT64 with devkitPro installed.
# usage: build_3ds.sh EMERALD_3DS_REPO SITES_JSON [TREE]
# With ARENA=arena-checkout and ARENA_ART=built-workspace (its .arena-dev and
# graphics/arena), builds the variant with Emerald Arena Plus.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
port="$(cd "$1" && pwd)"; sites="$2"; lang="${GAME_LANG:-vi}"; tree="${3:-$port/build/$lang${ARENA:+-arena}}"
game=emerald; [ -z "${ARENA:-}" ] || game=arena
export DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM PYTHONUTF8=1
export PATH="$PATH:/opt/devkitpro/tools/bin:/opt/devkitpro/devkitARM/bin"
log="$port/build/log-$(basename "$tree")"; mkdir -p "$log"
if [ -z "${KEEP_TREE:-}" ]; then
  (cd "$port" && python3 tools/bootstrap.py --clean --dir "$tree") > "$log/bootstrap.log" 2>&1
  if [ -n "${ARENA:-}" ]; then
    python3 "$here/merge_arena.py" --tree "$tree" --arena "$ARENA"
    cp -r "$ARENA_ART/.arena-dev" "$tree/"
    (cd "$ARENA_ART" && tar cf - graphics/arena) | (cd "$tree" && tar xf -)
  fi
  # Map names live in headers generated from JSON: create them before translating.
  make -C "$tree" tools -j"${JOBS:-6}" > "$log/tools.log" 2>&1
  make -C "$tree" generated -j"${JOBS:-6}" > "$log/generated.log" 2>&1
  if [ "$lang" = vi ]; then
  python3 "$here/apply_vietnamese.py" --tree "$tree" --sites "$sites" --report "$log/text.json"
  python3 "$here/../widen_source_text_arrays.py" --workspace "$tree"
  fi
  if [ -n "${ARENA:-}" ]; then
    python3 "$here/../arena_plus/extend_arena_moves.py" --workspace "$tree" --language "$lang"
    python3 "$here/arena_bottom_screen.py" --tree "$tree" --language "$lang"
  fi
  if [ -n "${ARENA:-}" ]; then python3 "$here/arena_3d.py" --tree "$tree"; fi
  if [ "$lang" = vi ]; then python3 "$here/bottom_screen_vi.py" --tree "$tree"; fi
fi
python3 "$here/variant_identity.py" --tree "$tree" --game $game --language "$lang"
# "release": the program alone, without game data (what players download).
make -C "$tree/3ds_port" -j"${JOBS:-6}" PYTHON=python3 ${TARGET:-all} > "$log/port.log" 2>&1 || {
  grep -nE '(^|[^-])error[: ]|undefined|\*\*\*' "$log/port.log" | cut -c1-300 | head -40; exit 1; }
ls -la "$tree"/3ds_port/*.3dsx "$tree"/3ds_port/dist/*.3dsx 2>/dev/null || true
