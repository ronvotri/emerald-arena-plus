#!/usr/bin/env python3
"""Exercise every Arena Plus move in a real arena battle and check its outcome.

Starts from a savestate taken inside the first arena battle, gives the move to
the player (then to the opponent), and reads the consequences from memory. Run
verify_first_battle.py on the same ROM first: it leaves before_battle.ss.

usage: verify_arena_moves.py --rom ROM --elf ELF --runner gba_runner --state S.ss
       --source WORKSPACE --workdir DIR
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "arena_plus"))
sys.path.insert(0, str(HERE))
import extend_arena_moves as plus  # noqa: E402
from verify_first_battle import symbols  # noqa: E402

BODY = 76  # sizeof(struct ArenaBody)
MON = 0x58  # sizeof(struct BattlePokemon)
SLEEP, POISON, BURN, FREEZE, PARA, TOXIC = 7, 8, 16, 32, 64, 128
STATUS = {"SING": SLEEP, "SLEEP_POWDER": SLEEP, "HYPNOSIS": SLEEP, "LOVELY_KISS": SLEEP, "SPORE": SLEEP,
          "GRASS_WHISTLE": SLEEP, "STUN_SPORE": PARA, "THUNDER_WAVE": PARA, "GLARE": PARA, "POISON_POWDER": POISON,
          "POISON_GAS": POISON, "TOXIC": TOXIC, "WILL_O_WISP": BURN}
STATS = ["HP", "ATK", "DEF", "SPEED", "SPATK", "SPDEF", "ACC", "EVASION"]


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("rom", "elf", "runner", "state", "source", "workdir"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--nm", default="arm-none-eabi-nm")
    a = ap.parse_args()
    a.workdir.mkdir(parents=True, exist_ok=True)
    ids = {n: int(v) for n, v in re.findall(r"#define MOVE_(\w+)\s+(\d+)",
           (a.source / "include/constants/moves.h").read_text(encoding="utf-8"))}
    sym = symbols(a.elf, a.nm, {"sArena", "gBattleMons", "gRealtimeArenaTelemetry"})
    arena, mons = sym["sArena"], sym["gBattleMons"]
    moves = [r.split("MOVE_")[1].split(",")[0] for r in plus.profile_rows()]
    damaging = set(plus.MELEE) | set(plus.RUSH) | set(plus.SHOT)

    def setup(side: int, move: str) -> list[str]:
        """The user gets only `move`; the other side sleeps unless it must take a status."""
        me, foe = mons + side * MON, mons + (side ^ 1) * MON
        asleep = move not in STATUS and move != "ENDEAVOR"
        out = [f"load {a.state.as_posix()}", "wait 90"]
        for slot in range(4):
            out += [f"poke16 {me + 0xC + slot * 2:08X} {ids[move] if slot == 0 else 0}",
                    f"poke8 {me + 0x24 + slot:08X} {10 if slot == 0 else 0}",
                    f"poke16 {foe + 0xC + slot * 2:08X} {ids['SPLASH'] if slot == 0 else 0}",
                    f"poke8 {foe + 0x24 + slot:08X} {30 if slot == 0 else 0}"]
        for mon in (me, foe):
            out += [f"poke8 {mon + 0x20:08X} 0", f"poke8 {mon + 0x21:08X} 6", f"poke8 {mon + 0x22:08X} 6",
                    f"poke16 {mon + 0x2E:08X} 0"]  # no ability, Bug type, no item
        out += [f"poke16 {me + 0x28:08X} {60 if side == 0 else 40}", f"poke16 {me + 0x2C:08X} 200",
                f"poke16 {foe + 0x28:08X} 600", f"poke16 {foe + 0x2C:08X} 600",
                f"poke8 {me + 0x18 + 6:08X} 12", f"poke8 {foe + 0x18 + 7:08X} 0",
                f"poke32 {me + 0x4C:08X} {PARA if move == 'REFRESH' else 0}",
                f"poke32 {foe + 0x4C:08X} {SLEEP if asleep else 0}",
                f"poke8 {arena + side * BODY + 21:08X} 0"]  # moveSlot
        return out

    def place(side: int) -> list[str]:
        """Open floor, the target 26 pixels straight up."""
        me, foe = arena + side * BODY, arena + (side ^ 1) * BODY
        return [f"poke32 {me:08X} {84 * 256}", f"poke32 {me + 4:08X} {112 * 256}",
                f"poke32 {foe:08X} {84 * 256}", f"poke32 {foe + 4:08X} {86 * 256}"]

    def reads(tag: str) -> list[str]:
        out = [f"tag {tag}"]
        for side in (0, 1):
            m = mons + side * MON
            out += [f"peek16 {m + 0x28:08X}", f"peek32 {m + 0x4C:08X}", f"peek8 {m + 0x24:08X}"]
            out += [f"peek8 {m + 0x18 + i:08X}" for i in range(1, 8)]
        return out + [f"peek16 {frame:08X}"]

    # sArena.frame follows bodies, shots and savedCB1; ArenaShot is 28 bytes.
    slots = int(re.search(r"ARENA_BOLT_SLOTS\s+(\d+)", "\n".join(
        p.read_text(encoding="utf-8", errors="replace") for p in (a.source / "include").glob("arena*.h"))).group(1))
    frame = arena + 2 * BODY + slots * 28 + 4

    def script(job: tuple[int, str]) -> list[str]:
        side, move = job
        out = setup(side, move) + place(side) + reads(f"{side}:{move}:before")
        if side == 0:
            out += ["press UP 1", *place(0), "press UP+A 3"]
            for _ in range(9):
                out += place(0) + ["wait 12"]
        else:
            for _ in range(30):
                out += place(1) + ["wait 12"]
        return out + reads(f"{side}:{move}:after") + ["wait 30"] + reads(f"{side}:{move}:later")

    jobs = [(s, m) for s in (0, 1) for m in moves]
    parts = [jobs[i::5] for i in range(5)]

    def run(i: int) -> str:
        path = a.workdir / f"moves{i}.txt"
        path.write_text("\n".join(l for j in parts[i] for l in script(j)) + "\n", encoding="ascii")
        rom = a.workdir / f"moves{i}.gba"  # own copy: each runner opens ROM.sav
        rom.write_bytes(a.rom.read_bytes())
        r = subprocess.run([str(a.runner.resolve()), str(rom), str(path)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"runner failed: {r.stderr}")
        return r.stdout

    with ThreadPoolExecutor(5) as pool:
        text = "".join(pool.map(run, range(5)))
    got: dict[str, list[int]] = {}
    for line in text.splitlines():
        if line.startswith("tag "):
            cur = got.setdefault(line[4:], [])
        elif line.startswith("peek"):
            cur.append(int(line.split("=")[1], 16))

    failures, idle = [], []
    for side, move in jobs:
        b, n, l = (got[f"{side}:{move}:{k}"] for k in ("before", "after", "later"))
        me, foe = side * 10, (side ^ 1) * 10
        why = []
        if l[20] == n[20]:
            why.append("arena stopped running")
        used = n[me + 2] < b[me + 2]
        if not used:
            if side:
                idle.append(move)  # the AI may rightly decline a move
            else:
                why.append("move was not used")
        elif side == 0:
            if move in damaging and n[foe] >= b[foe]:
                why.append("no damage")
            if move in STATUS and not n[foe + 1] & (STATUS[move]):
                why.append(f"status {n[foe + 1]:#x}")
            for table, who, sign in ((plus.FOE_STAT, foe, -1), (plus.SELF_STAT, me, 1)):
                if move in table:
                    stat, amount = table[move].split(",")
                    i = 2 + STATS.index(stat)
                    want = max(0, min(12, b[who + i] + sign * int(amount)))
                    if n[who + i] != want:
                        why.append(f"{stat} {b[who + i]}->{n[who + i]}, expected {want}")
            if move in plus.SELF_SPECIAL and move not in ("REFRESH", "HAZE") and n[me] <= b[me]:
                why.append("no healing")
            if move == "REFRESH" and n[me + 1]:
                why.append("status not cured")
        if why:
            failures.append(f"{'player' if side == 0 else 'opponent'} {move}: {', '.join(why)}")
    print(f"moves tested: {len(moves)} as player, {len(moves)} as opponent")
    print(f"opponent chose not to use: {len(idle)} {' '.join(idle)}")
    print(f"{'PASS' if not failures else 'FAIL'}: {len(failures)} problems")
    for f in failures:
        print("  " + f)
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
