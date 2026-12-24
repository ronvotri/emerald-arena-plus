#!/usr/bin/env bash
# Build the HOME Menu .cia of each game, from Emerald 3DS's forwarder
# (3ds_port/forwarder): a small title that starts the .3dsx on the SD card. It
# holds no game data, so it can be published, and a game update never needs a new one.
# usage: build_forwarders.sh EMERALD_3DS_REPO OUT_DIR
# Needs devkitARM + libctru (MSYS2 of devkitPro), makerom and bannertool on PATH.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
upstream="$(cd "$1" && pwd)/3ds_port"
mkdir -p "$2"; out="$(cd "$2" && pwd)"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT

build() { # game language folder program uniqueid title
  local game=$1 lang=$2 folder=$3 program=$4 unique=$5 title=$6
  local dir="$work/$game-$lang"; mkdir -p "$dir/art"
  cp -r "$upstream/forwarder/source" "$upstream/forwarder/forwarder.rsf" "$upstream/forwarder/Makefile" "$dir/"
  sed -i -e "s|/3ds/emerald3ds/Emerald3DS.3dsx|/3ds/$folder/$program.3dsx|g" \
         -e "s|0x000400000E3D5200ULL|0x000400000${unique}00ULL|" \
         -e "s|emerald3ds/Emerald3DS|$folder/$program|g" \
         -e "s|\\\\n Emerald 3DS\\\\n\\\\n|\\\\n $title\\\\n\\\\n|" "$dir/source/main.c"
  sed -i -e "s|0xE3D52|0x$unique|" -e "s|CTR-H-EM3D|CTR-H-${unique:1}|" "$dir/forwarder.rsf"
  grep -q "/3ds/$folder/$program.3dsx" "$dir/source/main.c" || { echo "forwarder source changed upstream" >&2; exit 1; }
  grep -q "0x$unique" "$dir/forwarder.rsf" || { echo "forwarder.rsf changed upstream" >&2; exit 1; }
  cp "$upstream/assets/artwork/banner-sound.wav" "$dir/art/"
  if [ "$game" = arena ]; then
    cp "$here/arena-banner-$lang.png" "$dir/art/banner.png"
    cp "$here/arena-icon-$lang.png" "$dir/art/icon.png"
  else
    cp "$here/emerald-banner.png" "$dir/art/banner.png"
    cp "$here/emerald-icon.png" "$dir/art/icon.png"
  fi
  make -C "$dir" ART=art APP_TITLE="$title" APP_SHORT="$title" APP_AUTHOR="Zallax, Votri Valley" \
    CIA="dist/$program-$lang.cia" >"$dir/make.log" 2>&1 || { tail -20 "$dir/make.log" >&2; exit 1; }
  cp "$dir/dist/$program-$lang.cia" "$out/"
}

# The two languages of one game share its folder, so they share a title ID too:
# installing the other language replaces the shortcut.
build emerald vi emerald3ds-vn       Emerald3DS       ED0E1 "Emerald 3DS VN"
build emerald en emerald3ds-vn       Emerald3DS       ED0E1 "Emerald 3DS"
build arena   vi emerald3ds-vn-arena EmeraldArenaPlus ED0E3 "Emerald Arena Plus VN"
build arena   en emerald3ds-vn-arena EmeraldArenaPlus ED0E3 "Emerald Arena Plus"
ls -la "$out"/*.cia
