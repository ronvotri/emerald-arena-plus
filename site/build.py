#!/usr/bin/env python3
"""Assemble the patcher pages from the published patch packages.

usage: build.py PACKAGE_DIR OUT_DIR

PACKAGE_DIR holds a release's assets: *VietHoa*-patch.zip for the main page and,
optionally, *English*-patch.zip for en/. Each holds one .bps and SHA256SUMS.txt.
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
# The saved game keeps one name across versions (the user's choice).
SAVE_AS = {"VietHoa": "Pokemon Emerald Arena Plus Việt hóa.gba",
           "English": "Pokemon Emerald Arena Plus Votri Valley.gba"}


def add_patch(package: Path, out: Path, save_as: str) -> None:
    with zipfile.ZipFile(package) as z:
        names = [n for n in z.namelist() if n.endswith(".bps")]
        if len(names) != 1:
            raise SystemExit(f"expected one .bps in {package.name}, found {len(names)}")
        bps = z.read(names[0])
        sums = z.read(next(n for n in z.namelist() if n.endswith("SHA256SUMS.txt"))).decode("utf-8")
    patch_sha = hashlib.sha256(bps).hexdigest()
    target = re.findall(r"^([0-9a-f]{64})  \(SHA-256\)", sums, re.M)
    if bps[:4] != b"BPS1" or patch_sha not in sums or SOURCE_SHA1 not in sums or len(target) != 1:
        raise SystemExit(f"the checksums in {package.name} do not match its patch")
    version = re.search(r"-(QA\d+[\w.]*|v[\d.]+)\.bps$", names[0])
    if not version:
        raise SystemExit(f"no version in {names[0]}")
    packed = gzip.compress(bps, 9, mtime=0)
    file = f"patch-{patch_sha[:12]}.bin"
    (out / file).write_bytes(packed)
    info = {"version": version.group(1), "file": file, "saveAs": save_as, "downloadSize": len(packed),
            "patchSha256": patch_sha, "sourceSize": 16777216, "sourceSha1": SOURCE_SHA1, "targetSha256": target[0]}
    (out / "patch.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{save_as}: {info['version']}, {len(packed) / 1e6:.1f} MB")


def main() -> None:
    packages, out = Path(sys.argv[1]), Path(sys.argv[2])
    find = lambda kind: next(iter(sorted(packages.glob(f"*{kind}*-patch.zip"))), None)
    vietnamese, english = find("VietHoa"), find("English")
    if not vietnamese:
        raise SystemExit("no *VietHoa*-patch.zip in the release")
    (out / "images").mkdir(parents=True, exist_ok=True)
    for name in ("style.css", "patcher.js"):
        shutil.copy(SITE / name, out / name)
    pages = {out: (SITE / "index.html").read_text(encoding="utf-8")}
    if english:
        (out / "en").mkdir(exist_ok=True)
        pages[out / "en"] = (SITE / "en/index.html").read_text(encoding="utf-8")
        add_patch(english, out / "en", SAVE_AS["English"])
    else:  # older releases have no untranslated patch
        pages[out] = re.sub(r'    <p class="other">.*?</p>\n', "", pages[out])
    add_patch(vietnamese, out, SAVE_AS["VietHoa"])
    for folder, html in pages.items():
        (folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
        for name in re.findall(r'src="(?:\.\./)?images/([^"]+)"', html):
            shutil.copy(SITE.parent / "docs/images" / name, out / "images" / name)


if __name__ == "__main__":
    main()
