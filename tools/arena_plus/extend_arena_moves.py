#!/usr/bin/env python3
"""Teach Emerald Arena 0.13.0 more moves and held items ("Arena Plus").

Source-level and fail-closed: every edit needs its exact 0.13.0 anchor. New
moves reuse the arena's existing action kinds and effect art; damage, accuracy,
type chart and status rules stay Emerald's own (see native_extra.inc).

usage: extend_arena_moves.py --workspace WS [--language vi|en]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capture_and_shiny  # noqa: E402
import small_text  # noqa: E402

# type look: (projectile visual, melee visual, palette)
LOOK = {
    "normal": ("STAR", "SLAM", "CREAM"), "fight": ("STAR", "SLAM", "CREAM"), "fly": ("GUST", "WING", "WHITE"),
    "poison": ("ACID", "BITE", "PURPLE"), "ground": ("MUD", "SLAM", "CREAM"), "rock": ("ROCK", "SLAM", "CREAM"),
    "bug": ("STAR", "CLAW", "GREEN"), "ghost": ("SHADE", "ARC", "PURPLE"), "steel": ("STAR", "CLAW", "WHITE"),
    "fire": ("EMBER", "SLAM", "CREAM"), "water": ("WATER", "SLAM", "BLUE"), "grass": ("ABSORB", "LEAF", "GREEN"),
    "elec": ("STAR", "SLAM", "CREAM"), "psy": ("SHADE", "ARC", "PURPLE"), "ice": ("GUST", "SLAM", "BLUE"),
    "dragon": ("STAR", "CLAW", "GREEN"), "dark": ("SHADE", "ARC", "PURPLE"),
}
# name: (type, power used to pace windup and recovery)
MELEE = {
    "KARATE_CHOP": ("fight", 50), "DOUBLE_SLAP": ("normal", 45), "COMET_PUNCH": ("fight", 50), "MEGA_PUNCH": ("normal", 80),
    "ICE_PUNCH": ("ice", 75), "THUNDER_PUNCH": ("elec", 75), "VICE_GRIP": ("normal", 55), "VINE_WHIP": ("grass", 35),
    "DOUBLE_KICK": ("fight", 60), "MEGA_KICK": ("normal", 120), "ROLLING_KICK": ("fight", 60), "FURY_ATTACK": ("normal", 45),
    "FURY_SWIPES": ("normal", 50), "STOMP": ("normal", 65), "BIND": ("normal", 45), "WRAP": ("normal", 45),
    "CLAMP": ("water", 70), "CONSTRICT": ("normal", 20), "LOW_KICK": ("fight", 60), "STRENGTH": ("normal", 80),
    "LICK": ("ghost", 20), "BONE_CLUB": ("ground", 65), "HYPER_FANG": ("normal", 80), "SUPER_FANG": ("normal", 80),
    "DIZZY_PUNCH": ("normal", 70), "TRIPLE_KICK": ("fight", 60), "THIEF": ("dark", 40), "COVET": ("normal", 40),
    "FLAIL": ("normal", 60), "REVERSAL": ("fight", 60), "RETURN": ("normal", 80), "FRUSTRATION": ("normal", 80),
    "DYNAMIC_PUNCH": ("fight", 100), "IRON_TAIL": ("steel", 100), "METAL_CLAW": ("steel", 50), "VITAL_THROW": ("fight", 70),
    "PURSUIT": ("dark", 40), "RAPID_SPIN": ("normal", 20), "ROCK_SMASH": ("fight", 40), "FAKE_OUT": ("normal", 160),
    "FACADE": ("normal", 70), "FOCUS_PUNCH": ("fight", 160), "SMELLING_SALT": ("normal", 60), "REVENGE": ("fight", 60),
    "BRICK_BREAK": ("fight", 75), "KNOCK_OFF": ("dark", 30), "ENDEAVOR": ("normal", 70), "SECRET_POWER": ("normal", 70),
    "ARM_THRUST": ("fight", 45), "NEEDLE_ARM": ("grass", 60), "POISON_FANG": ("poison", 50), "CRUSH_CLAW": ("normal", 75),
    "SKY_UPPERCUT": ("fight", 85), "POISON_TAIL": ("poison", 50), "FURY_CUTTER": ("bug", 30), "THRASH": ("normal", 110),
    "OUTRAGE": ("dragon", 110), "PETAL_DANCE": ("grass", 100), "RAGE": ("normal", 25), "PAY_DAY": ("normal", 40),
}
RUSH = {
    "HORN_ATTACK": ("normal", 65), "TAKE_DOWN": ("normal", 90), "DOUBLE_EDGE": ("normal", 120), "DRILL_PECK": ("fly", 80),
    "SUBMISSION": ("fight", 80), "WATERFALL": ("water", 80), "JUMP_KICK": ("fight", 70), "HI_JUMP_KICK": ("fight", 85),
    "FLAME_WHEEL": ("fire", 60), "SPARK": ("elec", 65), "VOLT_TACKLE": ("elec", 120), "SKULL_BASH": ("normal", 130),
    "SKY_ATTACK": ("fly", 150),
}
SHOT = {
    "RAZOR_WIND": ("fly", 90), "SAND_TOMB": ("ground", 50), "FIRE_SPIN": ("fire", 50), "WHIRLPOOL": ("water", 50),
    "PIN_MISSILE": ("bug", 45), "TWINEEDLE": ("bug", 50), "POISON_STING": ("poison", 20), "SONIC_BOOM": ("normal", 50),
    "ICE_BEAM": ("ice", 95), "PSYBEAM": ("psy", 65), "BUBBLE_BEAM": ("water", 65), "RAZOR_LEAF": ("grass", 55),
    "DRAGON_RAGE": ("dragon", 70), "THUNDERBOLT": ("elec", 95), "THUNDER": ("elec", 120), "EARTHQUAKE": ("ground", 100),
    "MAGNITUDE": ("ground", 70), "CONFUSION": ("psy", 50), "EGG_BOMB": ("normal", 100), "SMOG": ("poison", 20),
    "SLUDGE": ("poison", 65), "SPIKE_CANNON": ("normal", 60), "BARRAGE": ("normal", 45), "PSYWAVE": ("psy", 60),
    "BONEMERANG": ("ground", 90), "TRI_ATTACK": ("normal", 80), "POWDER_SNOW": ("ice", 40), "SLUDGE_BOMB": ("poison", 90),
    "OCTAZOOKA": ("water", 65), "ZAP_CANNON": ("elec", 110), "BONE_RUSH": ("ground", 70), "HIDDEN_POWER": ("normal", 65),
    "TWISTER": ("dragon", 40), "ANCIENT_POWER": ("rock", 60), "UPROAR": ("normal", 60), "HEAT_WAVE": ("fire", 100),
    "ERUPTION": ("fire", 140), "WATER_SPOUT": ("water", 140), "LUSTER_PURGE": ("psy", 70), "MIST_BALL": ("psy", 70),
    "HYPER_VOICE": ("normal", 90), "WEATHER_BALL": ("normal", 50), "AIR_CUTTER": ("fly", 55), "OVERHEAT": ("fire", 140),
    "SILVER_WIND": ("bug", 60), "EXTRASENSORY": ("psy", 80), "MUDDY_WATER": ("water", 95), "BULLET_SEED": ("grass", 35),
    "ICICLE_SPEAR": ("ice", 35), "SIGNAL_BEAM": ("bug", 75), "PSYCHO_BOOST": ("psy", 140), "MAGICAL_LEAF": ("grass", 60),
    "ROCK_BLAST": ("rock", 70), "WATER_PULSE": ("water", 60), "DREAM_EATER": ("psy", 100),
    "BLAST_BURN": ("fire", 250), "HYDRO_CANNON": ("water", 250), "FRENZY_PLANT": ("grass", 250),
}
FOE_STATUS = {  # powders, glares and songs: a short cone, like Leer
    "SING": "CREAM", "SLEEP_POWDER": "GREEN", "HYPNOSIS": "PURPLE", "LOVELY_KISS": "PURPLE", "SPORE": "GREEN",
    "GRASS_WHISTLE": "GREEN", "STUN_SPORE": "GREEN", "THUNDER_WAVE": "CREAM", "GLARE": "PURPLE", "POISON_POWDER": "PURPLE",
    "POISON_GAS": "PURPLE", "TOXIC": "PURPLE", "WILL_O_WISP": "CREAM",
}
FOE_STAT = {"CHARM": "ATK,2", "FEATHER_DANCE": "ATK,2", "SCARY_FACE": "SPEED,2", "COTTON_SPORE": "SPEED,2",
            "METAL_SOUND": "SPDEF,2", "FAKE_TEARS": "SPDEF,2", "SWEET_SCENT": "EVASION,1", "KINESIS": "ACC,1", "FLASH": "ACC,1"}
SELF_STAT = {"SWORDS_DANCE": "ATK,2", "MEDITATE": "ATK,1", "SHARPEN": "ATK,1", "WITHDRAW": "DEF,1", "BARRIER": "DEF,2",
             "ACID_ARMOR": "DEF,2", "IRON_DEFENSE": "DEF,2", "AMNESIA": "SPDEF,2", "TAIL_GLOW": "SPATK,2",
             "MINIMIZE": "EVASION,1", "BULK_UP": "ATK,1", "CALM_MIND": "SPATK,1", "DRAGON_DANCE": "ATK,1", "COSMIC_POWER": "DEF,1"}
SELF_SPECIAL = ["RECOVER", "SLACK_OFF", "SOFT_BOILED", "MILK_DRINK", "MORNING_SUN", "SYNTHESIS", "MOONLIGHT", "REST", "REFRESH", "HAZE"]


def row(move, speed, kind, anim, windup, active, recovery, reach, radius, visual, palette, cone=1):
    assert all(0 <= v <= 255 for v in (windup, active, recovery, reach, radius)), move
    return (f"    {{MOVE_{move},{speed},ARENA_MOVE_{kind},{anim},{windup},{active},{recovery},{reach},{radius},"
            f"ARENA_VIS_{visual},ARENA_MOVE_{palette},{cone}}},")


def profile_rows() -> list[str]:
    rows = []
    for name, (t, power) in MELEE.items():
        rows.append(row(name, 0, "MELEE", 3, min(60, 7 + power // 8 if power < 150 else 50), 8,
                        25 + power // 2 + (50 if name == "FAKE_OUT" else 0), 36 + power // 12, 0, LOOK[t][1], LOOK[t][2]))
    for name, (t, power) in RUSH.items():
        rows.append(row(name, 1024 + power * 2, "RUSH", 3, 10 + power // 8, 16, 30 + power * 5 // 8, 78, 28,
                        "RUSH", LOOK[t][2]))
    for name, (t, power) in SHOT.items():
        rows.append(row(name, 640 if name in ("EARTHQUAKE", "MAGNITUDE") else 960, "PROJECTILE", 2,
                        min(60, 11 + power // 6), 1, min(200, 28 + power * 3 // 5 + (40 if power == 250 else 0)),
                        min(186, 135 + power // 3), min(18, 9 + power // 14), LOOK[t][0], LOOK[t][2]))
    for name, palette in FOE_STATUS.items():
        rows.append(row(name, 0, "CONE", 2, 24, 14, 100, 66, 0, "LEER", palette))
    for name in FOE_STAT:
        rows.append(row(name, 0, "CONE", 4, 20, 14, 80, 70, 0, "LEER", "PURPLE"))
    for name in SELF_STAT:
        rows.append(row(name, 0, "SELF", 4, 22, 16, 100, 0, 0, "SLAM", "WHITE"))
    for name in SELF_SPECIAL:
        rows.append(row(name, 0, "SELF", 4, 40, 16, 180, 0, 0, "SLAM", "GREEN"))
    rows.append(row("DETECT", 0, "SELF", 4, 0, 60, 160, 0, 0, "STAR", "BLUE"))
    return rows


def replace(path: Path, pairs: list[tuple[str, str]]) -> None:
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"{path.name}: expected one anchor, found {text.count(old)}: {old[:90]!r}")
        text = text.replace(old, new)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


def stat_cases(table: dict[str, str], sign: str) -> str:
    out = ""
    for move, spec in table.items():
        stat, amount = spec.split(",")
        out += f"    case MOVE_{move}: *stat=STAT_{stat}; return {sign}{amount};\n"
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--language", choices=("vi", "en"), default="vi")
    args = ap.parse_args()
    ws = args.workspace
    rows = profile_rows()

    replace(ws / "include/arena_moves.h", [
        ("const struct ArenaMoveProfile *ArenaMoves_Get(u16 move);\n",
         "const struct ArenaMoveProfile *ArenaMoves_Get(u16 move);\n"
         "bool8 ArenaMoves_IsExtra(u16 move); // added by Arena Plus\n"
         "u8 ArenaExtra_SpecialKind(u16 move);\n"
         "bool8 ArenaExtra_AiUseful(u8 side, u16 move);\n"
         "bool8 ArenaExtra_ResolveSpecial(u8 attacker, u8 target, u16 move);\n"
         "bool8 ArenaExtra_ItemAllowed(u8 holdEffect);\n"
         "u16 ArenaExtra_Recoil(u8 attacker, u16 move, u16 dealt);\n")])

    moves = ws / "src/arena_moves.c"
    text = moves.read_bytes().decode("utf-8").replace("\r\n", "\n")
    head, rest = text.split("sProfiles[] =\n{\n", 1)
    body, tail = rest.split("\n};", 1)
    body = body.rstrip()
    stock = sum(line.strip().startswith("{MOVE_") for line in body.splitlines())
    known = {line.strip()[1:].split(",")[0] for line in body.splitlines() if line.strip().startswith("{MOVE_")}
    added = [r.strip()[1:].split(",")[0] for r in rows]
    if len(set(added)) != len(added) or known & set(added):
        raise SystemExit(f"duplicate profiles: {sorted(known & set(added))}")
    if not body.endswith(","):
        body += ","
    anchor = "u8 ArenaMoves_Beam(u16 move)\n"
    tail = "\n};" + tail
    getter = "const struct ArenaMoveProfile *ArenaMoves_Get(u16 move)\n"
    if tail.count(getter) != 1 or anchor not in tail:
        raise SystemExit("arena_moves.c: unexpected layout")
    tail = tail.replace(getter, "// Moves appended by Arena Plus follow the stock table.\n"
                        "bool8 ArenaMoves_IsExtra(u16 move)\n{\n"
                        "    const struct ArenaMoveProfile *p = ArenaMoves_Get(move);\n"
                        f"    return p && p - sProfiles >= {stock};\n}}\n\n" + getter)
    moves.write_bytes((head + "sProfiles[] =\n{\n" + body + "\n    // Arena Plus\n" + "\n".join(rows) + tail).encode("utf-8"))

    (ws / "src/arena_extra_native.inc").write_text((HERE / "native_extra.inc").read_text(encoding="utf-8"),
                                                   encoding="utf-8", newline="\n")
    replace(ws / "src/battle_script_commands.c", [
        ("s32 RealtimeArena_ResolveDamage(u8 attacker, u8 target, u16 move)\n{",
         '#include "arena_moves.h"\n#include "gpu_regs.h"\n#include "arena_extra_native.inc"\n'
         "s32 RealtimeArena_ResolveDamage(u8 attacker, u8 target, u16 move)\n{"),
        ("    gBattlescriptCurrInstr = scratch;\n    Cmd_accuracycheck();\n    // Native accuracy calls",
         "    gBattlescriptCurrInstr = scratch;\n    ArenaExtra_PrePower(attacker, target, move);\n"
         "    Cmd_accuracycheck();\n    // Native accuracy calls"),
        ("        if (move == MOVE_NIGHT_SHADE || move == MOVE_SEISMIC_TOSS)\n        {",
         "        if (ArenaExtra_FixedDamage(attacker, target, move))\n            ;\n"
         "        else if (move == MOVE_NIGHT_SHADE || move == MOVE_SEISMIC_TOSS)\n        {"),
        ("    result = (gMoveResultFlags & MOVE_RESULT_NO_EFFECT) ? 0 : gBattleMoveDamage;\n",
         "    result = (gMoveResultFlags & MOVE_RESULT_NO_EFFECT) ? 0 : gBattleMoveDamage;\n"
         "    result = ArenaExtra_PostDamage(attacker, move, result);\n"),
        ("        gBattleMons[attacker].ability=oldAbility;\n    }\n    return TRUE;\n}",
         "        gBattleMons[attacker].ability=oldAbility;\n    }\n    ArenaExtra_StatusBerry(target);\n    return TRUE;\n}"),
        ("    if (!gBattleMons[target].hp) return 0;\n    if((move==MOVE_BODY_SLAM",
         "    ArenaExtra_SelfEffects(attacker, move);\n    if (!gBattleMons[target].hp) return 0;\n"
         "    result |= ArenaExtra_Secondary(attacker, target, move);\n    if((move==MOVE_BODY_SLAM"),
        ("    case MOVE_SCREECH: *stat=STAT_DEF; return -2;\n",
         "    case MOVE_SCREECH: *stat=STAT_DEF; return -2;\n" + stat_cases(FOE_STAT, "-")),
        ("    case MOVE_AGILITY: *stat=STAT_SPEED; return 2;\n",
         "    case MOVE_AGILITY: *stat=STAT_SPEED; return 2;\n" + stat_cases(SELF_STAT, "")),
        ("    if(!delta)return FALSE;\n    affected=self?attacker:target;\n",
         "    if(!delta)return FALSE;\n    if(!self && ArenaExtra_Soundproof(target,move))return FALSE;\n"
         "    if(self)ArenaExtra_MoreStats(attacker,move);\n    affected=self?attacker:target;\n"),
    ])

    ability = "    case ABILITY_NONE:\n    case ABILITY_OVERGROW:\n"
    replace(ws / "src/realtime_arena.c", [
        ("             && IS_BATTLER_OF_TYPE(side,TYPE_FIRE)))\n        return FALSE;",
         "             && IS_BATTLER_OF_TYPE(side,TYPE_FIRE))\n"
         "        && !ArenaExtra_ItemAllowed(GetItemHoldEffect(gBattleMons[side].item)))\n        return FALSE;"),
        (ability, "    case ABILITY_STENCH: // No battle effect in Generation III.\n"
                  "    case ABILITY_SOUNDPROOF: // Applied by arena_extra_native.inc.\n" + ability),
        ("    if(move==MOVE_PROTECT){GuardStart(side);return;}",
         "    if(move==MOVE_PROTECT||move==MOVE_DETECT){GuardStart(side);return;}"),
        ("    if(!gBattleMoves[move].power)\n    {\n        u8 stat=STAT_ATK;bool8 self;\n"
         "        s8 delta=RealtimeArena_StatChange(move,&stat,&self);\n        bool8 worked=",
         "    if(ArenaExtra_SpecialKind(move))\n    {\n"
         "        u8 affected=ArenaExtra_SpecialKind(move)==2?side:targetSide;\n"
         "        bool8 done=ArenaExtra_ResolveSpecial(side,targetSide,move);\n"
         "        ArenaFeedback_Impact(affected,sArena.bodies[affected].x/Q,sArena.bodies[affected].y/Q,\n"
         "            STAT_SPEED|(affected==side?256:0),done?ARENA_FEEDBACK_STAT:ARENA_FEEDBACK_MISS);\n"
         "        sArena.hudDirty=TRUE;return;\n    }\n"
         "    if(!gBattleMoves[move].power)\n    {\n        u8 stat=STAT_ATK;bool8 self;\n"
         "        s8 delta=RealtimeArena_StatChange(move,&stat,&self);\n        bool8 worked="),
        ("        if(move==MOVE_ABSORB || move==MOVE_MEGA_DRAIN || move==MOVE_GIGA_DRAIN || move==MOVE_LEECH_LIFE)\n",
         "        {\n            // Recoil never knocks the user out: the arena resolves one faint at a time.\n"
         "            u16 recoil=ArenaExtra_Recoil(side,move,dealt),left=gBattleMons[side].hp;\n"
         "            if(recoil&&left)\n            {\n                left=left>recoil?left-recoil:1;\n"
         "                gBattleMons[side].hp=left;\n"
         "                SetMonData(side?&gEnemyParty[gBattlerPartyIndexes[side]]:\n"
         "                           &gPlayerParty[gBattlerPartyIndexes[side]],MON_DATA_HP,&left);\n            }\n        }\n"
         "        if(move==MOVE_ABSORB || move==MOVE_MEGA_DRAIN || move==MOVE_GIGA_DRAIN || move==MOVE_LEECH_LIFE || move==MOVE_DREAM_EATER)\n"),
        ("        if(hp || move==MOVE_SUPERPOWER ||", "        if(hp || ArenaMoves_IsExtra(move) || move==MOVE_SUPERPOWER ||"),
        ("            if(move==MOVE_FOCUS_ENERGY)useful=",
         "            if(ArenaExtra_SpecialKind(move))useful=ArenaExtra_AiUseful(1,move);\n"
         "            if(move==MOVE_FOCUS_ENERGY)useful="),
        ("        if(move==MOVE_ROLLOUT&&AiTypeValue(move))score+=45;",
         "        // Variable-power and multi-hit moves list a token base power.\n"
         "        if(ArenaMoves_IsExtra(move)&&gBattleMoves[move].power&&gBattleMoves[move].power<30&&AiTypeValue(move))score+=50;\n"
         "        if(move==MOVE_DREAM_EATER&&!(gBattleMons[0].status1&STATUS1_SLEEP))score=-1000;\n"
         "        else if(move==MOVE_ROLLOUT&&AiTypeValue(move))score+=45;"),
        ("profile->move!=MOVE_PROTECT&&", "profile->move!=MOVE_PROTECT&&profile->move!=MOVE_DETECT&&"),
    ])
    replace(ws / "src/arena_move_fx.c", [
        ("gBattleMons[side].moves[slot]==MOVE_PROTECT||",
         "gBattleMons[side].moves[slot]==MOVE_PROTECT||gBattleMons[side].moves[slot]==MOVE_DETECT||"),
        ("||gBattleMons[i].moves[j]==MOVE_PROTECT)", "||gBattleMons[i].moves[j]==MOVE_PROTECT||gBattleMons[i].moves[j]==MOVE_DETECT)"),
    ])
    # Stock 0.13.0 keeps the classic screen blanked after the bag closes, which is
    # right for a Potion but hides the whole throw when a ball was chosen.
    replace(ws / "src/battle_main.c", [
        ("        gLastUsedItem=gBattleBufferB[0][1]|(gBattleBufferB[0][2]<<8);\n    else UpdateBattlerPartyOrdersOnSwitch();\n",
         "    {\n        gLastUsedItem=gBattleBufferB[0][1]|(gBattleBufferB[0][2]<<8);\n"
         "        if(gLastUsedItem<=LAST_BALL && gRealtimeArenaQuietIntro)\n        {\n"
         "            gRealtimeArenaQuietIntro=FALSE;\n"
         "            SetGpuReg(REG_OFFSET_DISPCNT,gArenaQuietDisplay);\n        }\n    }\n"
         "    else UpdateBattlerPartyOrdersOnSwitch();\n")])
    # Skipping the battle intro also skips the only code that opens the display
    # windows, so everything after the Pokédex page (the nickname question) was black.
    replace(ws / "src/battle_script_commands.c", [
        ("    case 3:\n        InitBattleBgsVideo();\n        LoadBattleTextboxAndBackground();\n        gBattle_BG3_X = 256;\n",
         "    case 3:\n        InitBattleBgsVideo();\n"
         "        SetGpuReg(REG_OFFSET_WININ, WININ_WIN0_BG_ALL | WININ_WIN0_OBJ | WININ_WIN0_CLR"
         " | WININ_WIN1_BG_ALL | WININ_WIN1_OBJ | WININ_WIN1_CLR);\n"
         "        SetGpuReg(REG_OFFSET_WINOUT, WINOUT_WIN01_BG_ALL | WINOUT_WIN01_OBJ | WINOUT_WIN01_CLR"
         " | WINOUT_WINOBJ_BG_ALL | WINOUT_WINOBJ_OBJ | WINOUT_WINOBJ_CLR);\n"
         "        LoadBattleTextboxAndBackground();\n        gBattle_BG3_X = 256;\n")])
    capture_and_shiny.apply(ws, replace)
    small_text.apply(ws, replace, args.language == "vi")
    print(f"arena moves: {stock} stock + {len(rows)} added")


if __name__ == "__main__":
    main()
