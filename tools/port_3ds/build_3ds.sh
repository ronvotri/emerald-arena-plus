#!/usr/bin/env bash
# Build Emerald 3DS in Vietnamese. Run in MSYS2 UCRT64 with devkitPro installed.
# usage: build_3ds.sh EMERALD_3DS_REPO SITES_JSON [TREE]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
port="$(cd "$1" && pwd)"; sites="$2"; tree="${3:-$port/build/vi}"
export DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM PYTHONUTF8=1
export PATH="$PATH:/opt/devkitpro/tools/bin:/opt/devkitpro/devkitARM/bin"
log="$port/build/log-$(basename "$tree")"; mkdir -p "$log"
if [ -z "${KEEP_TREE:-}" ]; then
  (cd "$port" && python3 tools/bootstrap.py --clean --dir "$tree") > "$log/bootstrap.log" 2>&1
  # Map names live in headers generated from JSON: create them before translating.
  make -C "$tree" tools -j"${JOBS:-6}" > "$log/tools.log" 2>&1
  make -C "$tree" generated -j"${JOBS:-6}" > "$log/generated.log" 2>&1
  python3 "$here/apply_vietnamese.py" --tree "$tree" --sites "$sites" --report "$log/text.json"
  python3 "$here/../widen_source_text_arrays.py" --workspace "$tree"
  # Own SD card folder: never share a save with an installed Emerald 3DS.
  grep -rlE '/3ds/emerald3ds([/"])' "$tree/3ds_port/src" "$tree/3ds_port/include" |
    xargs sed -i -E 's#/3ds/emerald3ds([/"])#/3ds/emerald3ds-vn\1#g'
fi
make -C "$tree/3ds_port" -j"${JOBS:-6}" PYTHON=python3 > "$log/port.log" 2>&1 || {
  grep -nE '(^|[^-])error[: ]|undefined|\*\*\*' "$log/port.log" | cut -c1-300 | head -40; exit 1; }
ls -la "$tree"/3ds_port/*.3dsx
