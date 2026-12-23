#!/usr/bin/env python3
"""Assemble the patcher page from a published patch package.

usage: build.py PACKAGE.zip OUT_DIR

The package is a release asset: it holds one .bps and SHA256SUMS.txt.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

SITE = Path(__file__).resolve().parent
SOURCE_SHA1 = "f3ae088181bf583e55daf962a92bb46f4f1d07b7"  # Pokémon Emerald (USA, Europe)


def main() -> None:
    package, out = Path(sys.argv[1]), Path(sys.argv[2])
    with zipfile.ZipFile(package) as z:
        names = [n for n in z.namelist() if n.endswith(".bps")]
        if len(names) != 1:
            raise SystemExit(f"expected one .bps in {package.name}, found {len(names)}")
        bps = z.read(names[0])
        sums = z.read(next(n for n in z.namelist() if n.endswith("SHA256SUMS.txt"))).decode("utf-8")
    patch_sha = hashlib.sha256(bps).hexdigest()
    target = re.findall(r"^([0-9a-f]{64})  \(SHA-256\)", sums, re.M)
    if bps[:4] != b"BPS1" or patch_sha not in sums or SOURCE_SHA1 not in sums or len(target) != 1:
        raise SystemExit("the package's checksums do not match its patch")
    version = re.search(r"-(QA\d+[\w.]*)\.bps$|-(v[\d.]+)\.bps$", names[0])
    if not version:
        raise SystemExit(f"no version in {names[0]}")

    out.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "style.css", "patcher.js"):
        shutil.copy(SITE / name, out / name)
    (out / "images").mkdir(exist_ok=True)
    for name in re.findall(r'src="images/([^"]+)"', (SITE / "index.html").read_text(encoding="utf-8")):
        shutil.copy(SITE.parent / "docs/images" / name, out / "images" / name)
    packed = gzip.compress(bps, 9, mtime=0)
    file = f"patch-{patch_sha[:12]}.bin"
    (out / file).write_bytes(packed)
    info = {"version": version.group(1) or version.group(2), "file": file, "downloadSize": len(packed),
            "patchSha256": patch_sha, "sourceSize": 16777216, "sourceSha1": SOURCE_SHA1, "targetSha256": target[0]}
    (out / "patch.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    print(f"{info['version']}: {file}, {len(packed) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
