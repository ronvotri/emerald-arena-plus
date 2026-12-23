#!/usr/bin/env python3
"""Look at the small arena texts: levels, pause help, EXP panel.
(Ball messages are on verify_ball_throw.py's sheet.)

Checks that both levels have digits, that the EXP panel appears, and that its
text changes with an accented or lower-case nickname (stock lettering drops
those characters). Writes a sheet of screenshots to read by eye.

usage: verify_small_text.py --rom ROM --elf ELF --runner gba_runner --workdir DIR
       --qa DIR_OF_verify_first_battle
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_first_battle import symbols  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("rom", "elf", "runner", "workdir", "qa"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--nm", default="arm-none-eabi-nm")
    a = ap.parse_args()
    a.workdir.mkdir(parents=True, exist_ok=True)
    sym = symbols(a.elf, a.nm, {"sFieldExp", "sFieldLevel", "sFieldCaughtName", "sFieldCaught",
                                "gBattleTypeFlags", "gBattleMons", "gPlayerParty"})

    def run(name: str, state: str, lines: list[str]) -> Image.Image:
        rom, script, png = (a.workdir / f"{name}{e}" for e in (".gba", ".txt", ".png"))
        rom.write_bytes(a.rom.read_bytes())  # own copy: the runner keeps ROM.sav beside it
        script.write_text("\n".join([f"load {(a.qa / state).as_posix()}", *lines, f"shot {png.as_posix()}"]) + "\n",
                          encoding="ascii")
        subprocess.run([str(a.runner.resolve()), str(rom), str(script)], capture_output=True, check=True)
        return Image.open(png).convert("RGB")

    levels = lambda me, foe: [f"poke8 {sym['gBattleMons'] + 0x2A:08X} {me}", f"poke8 {sym['gBattleMons'] + 0x58 + 0x2A:08X} {foe}"]
    wild = ["wait 90", f"poke32 {sym['gBattleTypeFlags']:08X} 0"]
    name_at = sym["gPlayerParty"] + 8
    torchic = [f"poke8 {name_at + i:08X} {0xBB + ord(c) - 65}" for i, c in enumerate("TORCHIC")] + [f"poke8 {name_at + 7:08X} 255"]
    caught = lambda codes: [f"poke8 {sym['sFieldCaughtName'] + i:08X} {c}" for i, c in enumerate(codes + [0xFF])] \
        + [f"poke8 {sym['sFieldCaught']:08X} 1", "wait 30"]
    exp = lambda n: torchic + [f"poke32 {sym['sFieldExp']:08X} {n}"]
    jobs = {
        "pause": ("before_battle.ss", wild + ["press START 4 40"]),
        "levels": ("before_battle.ss", wild + levels(8, 100) + ["press START 4 40"]),
        "moves": ("before_battle.ss", wild + ["press START 4 40", "press DOWN 4 20", "press DOWN 4 20", "press A 4 60"]),
        "field": ("field.ss", ["wait 30"]),
        "levelup": ("field.ss", exp(12345) + [f"poke8 {sym['sFieldLevel']:08X} 100", "wait 30"]),
        "exp": ("field.ss", exp(69) + ["wait 30"]),
        "lower": ("field.ss", caught([0xD5, 0xD6, 0xD7])),  # "abc"
        "lower2": ("field.ss", caught([0xD8, 0xD9, 0xDA])),  # "def"
    }
    with ThreadPoolExecutor(6) as pool:
        shot = dict(zip(jobs, pool.map(lambda n: run(n, *jobs[n]), jobs)))
    fails = []

    def expect(what: str, ok: bool) -> None:
        print(f"{'ok  ' if ok else 'FAIL'} {what}")
        if not ok:
            fails.append(what)

    scale = shot["pause"].width // 240
    differ = lambda x, y, box: ImageChops.difference(*(shot[n].crop([v * scale for v in box]) for n in (x, y))).getbbox() is not None
    expect("your level has digits", differ("levels", "pause", (96, 2, 114, 10)))
    expect("the opponent's level has digits", differ("levels", "pause", (217, 2, 236, 10)))
    expect("the EXP panel appears", differ("exp", "field", (114, 4, 238, 32)))
    expect("the level-up line appears", differ("levelup", "exp", (118, 17, 236, 30)))
    expect("lower-case nicknames are drawn", differ("lower", "lower2", (118, 5, 160, 18)))
    names = ["pause", "levels", "moves", "levelup", "exp", "lower"]
    sheet = Image.new("RGB", (3 * 484, 2 * 324), "white")
    for i, n in enumerate(names):
        sheet.paste(shot[n].resize((480, 320), 0), (i % 3 * 484, i // 3 * 324))
    sheet.save(a.workdir / "sheet.png")
    print("FAIL" if fails else "PASS")
    return bool(fails)


if __name__ == "__main__":
    raise SystemExit(main())
