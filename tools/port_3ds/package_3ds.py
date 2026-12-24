#!/usr/bin/env python3
"""Pack the web page's files: the shared builder and one payload per variant.

usage: package_3ds.py EMERALD_3DS_REPO VERSION OUT_DIR emerald-en=DIR emerald-vi=DIR arena-en=DIR arena-vi=DIR
(each DIR from release_3ds.sh)
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
repo, version, out = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3])
sys.path[:0] = [str(repo / "tools"), str(repo / "builder"), str(HERE)]
import build_web_payload as web  # noqa: E402
from variant_identity import FOLDER  # noqa: E402

PROGRAM = {"emerald": "Emerald3DS", "arena": "EmeraldArenaPlus"}
CREDITS = HERE.parents[1] / "CREDITS.md"


def pack(name: str, files: dict[str, bytes]) -> dict:
    tmp = out / "tmp.zip"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(files):
            info = zipfile.ZipInfo(path, (2020, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, files[path])
    data = tmp.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    file = f"{name}-{sha[:12]}.zip"
    tmp.replace(out / file)
    print(f"{file}: {len(data) / 1e6:.1f} MB")
    return {"path": file, "size": len(data), "sha256": sha}


def main() -> None:
    out.mkdir(parents=True, exist_ok=True)
    dirs = dict(a.split("=", 1) for a in sys.argv[4:])
    files = {"emerald3ds_builder/" + p.name: p.read_bytes()
             for p in sorted(web.PACKAGE.glob("*.py")) if p.name not in web.PACKAGE_EXCLUDE}
    files.update({"licenses/" + dst: (repo / src).read_bytes() for src, dst in web.LICENSES})
    files["licenses/Emerald-Arena-Plus-CREDITS.md"] = CREDITS.read_bytes()
    builds = {"version": version, "builder": pack("builder", files), "games": {}}
    for game in ("emerald", "arena"):
        builds["games"][game] = {"folder": FOLDER[game], "program": PROGRAM[game]}
        for lang in ("en", "vi"):
            root = Path(dirs[f"{game}-{lang}"])
            entry = pack(f"{game}-{lang}", {n: (root / n).read_bytes() for n in web.VARIANT_FILES})
            builds["games"][game][lang] = {**entry, "saveAs": f"{PROGRAM[game]}-3DS-{lang.upper()}-{version}.zip"}
    (out / "builds.json").write_text(json.dumps(builds, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
