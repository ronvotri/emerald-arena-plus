#!/usr/bin/env python3
"""Throw balls from the bag, and meet a shiny, in a real arena battle.

Makes the first battle count as a wild one and checks that a ball picked in the
bag is aimed and thrown in the arena, that a miss costs the ball but not the
Pokémon, that Emerald's own script finishes a catch, that the screen never stays
black, and that a shiny looks different and keeps its last hit point.

usage: verify_ball_throw.py --rom ROM --elf ELF --runner gba_runner --state S.ss
       --source WORKSPACE --workdir DIR
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_first_battle import symbols  # noqa: E402

LIMIT = 90  # longest black stretch allowed, in frames
MASTER, ULTRA, GREAT, POKE = 1, 2, 3, 4
MEWTWO = 150
SHINY = (0x12341234, 0)  # personality, trainer id: equal halves cancel out


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("rom", "elf", "runner", "state", "source", "workdir"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--nm", default="arm-none-eabi-nm")
    a = ap.parse_args()
    a.workdir.mkdir(parents=True, exist_ok=True)
    ids = {n: int(v) for n, v in re.findall(r"#define MOVE_(\w+)\s+(\d+)",
           (a.source / "include/constants/moves.h").read_text(encoding="utf-8"))}
    sym = symbols(a.elf, a.nm, {"sArena", "gBattleMons", "gSaveBlock1Ptr", "gSaveBlock2Ptr",
                                "gBattleTypeFlags", "gBattleOutcome", "gPlayerPartyCount", "gPlttBufferUnfaded"})
    arena, me, foe = sym["sArena"], sym["gBattleMons"], sym["gBattleMons"] + 0x58
    active = arena + 2 * 76 + 6 * 28 + 4 + 2  # sArena.active; see verify_arena_moves.py

    def run(name: str, lines: list[str]) -> tuple[int, list[int]]:
        rom, script = a.workdir / f"{name}.gba", a.workdir / f"{name}.txt"
        rom.write_bytes(a.rom.read_bytes())  # own copy: the runner keeps ROM.sav beside it
        script.write_text("\n".join([f"load {a.state.as_posix()}", *lines]) + "\n", encoding="ascii")
        out = subprocess.run([str(a.runner.resolve()), str(rom), str(script)],
                             capture_output=True, text=True, check=True).stdout
        return (max([int(v) for v in re.findall(r"^dark (\d+)", out, re.M)], default=0),
                [int(v, 16) for v in re.findall(r" = ([0-9A-F]+)$", out, re.M)])

    save1, save2 = run("ptr", [f"peek32 {sym[s]:08X}" for s in ("gSaveBlock1Ptr", "gSaveBlock2Ptr")])[1]
    key = run("key", [f"peek32 {save2 + 0xAC:08X}"])[1][0] & 0xFFFF
    pocket = save1 + 0x650  # Poké Balls; quantities are XORed with the save key

    def wild(ball: int, count: int = 9) -> list[str]:
        """A wild battle against a harmless opponent, with one kind of ball in the bag."""
        out = ["wait 90", f"poke16 {pocket:08X} {ball}", f"poke16 {pocket + 2:08X} {count ^ key}",
               f"poke32 {sym['gBattleTypeFlags']:08X} 0"]
        for slot in range(4):
            out += [f"poke16 {foe + 0xC + slot * 2:08X} {ids['SPLASH'] if slot == 0 else 0}",
                    f"poke8 {foe + 0x24 + slot:08X} 40"]
        return out

    pick = ["press START 4 40", "press DOWN 4 20", "press A 4 200", "press RIGHT 4 60", "press A 4 60",
            "dark on", "press A 4 260"]
    shot = lambda n: f"shot {(a.workdir / (n + '.png')).as_posix()}"
    end = ["dark off", f"peek8 {sym['gBattleOutcome']:08X}", f"peek8 {sym['gPlayerPartyCount']:08X}",
           f"peek8 {active:08X}", f"peek16 {pocket + 2:08X}"]
    shiny = [f"poke32 {foe + 0x48:08X} {SHINY[0]}", f"poke32 {foe + 0x54:08X} {SHINY[1]}"]
    reenter = ["press SELECT 4 200", "press B 4 400"]
    palette = [f"peek16 {sym['gPlttBufferUnfaded'] + 0x220 + i * 2:08X}" for i in range(16)]
    hit = [f"poke16 {me + 0xC:08X} {ids['DOUBLE_KICK']}", f"poke8 {me + 0x24:08X} 10", f"poke8 {arena + 21:08X} 0",
           f"poke8 {me + 0x1E:08X} 12", f"poke16 {foe + 0x28:08X} 3",
           f"poke32 {arena:08X} {84 * 256}", f"poke32 {arena + 4:08X} {112 * 256}",
           f"poke32 {arena + 76:08X} {84 * 256}", f"poke32 {arena + 80:08X} {86 * 256}",
           "press UP 1", "press UP+A 3", "wait 90", f"peek16 {foe + 0x28:08X}", f"peek8 {active:08X}"]

    jobs = {
        "catch": wild(MASTER) + pick + [shot("aim"), "press A 4 30", shot("flight"), "wait 700", "mash B 5 120",
                                        shot("nickname"), "mash B 40 20"] + end,
        "miss": wild(ULTRA) + pick + ["press LEFT+DOWN 40", "press A 4 200", shot("miss")] + end,
        "escape": wild(POKE) + [f"poke16 {foe:08X} {MEWTWO}"] + pick + ["press A 4 420"] + end,
        "again": wild(GREAT) + pick + ["press B 4 30", "press L+R 30", shot("again"), "press LEFT+DOWN+L+R 40", "wait 200"] + end,
        "shiny": wild(POKE) + shiny + reenter + [shot("shiny")] + palette + hit,
        "sparkle": [f"poke32 {sym['gBattleTypeFlags']:08X} 0"] + shiny + ["wait 78", shot("sparkle")],
        "plain": wild(POKE) + reenter + [shot("plain")] + palette + hit,
    }
    with ThreadPoolExecutor(6) as pool:
        res = dict(zip(jobs, pool.map(lambda n: run(n, jobs[n]), jobs)))
    fails = []

    def expect(what: str, ok: bool, detail: object = "") -> None:
        print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}")
        if not ok:
            fails.append(what)

    for name, want, text in (("catch", (7, 2, None, None), "Master Ball from the bag catches"),
                             ("miss", (0, 1, 1, 8), "a miss costs the ball and the Pokémon stays"),
                             ("escape", (0, 1, 1, 8), "a hit that fails returns to the fight"),
                             ("again", (0, 1, 1, 8), "L+R throws the kind picked before")):
        dark, (outcome, party, running, stock) = res[name]
        # The battle is over after a catch, and Emerald then moves and re-keys the save data.
        got = (outcome, party, *((running, stock ^ key) if want[2] is not None else (None, None)))
        expect(text, got == want and dark <= LIMIT, f"(outcome, party, arena, balls) = {got}, longest black {dark}")
    s, p = res["shiny"][1], res["plain"][1]
    expect("a shiny has its own colours", s[:16] != p[:16], f"{sum(x != y for x, y in zip(s, p[:16]))} of 16 differ")
    expect("a wild shiny keeps 1 HP", s[16:] == [1, 1], s[16:])
    expect("an ordinary Pokémon can still faint", p[16] == 0, p[16:])
    names = ["aim", "flight", "nickname", "miss", "again", "plain", "shiny", "sparkle"]
    sheet = Image.new("RGB", (4 * 364, 2 * 244), "white")
    for i, n in enumerate(names):
        sheet.paste(Image.open(a.workdir / f"{n}.png").convert("RGB").resize((360, 240), 0), (i % 4 * 364, i // 4 * 244))
    sheet.save(a.workdir / "sheet.png")
    print("FAIL" if fails else "PASS")
    return bool(fails)


if __name__ == "__main__":
    raise SystemExit(main())
