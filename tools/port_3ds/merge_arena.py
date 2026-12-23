#!/usr/bin/env python3
"""Merge Emerald Arena 0.13.0 into an Emerald 3DS source tree.

Applies the hunks of the mod's native-engine.patch that fit, and makes by hand
the ten that the port's own changes displaced. The arena lab (a developer
menu) and the GBA Makefile/linker changes are left out.

usage: merge_arena.py --tree TREE --arena ARENA_CHECKOUT
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

SKIP = ("Makefile", "ld_script.ld")
MANUAL = [
    ("src/battle_main.c", '#include "battle.h"\n', '#include "realtime_arena.h"\n#include "arena_render.h"\n#include "battle.h"\n'),
    ("src/battle_main.c", """        return;
#endif
    gBattleCommunication[ACTIONS_CONFIRMED_COUNT] = 0;
""", """        return;
#endif
    // Only between turns: starting inside a native selection would strand it.
    if (gBattleCommunication[0] == STATE_TURN_START_RECORD
        && gBattleCommunication[1] == STATE_TURN_START_RECORD
        && RealtimeArena_TryStart())
        return;
    gBattleCommunication[ACTIONS_CONFIRMED_COUNT] = 0;
"""),
    ("src/battle_script_commands.c", '#include "battle.h"\n', '#include "realtime_arena.h"\n#include "arena_capture.h"\n#include "battle.h"\n#include "battle_script_commands.h"\n'),
    ("src/battle_script_commands.c",
     "                    PrepareStringBattle(STRINGID_PKMNGAINEDEXP, gBattleStruct->expGetterBattlerId);\n",
     """                    if (!gRealtimeArenaQuietResult)
                        PrepareStringBattle(STRINGID_PKMNGAINEDEXP, gBattleStruct->expGetterBattlerId);
                    else
                    {
                        gArenaResultTelemetry.textsSkipped++;
                        RealtimeArena_QueueExp(gBattleStruct->expGetterMonId, gBattleMoveDamage);
                    }
"""),
    ("src/battle_script_commands.c", """            u8 shakes;

            // We have to use SAFE_DIV here, otherwise using the Master Ball crashes the game
            // The reason this happens is that in the odds calculation the 'ballMultiplier' is zero for the Master Ball
            odds = Sqrt(Sqrt(SAFE_DIV(16711680, odds)));
            odds = SAFE_DIV(1048560, odds);

            for (shakes = 0; shakes < BALL_3_SHAKES_SUCCESS && Random() < odds; shakes++);

            if (gLastUsedItem == ITEM_MASTER_BALL)
                shakes = BALL_3_SHAKES_SUCCESS; // why calculate the shakes before that check?
""", "            u8 shakes = CalculateBallCatchShakes(odds, gLastUsedItem);\n"),
    ("src/overworld.c", '#include "overworld.h"\n', '#include "realtime_arena.h"\n#include "arena_lab.h"\n#include "overworld.h"\n'),
    ("data/battle_scripts_1.s", """	jumpifbyte CMP_EQUAL, sBATTLE_STYLE, OPTIONS_BATTLE_STYLE_SET, BattleScript_FaintedMonSendOutNew
	jumpifcantswitch""", """	jumpifbyte CMP_EQUAL, sBATTLE_STYLE, OPTIONS_BATTLE_STYLE_SET, BattleScript_FaintedMonSendOutNew
	jumpifbyte CMP_EQUAL, gRealtimeArenaQuietResult, TRUE, BattleScript_FaintedMonSendOutNew
	jumpifcantswitch"""),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    ap.add_argument("--arena", type=Path, required=True)
    args = ap.parse_args()
    tree, game = args.tree.resolve(), args.arena.resolve() / "game"

    subprocess.run(["git", "apply", "--reject", "--whitespace=nowarn", *(f"--exclude={s}" for s in SKIP),
                    str(game / "native-engine.patch")], cwd=tree, capture_output=True)
    rejects = {p.relative_to(tree).as_posix()[:-4]: p.read_text(encoding="utf-8").count("\n@@ ")
               for p in tree.rglob("*.rej")}
    expected = {"src/battle_main.c": 2, "src/battle_script_commands.c": 3, "src/overworld.c": 1,
                "src/main_menu.c": 1, "data/battle_scripts_1.s": 1}
    if rejects != expected:
        raise SystemExit(f"unexpected conflicts: {rejects}")
    for rel in rejects:
        (tree / (rel + ".rej")).unlink()
    for rel, old, new in MANUAL:
        path = tree / rel
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise SystemExit(f"{rel}: expected one {old.strip().splitlines()[0]!r}, found {text.count(old)}")
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    shutil.copytree(game / "overlay", tree, dirs_exist_ok=True)
    print(f"merged: {len(expected)} files by hand, the rest by patch")


if __name__ == "__main__":
    main()
