#!/usr/bin/env python3
"""Assemble the patcher pages from the published patch packages.

usage: build.py PACKAGE_DIR OUT_DIR [3DS_DIR]

PACKAGE_DIR holds a release's assets: *VietHoa*-patch.zip for the main page and,
optionally, *English*-patch.zip for en/. Each holds one .bps and SHA256SUMS.txt.
3DS_DIR (tools/port_3ds/package_3ds.py) adds the Nintendo 3DS pages, 3ds/ and 3ds-arena/.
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


PAGES_3DS = {
    "3ds": {"game": "emerald", "title": "Emerald 3DS", "folder": "emerald3ds-vn",
            "description": "Pokémon Emerald chạy thẳng trên Nintendo 3DS, tiếng Việt hoặc tiếng Anh. Tạo từ ROM của bạn.",
            "intro": """<p data-l="vi">Pokémon Emerald chạy thẳng trên máy 3DS, dùng cả hai màn hình và cảm ứng, đánh theo lượt như bản gốc.</p>
    <p data-l="en">Pokémon Emerald running natively on the 3DS with both screens and touch, with the original turn-based battles.</p>""",
            "other_vi": 'Muốn đánh theo thời gian thực? <a href="../3ds-arena/">Emerald Arena Plus cho 3DS</a>.',
            "other_en": 'Want real-time battles? <a href="../3ds-arena/#en">Emerald Arena Plus for 3DS</a>.',
            "credit": """<span data-l="vi">Bản tiếng Việt: Votri Valley. Bản tiếng Anh là bản gốc của họ, chỉ đổi thư mục lưu.</span><span data-l="en">Vietnamese version: Votri Valley. The English version is theirs, with only the save folder changed.</span>"""},
    "3ds-arena": {"game": "arena", "title": "Emerald Arena Plus", "folder": "emerald3ds-vn-arena",
            "description": "Pokémon Emerald đánh thời gian thực trên Nintendo 3DS, tiếng Việt hoặc tiếng Anh. Tạo từ ROM của bạn.",
            "intro": """<p data-l="vi">Pokémon Emerald đánh theo thời gian thực trên máy 3DS. Ra chiêu, ném bóng và mở túi ngay ở màn hình dưới.</p>
    <p data-l="en">Pokémon Emerald with real-time battles on the 3DS. Use moves, throw balls and open the bag from the bottom screen.</p>""",
            "other_vi": 'Muốn đánh theo lượt? <a href="../3ds/">Emerald 3DS</a>. Chơi trên máy tính, điện thoại? <a href="../">Bản GBA</a>.',
            "other_en": 'Prefer turn-based battles? <a href="../3ds/#en">Emerald 3DS</a>. On a computer or phone? <a href="../en/">GBA version</a>.',
            "credit": """<span data-l="vi">Việt hóa và Arena Plus: Votri Valley. Chế độ đấu trường dựa trên</span><span data-l="en">Arena Plus and translation: Votri Valley. The arena is based on</span> <a href="https://github.com/GBurgardt/pokemon-emerald-arena">Emerald Arena</a> <span data-l="vi">của German Burgardt</span><span data-l="en">by German Burgardt</span>. <a href="https://github.com/ronvotri/emerald-arena-plus/blob/main/CREDITS.md"><span data-l="vi">Ghi công đầy đủ</span><span data-l="en">Full credits</span></a>."""},
}


def add_3ds(files: Path, out: Path) -> None:
    (out / "3ds").mkdir(exist_ok=True)
    for path in [*files.glob("*.zip"), files / "builds.json", SITE / "3ds/app.js", SITE / "3ds/worker.js"]:
        shutil.copy(path, out / "3ds" / path.name)
    shutil.copytree(SITE / "3ds/cia", out / "3ds/cia", dirs_exist_ok=True)
    template = (SITE / "3ds/page.html").read_text(encoding="utf-8")
    for folder, values in PAGES_3DS.items():
        shots = [p for p in sorted((SITE.parent / "docs/images").glob(f"3ds-{values['game']}-*.png"))]
        html = template
        for key, value in values.items():
            html = html.replace("{{%s}}" % key, value)
        html = html.replace("{{shots}}", '<section class="shots wide" aria-label="Screenshots">\n' + "".join(
            f'    <img src="../images/{p.name}" width="400" height="480" alt="{values["title"]}">\n' for p in shots)
            + "  </section>\n" if shots else "")
        if "{{" in html:
            raise SystemExit(f"{folder}: unfilled placeholder")
        for p in shots:
            shutil.copy(p, out / "images" / p.name)
        (out / folder).mkdir(exist_ok=True)
        (out / folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
        print(f"{folder}/: {values['title']}")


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
        if len(sys.argv) <= 3:  # no 3DS release yet
            html = re.sub(r'    <p class="on3ds">.*?</p>\n', "", html)
        (folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
        for name in re.findall(r'src="(?:\.\./)?images/([^"]+)"', html):
            shutil.copy(SITE.parent / "docs/images" / name, out / "images" / name)
    if len(sys.argv) > 3:
        add_3ds(Path(sys.argv[3]), out)


if __name__ == "__main__":
    main()
