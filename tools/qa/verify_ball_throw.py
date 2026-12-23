#!/usr/bin/env python3
"""Throw balls from the bag during an arena battle and check they are visible.

Emerald Arena 0.13.0 leaves the screen black for the whole throw. This makes
the first battle count as a wild one, then throws a Master Ball (a certain
catch) and a Poké Ball at a near-uncatchable species, and fails when the screen
stays black for over 1.5 s, the catch does not register, or a failed throw does
not return to the arena.

usage: verify_ball_throw.py --rom ROM --elf ELF --runner gba_runner --state S.ss --workdir DIR
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_first_battle import symbols  # noqa: E402

LIMIT = 90  # frames
MEWTWO, SPLASH = 150, 150
MASTER_BALL, POKE_BALL = 1, 4


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("rom", "elf", "runner", "state", "workdir"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--nm", default="arm-none-eabi-nm")
    a = ap.parse_args()
    a.workdir.mkdir(parents=True, exist_ok=True)
    sym = symbols(a.elf, a.nm, {"sArena", "gBattleMons", "gSaveBlock1Ptr", "gSaveBlock2Ptr",
                                "gBattleTypeFlags", "gBattleOutcome", "gPlayerPartyCount"})
    foe = sym["gBattleMons"] + 0x58
    active = sym["sArena"] + 2 * 76 + 6 * 28 + 4 + 2  # sArena.active; see verify_arena_moves.py

    def run(name: str, lines: list[str]) -> str:
        rom, script = a.workdir / f"{name}.gba", a.workdir / f"{name}.txt"
        rom.write_bytes(a.rom.read_bytes())  # own copy: the runner keeps ROM.sav beside it
        script.write_text("\n".join([f"load {a.state.as_posix()}", *lines]) + "\n", encoding="ascii")
        return subprocess.run([str(a.runner.resolve()), str(rom), str(script)],
                              capture_output=True, text=True, check=True).stdout

    def peeks(out: str) -> list[int]:
        return [int(v, 16) for v in re.findall(r" = ([0-9A-F]+)$", out, re.M)]

    save1, save2 = peeks(run("ptr", [f"peek32 {sym[s]:08X}" for s in ("gSaveBlock1Ptr", "gSaveBlock2Ptr")]))
    key = peeks(run("key", [f"peek32 {save2 + 0xAC:08X}"]))[0] & 0xFFFF

    def throw(catch: bool) -> tuple[int, list[int]]:
        pocket = save1 + 0x650  # Poké Balls; quantities are XORed with the save key
        lines = ["wait 90", f"poke16 {pocket:08X} {MASTER_BALL if catch else POKE_BALL}",
                 f"poke16 {pocket + 2:08X} {9 ^ key}", f"poke32 {sym['gBattleTypeFlags']:08X} 0"]
        for slot in range(4):
            lines += [f"poke16 {foe + 0xC + slot * 2:08X} {SPLASH if slot == 0 else 0}", f"poke8 {foe + 0x24 + slot:08X} 40"]
        if not catch:
            lines += [f"poke16 {foe:08X} {MEWTWO}"]
        lines += ["press START 4 40", "press DOWN 4 20", "press A 4 200", "press RIGHT 4 60", "press A 4 60",
                  "dark on", "press A 4 0"]
        # Catching ends in dex and nickname screens; B declines. A miss resumes the arena.
        lines += ["wait 900", "mash B 50 20"] if catch else ["wait 700"]
        lines += ["dark off", f"peek8 {sym['gBattleOutcome']:08X}", f"peek8 {sym['gPlayerPartyCount']:08X}", f"peek8 {active:08X}"]
        out = run("catch" if catch else "miss", lines)
        return max([int(v) for v in re.findall(r"^dark (\d+)", out, re.M)], default=0), peeks(out)

    with ThreadPoolExecutor(2) as pool:
        (dark1, (outcome, party, _)), (dark2, (outcome2, party2, running)) = pool.map(throw, (True, False))
    print(f"catch: longest black {dark1} frames, outcome {outcome} (7 = caught), party {party}")
    print(f"miss: longest black {dark2} frames, outcome {outcome2}, party {party2}, arena active {running}")
    ok = max(dark1, dark2) <= LIMIT and outcome == 7 and party == 2 and party2 == 1 and running == 1
    print("PASS: throws are visible and both outcomes are handled" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    raise SystemExit(main())
