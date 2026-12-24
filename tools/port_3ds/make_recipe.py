#!/usr/bin/env python3
"""Emerald 3DS's gen_recipe.py for our variants.

A recipe rebuilds the game data from the player's own ROM. What is in no ROM
stays literal and gen_recipe.py limits it. It credits a translation's texts;
its own reader only knows one-byte letters and the Portuguese catalog, so the
Vietnamese texts are handed to it here, encoded with the tree's charmap.
Emerald Arena's own art is credited the same way (credit_arena): it is in no
ROM, only stretches the ROM does hold are copied from it.

usage: make_recipe.py EMERALD_3DS_REPO SITES_JSON|- [gen_recipe.py options]
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
repo, sites = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path[:0] = [str(repo / "tools"), str(HERE), str(HERE.parent)]
import gen_recipe  # noqa: E402
from variant_identity import charmap  # noqa: E402


def vietnamese_texts(_catalog: Path, tree: Path):
    from vietnamese_text_metrics import Metrics
    codes, metrics = charmap(tree), Metrics(tree)
    texts = {s["vi"] for s in json.loads(Path(sites).read_text(encoding="utf-8"))}
    for text in json.loads((HERE / "new_texts.vi.json").read_text(encoding="utf-8")).values():
        texts.add(metrics.reflow(text, 208) if metrics.widest(text) > 208 else text)
    runs, shorts = set(), set()
    for text in texts:
        script = "$" in text
        parts = re.split(r"\{[^}]*\}", text)
        for n, part in enumerate(parts):
            run = bytearray()
            for token in re.findall(r"\\.|.", part, re.S):
                if token[0] == "\\" and token[1] in gen_recipe.CONTROL_CODES:
                    run.append(gen_recipe.CONTROL_CODES[token[1]])
                elif token == "$":
                    run.append(gen_recipe.EOS)
                else:
                    run += bytes(codes.get(token[-1], []))
            if not script and n == len(parts) - 1:
                run.append(gen_recipe.EOS)
            if len(run) >= gen_recipe.SHORTEST_TEXT:
                runs.add(bytes(run))
            elif len(parts) == 1 and len(run) >= gen_recipe.SHORTEST_WHOLE:
                shorts.add(bytes(run))
    return runs, shorts


class IndexedRom(bytes):
    """The ROM with a quick exact answer for most searches that find nothing:
    a filter of every 4 and 8 byte piece it holds. A pattern whose first piece
    is not in the filter is not in the ROM; any other is searched as usual."""
    BITS = 28

    def filter(self, width: int) -> bytearray:
        bits, mask = bytearray(1 << (self.BITS - 3)), (1 << self.BITS) - 1
        for i in range(len(self) - width + 1):
            h = hash(self[i:i + width]) & mask
            bits[h >> 3] |= 1 << (h & 7)
        return bits

    def find(self, pattern, *span):
        if span or len(pattern) < 4:
            return bytes.find(self, pattern, *span)
        if "known" not in self.__dict__:
            self.known, self.filters = {}, {4: self.filter(4), 8: self.filter(8)}
        width = 8 if len(pattern) >= 8 else 4
        for piece in (pattern[:width], pattern[-width:]):
            h = hash(piece) & ((1 << self.BITS) - 1)
            if not self.filters[width][h >> 3] >> (h & 7) & 1:
                return -1
        if pattern not in self.known:
            # A long pattern cannot start before its own beginning does.
            shorter = next((n for n in (256, 32, 16, 8) if n < len(pattern)), 0)
            start = self.find(pattern[:shorter]) if shorter else 0
            self.known[pattern] = -1 if start < 0 else bytes.find(self, pattern, start)
        return self.known[pattern]


class PointerMask(bytearray):
    """Remembers the last search: the next pointer stays the same until passed."""
    last = (0, -2)

    def find(self, value, start=0, *end):
        if end or value != 1:
            return bytearray.find(self, value, start, *end)
        begin, found = self.last
        if found == -2 or start < begin or (found != -1 and start > found):
            found = bytearray.find(self, 1, start)
            self.last = (start, found)
        return found


ARENA_OBJECTS = r"(?:arena_\w+|realtime_arena)\.o"
NO_TEXT = b"\xfe\xfd\xfc\xfb no translation"  # a "text" found nowhere


def arena_ranges() -> list[tuple[int, int]]:
    """Where the game data holds the objects of the arena's source files."""
    option = lambda name: sys.argv[sys.argv.index(name) + 1]
    base = gen_recipe.nm(option("--nm"), Path(option("--image-elf")))["__ctr_gamedata"][0]
    text = Path(option("--image-map")).read_text(encoding="utf-8", errors="ignore")
    text = text[text.index("Linker script and memory map"):]
    found = re.findall(r"^ \.rodata\S*\s+0x([0-9a-f]+)\s+0x([0-9a-f]+) \S*/" + ARENA_OBJECTS + r"\s*$", text, re.M)
    return [(int(a, 16) - base, int(a, 16) - base + int(n, 16)) for a, n in found if int(a, 16) >= base]


def speed_up() -> None:
    load_rom, data_files, mask = gen_recipe.load_rom, gen_recipe.staging.data_files, gen_recipe.translation_mask
    pointer_mask = gen_recipe.pointer_mask
    gen_recipe.pointer_mask = lambda *args: PointerMask(pointer_mask(*args))
    current = [""]

    def load(path):
        rom = load_rom(path)
        object.__setattr__(rom, "data", IndexedRom(rom.data))
        return rom

    def files(romfs):
        for rel, path in data_files(romfs):
            current[0], start = rel, time.time()
            yield rel, path
            if time.time() - start > 5:
                print(f"{rel}: {time.time() - start:.0f}s")

    def text_mask(data, runs, shorts=frozenset()):
        # Pictures, maps and music hold no texts.
        if gen_recipe.domain_of(current[0]) in ("graphics", "maps", "songs"):
            return bytearray(len(data))
        own = mask(data, runs, shorts)
        if current[0] == "gamedata/gamedata.bin":
            ranges = arena_ranges()
            for start, end in ranges:
                own[start:min(end, len(data))] = b"\x01" * (min(end, len(data)) - start)
            if ranges:
                print(f"arena: {sum(b - a for a, b in ranges)} bytes of its own art and tables, no ROM search")
        return own

    gen_recipe.load_rom, gen_recipe.staging.data_files, gen_recipe.translation_mask = load, files, text_mask


if __name__ == "__main__":
    speed_up()
    sys.argv = [str(repo / "tools/gen_recipe.py")] + sys.argv[3:]
    if sites == "-":
        gen_recipe.translation_texts = lambda catalog, tree: ({NO_TEXT}, set())
    else:
        gen_recipe.translation_texts = vietnamese_texts
    sys.argv += ["--translation", str(HERE / "new_texts.vi.json")]
    gen_recipe.main()
