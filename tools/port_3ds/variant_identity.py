#!/usr/bin/env python3
"""Give a tree its own name, SD card folder and title credit. Safe to repeat.

The two languages of one game share a folder, so changing language keeps the
save; an installed original Emerald 3DS is never touched.

usage: variant_identity.py --tree TREE --game emerald|arena --language en|vi
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

FOLDER = {"emerald": "emerald3ds-vn", "arena": "emerald3ds-vn-arena"}
TITLE = {("emerald", "en"): "Emerald 3DS", ("emerald", "vi"): "Emerald 3DS VN",
         ("arena", "en"): "Emerald Arena Plus", ("arena", "vi"): "Emerald Arena Plus VN"}
CREDIT = {("emerald", "vi"): ["Điều chỉnh bởi Votri Valley"],
          ("arena", "en"): ["Emerald Arena Plus", "by Votri Valley"],
          ("arena", "vi"): ["Emerald Arena Plus", "Điều chỉnh bởi Votri Valley"]}
START, END = "    /* Votri Valley's credit. */\n", "    /* End of the credit. */\n"
ANCHOR = "    /* The id's capitals 4 pixels over the logo"


def charmap(tree: Path) -> dict[str, list[int]]:
    codes = {}
    for line in (tree / "charmap.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^'(.)'\s*=\s*((?:[0-9A-Fa-f]{2}\s*)+)(?:@.*)?$", line.strip())
        if m:
            codes.setdefault(m[1], [int(b, 16) for b in m[2].split()])
    return codes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    ap.add_argument("--game", choices=("emerald", "arena"), required=True)
    ap.add_argument("--language", choices=("en", "vi"), required=True)
    args = ap.parse_args()
    port, key = args.tree / "3ds_port", (args.game, args.language)

    def write(path: Path, old: str, new: str) -> None:
        if new != old:  # an unchanged file is not compiled again
            path.write_text(new, encoding="utf-8", newline="\n")

    for path in [p for d in ("src", "include") for p in (port / d).rglob("*") if p.suffix in (".c", ".h", ".inc")]:
        text = path.read_text(encoding="utf-8")
        write(path, text, re.sub(r'/3ds/emerald3ds(?=[/"])', "/3ds/" + FOLDER[args.game], text))
    make = port / "Makefile"
    text = make.read_text(encoding="utf-8")
    new = re.sub(r"^APP_TITLE := .*$", "APP_TITLE := " + TITLE[key], text, flags=re.M)
    author = "Zallax" if key == ("emerald", "en") else "Zallax, Votri Valley"
    write(make, text, re.sub(r"^APP_AUTHOR := .*$", "APP_AUTHOR := " + author, new, flags=re.M))

    render = port / "src/3ds_bottom_render.inc"
    text = render.read_text(encoding="utf-8")
    new = re.sub(re.escape(START) + ".*?" + re.escape(END), "", text, flags=re.S)
    if key in CREDIT:
        codes, lines = charmap(args.tree), CREDIT[key]
        body = START + "    if (sNormal.glyphs)\n    {\n"
        for i, line in enumerate(lines):
            data = ", ".join(f"0x{b:02X}" for c in line for b in codes[c]) + ", 0xFF"
            body += (f"        static const u8 line{i}[] = {{{data}}};\n")
        body += "        int left, right;\n"
        for i in range(len(lines)):
            y = 96 + i * 20 if len(lines) > 1 else 104
            body += (f"\n        InkColumns(&sNormal, line{i}, &left, &right);\n"
                     f"        DrawStr(&sNormal, line{i}, (W - (right - left)) / 2 - left, {y}, PackRgb(232, 232, 232), 0);\n")
        if new.count(ANCHOR) != 1:
            raise SystemExit("3ds_bottom_render.inc: the title credit moved")
        new = new.replace(ANCHOR, body + "    }\n" + END + ANCHOR)
    write(render, text, new)
    print(f"{TITLE[key]}: sdmc:/3ds/{FOLDER[args.game]}")


if __name__ == "__main__":
    main()
