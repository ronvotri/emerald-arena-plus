#!/usr/bin/env bash
# Recipe of one variant built with TARGET=release: how to rebuild its game data
# from the player's own ROM. Run in MSYS2 UCRT64.
# usage: release_3ds.sh EMERALD_3DS_REPO TREE SITES_JSON|- ROM ORIGINAL_GAME_ELF OUT_DIR
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$1"; port="$2/3ds_port"; out="$6"; mkdir -p "$out"
export DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM PYTHONUTF8=1
# The limits on literal bytes keep game data out of a release. A Vietnamese one
# needs a little more room: its font's width tables and the scraps of text of
# under 6 letters between placeholders are its own but not recognised as such.
limit=4096; [ "$3" = - ] || limit=5120
python3 "$here/make_recipe.py" "$repo" "$3" --romfs "$port/romfs" --rom "$4" --out "$out/emerald3ds.recipe" \
  --release v0.6.1 --elf "$port/emerald3ds.elf" --gba-elf "$5" --image-elf "$port/build/gamedata_image.elf" \
  --image-map "$port/build/gamedata_image.map" --nm "$DEVKITARM/bin/arm-none-eabi-nm.exe" --decomp "$2" \
  --report "$out/literals.txt" --max-game-literal "$limit" ${RECIPE_ARGS:-}
# The 3D files as this build made them. The tool insists on one Python version
# so that releases are reproducible; it still checks each file against the recipe.
python3 - "$repo" --recipe "$out/emerald3ds.recipe" --rom "$4" --port "$port" --outputs "$port/romfs" <<'PY'
import sys
sys.path.insert(0, sys.argv.pop(1) + "/tools")
import voxel_precompile
voxel_precompile.check_python = lambda: None
voxel_precompile.main()
PY
cp "$port"/dist/Emerald3DS.{3dsx,smdh} "$out/"
ls -la "$out"
