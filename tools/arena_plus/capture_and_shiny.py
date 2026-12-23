"""Arena Plus: throw any ball inside the arena, and make shiny Pokémon visible there.

- A ball chosen in the bag aims and flies in the arena instead of switching to
  the classic screen. L+R keeps throwing the kind chosen last, except the Master
  Ball, which is only thrown when picked from the bag.
- After a catch Emerald's own script does the Pokédex page, the nickname and the
  party or PC, so nothing about storage is reimplemented here.
- Arena art has one palette per species. shiny_palettes.py derives the shiny
  ones; an entry sparkle and a message announce them, and a wild shiny is never
  knocked out: it keeps 1 HP.
"""
from __future__ import annotations

from pathlib import Path

import shiny_palettes

SHINY_C = r'''
// Arena Plus: the ball L+R throws, and one chosen from the bag waiting to be aimed.
EWRAM_DATA u16 gArenaCaptureBall = 0;
EWRAM_DATA u8 gArenaCaptureFromBag = FALSE;
EWRAM_DATA u8 gArenaCaughtPending = FALSE;
static EWRAM_DATA u8 sShinyClock = 0;

static bool8 ArenaIsShiny(u8 side)
{
    return IsShinyOtIdPersonality(gBattleMons[side].otId, gBattleMons[side].personality);
}

// A wild shiny is worth more caught than beaten, and real-time hits are easy to
// misjudge, so nothing in the arena takes its last hit point.
static bool8 ArenaSparesShiny(u8 side)
{
    return side == 1 && !(gBattleTypeFlags & BATTLE_TYPE_TRAINER) && ArenaIsShiny(side);
}

static const u16 *ArenaPalette(u8 side)
{
    const struct ArenaSpriteSet *art = sArena.bodies[side].art;
    return ArenaIsShiny(side) ? ArenaSprites_ShinyPalette(art) : art->palette;
}
'''

CAPTURE_HELPERS = r'''
static void ArenaExit(bool8 fainted);
static EWRAM_DATA u8 sCaptureBag = FALSE; // aiming a ball picked from the bag

// Keep the last ball chosen while any are left; never fall back to a Master Ball.
static u16 CaptureBall(void)
{
    static const u16 order[] = {ITEM_POKE_BALL, ITEM_GREAT_BALL, ITEM_ULTRA_BALL, ITEM_PREMIER_BALL,
        ITEM_LUXURY_BALL, ITEM_REPEAT_BALL, ITEM_TIMER_BALL, ITEM_NEST_BALL, ITEM_NET_BALL, ITEM_DIVE_BALL};
    u32 i;
    if (gArenaCaptureBall && (gArenaCaptureBall != ITEM_MASTER_BALL || sCaptureBag || gArenaCaptureFromBag)
        && CheckBagHasItem(gArenaCaptureBall, 1))
        return gArenaCaptureBall;
    for (i = 0; i < ARRAY_COUNT(order); i++)
        if (CheckBagHasItem(order[i], 1))
            return gArenaCaptureBall = order[i];
    return gArenaCaptureBall = ITEM_POKE_BALL;
}

// "GREAT BALL 12"; the tiny lettering has no lower-case or accented letters.
static void CaptureStockText(u8 *text, u16 ball, u16 stock)
{
    u8 *end = StringCopy(text, GetItemName(ball));
    for (; *text != EOS; text++)
        if (*text == CHAR_e_ACUTE)
            *text = CHAR_E;
    *end++ = CHAR_SPACE;
    ConvertIntToDecimalStringN(end, stock, STR_CONV_MODE_LEFT_ALIGN, 3);
}

// Entry cue, once per encounter: Emerald's shiny sound, stars and a notice.
static void ShinyTick(void)
{
    struct ArenaBody *enemy = &sArena.bodies[1];
    if (sShinyClock >= 60 || sArena.paused || !ArenaIsShiny(1))
        return;
    if (!sShinyClock++)
    {
        PlaySE(SE_SHINY);
        CaptureMessage(10, 240);
    }
    if (sShinyClock % 12 == 1)
        ArenaFeedback_Capture(enemy->x / Q, enemy->y / Q - 6);
}

'''

BALL_ART_OLD = '''    LZDecompressWram(gBallGfx_Poke,tiles);
    LZDecompressWram(gBallPal_Poke,palette);
    for(i=0;i<sizeof(tiles);i++)
    {
        u8 a=pixels[i]&15,b=pixels[i]>>4;
        // The native asset uses exactly indices 0..7. Preserve transparency.
        if(a>7||b>7)return;
        pixels[i]=(a?a+2:0)|((b?b+2:0)<<4);
    }
'''
BALL_ART_NEW = '''    {
        u8 kind=ItemIdToBallId(CaptureBall());
        LZDecompressWram(gBallSpriteSheets[kind].data,tiles);
        LZDecompressWram(gBallSpritePalettes[kind].data,palette);
        // Seven spare colours are free. A ball that needs more keeps the standard look.
        for(i=0;i<sizeof(tiles);i++)
            if((pixels[i]&15)>7||(pixels[i]>>4)>7)
            {
                LZDecompressWram(gBallGfx_Poke,tiles);
                LZDecompressWram(gBallPal_Poke,palette);
                break;
            }
    }
    for(i=0;i<sizeof(tiles);i++)
    {
        u8 a=pixels[i]&15,b=pixels[i]>>4;
        // The native asset uses exactly indices 0..7. Preserve transparency.
        if(a>7||b>7)return;
        pixels[i]=(a?a+2:0)|((b?b+2:0)<<4);
    }
'''


def apply(ws: Path, replace) -> None:
    count = shiny_palettes.write(ws)
    replace(ws / "include/arena_sprites.h", [
        ("const struct ArenaSpriteSet *ArenaSprites_Get(u16 species);\n",
         "const struct ArenaSpriteSet *ArenaSprites_Get(u16 species);\n"
         "const u16 *ArenaSprites_ShinyPalette(const struct ArenaSpriteSet *set);\n")])
    replace(ws / "src/arena_sprites.c", [
        ("const struct ArenaSpriteSet *ArenaSprites_Get(u16 species)\n{",
         '#include "arena_shiny_palettes.inc"\n\n'
         "const u16 *ArenaSprites_ShinyPalette(const struct ArenaSpriteSet *set)\n{\n"
         "    return sArenaShinyPalettes[set - sPmdSets];\n}\n\n"
         "const struct ArenaSpriteSet *ArenaSprites_Get(u16 species)\n{")])

    replace(ws / "include/arena_capture.h", [
        ("void RealtimeArena_FinishCapture(void);\n",
         "void RealtimeArena_FinishCapture(void);\n"
         "extern u16 gArenaCaptureBall;\nextern u8 gArenaCaptureFromBag;\nextern u8 gArenaCaughtPending;\n")])

    award_start = "static bool8 CaptureAward(void)\n{"
    path = ws / "src/arena_capture.inc"
    text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    start = text.index(award_start)
    end = text.index("\n}\n", start) + 3
    # Emerald's script gives the Pokémon; here only its battle state is recorded.
    text = text[:start] + '''static bool8 CaptureAward(void)
{
    struct Pokemon *mon=&gEnemyParty[gBattlerPartyIndexes[1]];
    u16 ball=gLastUsedItem;
    SetMonData(mon,MON_DATA_HP,&gBattleMons[1].hp);
    SetMonData(mon,MON_DATA_STATUS,&gBattleMons[1].status1);
    SetMonData(mon,MON_DATA_POKEBALL,&ball);
    gArenaCaptureTelemetry.caught++;
    sCapture.notice=0;sArena.hudDirty=TRUE;
    return TRUE;
}
''' + text[end:]
    path.write_bytes(text.encode("utf-8"))

    replace(path, [
        ("static void DestroyShot(struct ArenaShot *shot);\n",
         "static void DestroyShot(struct ArenaShot *shot);\nstatic void CaptureMessage(u8 message, u16 frames);\n" + CAPTURE_HELPERS),
        ('static const u8 sCaptureWait[] = _("...");\n',
         'static const u8 sCaptureWait[] = _("...");\n'
         'static const u8 sCaptureBagAim[] = _("A: THROW   B: CANCEL");\n'
         'static const u8 sCaptureShiny[] = _("A SHINY POKEMON!");\n'),
        ("    sCaptureParty, sCapturePC, sCaptureEmpty, sCaptureFull, sCaptureWait\n};",
         "    sCaptureParty, sCapturePC, sCaptureEmpty, sCaptureFull, sCaptureWait, sCaptureBagAim, sCaptureShiny\n};"),
        ("    u16 stock=CountTotalItemQuantityInBag(ITEM_POKE_BALL);\n",
         "    u16 ball=sCapture.state>=ARENA_CAPTURE_THROW?gLastUsedItem:CaptureBall();\n"
         "    u16 stock=CountTotalItemQuantityInBag(ball);\n"),
        ("            ConvertIntToDecimalStringN(StringCopy(text,sCaptureCount),stock,STR_CONV_MODE_LEFT_ALIGN,3);\n"
         "            HudTinyWindow(2,192,10,text,4,9);\n",
         "            CaptureStockText(text,ball,stock);\n            HudTinyWindow(2,154,10,text,4,17);\n"),
        (BALL_ART_OLD, BALL_ART_NEW),
        ("    gArenaCaptureTelemetry.balls=CountTotalItemQuantityInBag(ITEM_POKE_BALL);\n    {\n        const struct ObjectEventGraphicsInfo",
         "    gArenaCaptureTelemetry.balls=CountTotalItemQuantityInBag(gArenaCaptureBall);\n    sCaptureBag=FALSE;\n"
         "    if(!sCapture.ready)gArenaCaptureFromBag=FALSE;\n    {\n        const struct ObjectEventGraphicsInfo"),
        ("    if(!CheckBagHasItem(ITEM_POKE_BALL,1))\n", "    if(!CheckBagHasItem(CaptureBall(),1))\n"),
        ("    if(sCapture.state==ARENA_CAPTURE_IDLE && held && !sCapture.heldLatch\n",
         "    if(sCapture.state==ARENA_CAPTURE_IDLE && ((held && !sCapture.heldLatch) || gArenaCaptureFromBag)\n"),
        ("        sCapture.heldLatch=TRUE;\n        if(!CaptureCanThrow())return;\n",
         "        sCapture.heldLatch=held;\n        sCaptureBag=gArenaCaptureFromBag;gArenaCaptureFromBag=FALSE;\n"
         "        if(!CaptureCanThrow()){sCaptureBag=FALSE;return;}\n"),
        ("        CaptureMessage(1,1);\n", "        CaptureMessage(sCaptureBag?9:1,1);\n"),
        ("        gArenaCaptureTelemetry.cancelled++;CaptureReset();CaptureMessage(0,90);return;\n",
         "        gArenaCaptureTelemetry.cancelled++;sCaptureBag=FALSE;CaptureReset();CaptureMessage(0,90);return;\n"),
        ("    if(held)\n    {\n        s16 dx=", "    if(sCaptureBag?!JOY_NEW(A_BUTTON):held)\n    {\n        s16 dx="),
        ("    if(!CaptureCanThrow() || !RemoveBagItem(ITEM_POKE_BALL,1)){CaptureReset();return;}\n",
         "    if(!CaptureCanThrow() || !RemoveBagItem(gArenaCaptureBall,1)){sCaptureBag=FALSE;CaptureReset();return;}\n"),
        ("    gArenaCaptureTelemetry.throws++;\n    gArenaCaptureTelemetry.balls=CountTotalItemQuantityInBag(ITEM_POKE_BALL);\n"
         "    gLastUsedItem=ITEM_POKE_BALL;\n"
         "    if(gBattleResults.catchAttempts[ITEM_POKE_BALL-ITEM_ULTRA_BALL]<255)\n"
         "        gBattleResults.catchAttempts[ITEM_POKE_BALL-ITEM_ULTRA_BALL]++;\n",
         "    gArenaCaptureTelemetry.throws++;\n    gLastUsedItem=gArenaCaptureBall;\n    sCaptureBag=FALSE;\n"
         "    gArenaCaptureTelemetry.balls=CountTotalItemQuantityInBag(gLastUsedItem);\n"
         "    if(gLastUsedItem==ITEM_MASTER_BALL)gBattleResults.usedMasterBall=TRUE;\n"
         "    else if(gBattleResults.catchAttempts[gLastUsedItem-ITEM_ULTRA_BALL]<255)\n"
         "        gBattleResults.catchAttempts[gLastUsedItem-ITEM_ULTRA_BALL]++;\n"),
        ("CalculateBallCatchShakes(CalculateBallCatchOdds(1,ITEM_POKE_BALL),ITEM_POKE_BALL)",
         "gLastUsedItem==ITEM_MASTER_BALL?4:CalculateBallCatchShakes(CalculateBallCatchOdds(1,gLastUsedItem),gLastUsedItem)"),
        ("        if(t==12)PlayBGM(MUS_CAUGHT);\n", ""),  # the native script plays it
        ("        if(t>=100)\n        {\n            sArena.active=FALSE;gRealtimeArenaTelemetry.active=FALSE;\n"
         "            gRealtimeArenaTelemetry.exits++;\n            gRealtimeArenaQuietResult=TRUE;\n"
         "            gArenaResultTelemetry.started=gMain.vblankCounter1;\n            gMain.callback1=sArena.savedCB1;\n"
         "            RealtimeArena_FinishCapture();SetMainCallback2(BattleMainCB2);\n        }\n",
         "        if(t>=50)\n        {\n            // Emerald takes over: Pokédex page, nickname, party or PC.\n"
         "            gArenaCaughtPending=TRUE;\n            ArenaExit(FALSE);\n            return;\n        }\n"),
    ])

    replace(ws / "src/realtime_arena.c", [
        ('#include "arena_rollout.inc"\n', SHINY_C + '#include "arena_rollout.inc"\n'),
        ('#include "constants/songs.h"\n', '#include "constants/songs.h"\n#include "battle_anim.h"\n#include "pokeball.h"\n'),
        ("            LoadPalette(body->art->palette, OBJ_PLTT_ID(i), PLTT_SIZE_4BPP);\n",
         "            LoadPalette(ArenaPalette(i), OBJ_PLTT_ID(i), PLTT_SIZE_4BPP);\n"),
        ("void RealtimeArena_ResetBattle(void)\n{\n",
         "void RealtimeArena_ResetBattle(void)\n{\n    sShinyClock = 0;\n    gArenaCaptureFromBag = gArenaCaughtPending = FALSE;\n"),
        ("    if(!ClashBusy()&&!GuardBusy()&&!SpecialBusy(0)&&!SpecialBusy(1))CaptureInput();\n",
         "    ShinyTick();\n    if(!ClashBusy()&&!GuardBusy()&&!SpecialBusy(0)&&!SpecialBusy(1))CaptureInput();\n"),
        ("    u8 targetSide=side^1;\n    struct ArenaBody *target=&sArena.bodies[targetSide];\n    if(damage>0)\n",
         "    u8 targetSide=side^1;\n    struct ArenaBody *target=&sArena.bodies[targetSide];\n"
         "    if(damage>=gBattleMons[targetSide].hp && ArenaSparesShiny(targetSide))damage=gBattleMons[targetSide].hp-1;\n"
         "    if(damage>0)\n"),
        ("    else if(move==MOVE_FALSE_SWIPE && !(gMoveResultFlags&MOVE_RESULT_NO_EFFECT))\n",
         "    else if((move==MOVE_FALSE_SWIPE || ArenaSparesShiny(targetSide)) && !(gMoveResultFlags&MOVE_RESULT_NO_EFFECT))\n"),
        ("                body->burnClock=0;gBattleMons[side].hp-=damage;\n",
         "                if(damage>=gBattleMons[side].hp && ArenaSparesShiny(side))damage=gBattleMons[side].hp-1;\n"
         "                body->burnClock=0;gBattleMons[side].hp-=damage;\n"),
        ("                        damage = min(damage, mon->hp);\n                        mon->hp -= damage;\n",
         "                        damage = min(damage, mon->hp);\n"
         "                        if (damage == mon->hp && ArenaSparesShiny(i)) damage = mon->hp - 1;\n"
         "                        mon->hp -= damage;\n"),
    ])
    replace(ws / "src/arena_rollout.inc", [
        ("    const u32 *words = sMonFrameTiles[side];\n    u16 counts[16], lum[16], hue[16][3];\n",
         "    const u32 *words = sMonFrameTiles[side];\n    const u16 *art;\n    u16 counts[16], lum[16], hue[16][3];\n"),
        ("        u16 c = body->art->palette[i];\n", "        u16 c = art[i];\n"),
        ("    // Brightness, and hue as each colour's share of red, green and blue, so\n",
         "    art = ArenaPalette(side);\n"
         "    // Brightness, and hue as each colour's share of red, green and blue, so\n"),
    ])
    replace(ws / "src/arena_evolution.inc", [
        ("    LoadPalette(body->art->palette, OBJ_PLTT_ID(0), 32);\n", "    LoadPalette(ArenaPalette(0), OBJ_PLTT_ID(0), 32);\n")])

    # The bag already spent the ball: hand it back and let the arena throw it. The
    # Birch rescue and trainer battles cannot be aimed, so they keep the classic path.
    replace(ws / "src/battle_main.c", [
        ('#include "arena_render.h"\n', '#include "arena_render.h"\n#include "arena_capture.h"\n'),
        ("        if(gLastUsedItem<=LAST_BALL && gRealtimeArenaQuietIntro)\n        {\n",
         "        if(gLastUsedItem<=LAST_BALL && gRealtimeArenaQuietIntro\n"
         "            && !(gBattleTypeFlags&(BATTLE_TYPE_FIRST_BATTLE|BATTLE_TYPE_TRAINER)))\n        {\n"
         "            AddBagItem(gLastUsedItem,1);\n"
         "            gArenaCaptureBall=gLastUsedItem;gArenaCaptureFromBag=TRUE;\n"
         "            gArenaMenuRequest=0;\n            gBattleMainFunc=HandleTurnActionSelectionState;\n"
         "            return;\n        }\n"
         "        if(gLastUsedItem<=LAST_BALL && gRealtimeArenaQuietIntro)\n        {\n"),
        ("    if (gRealtimeArenaRestoringFaint)\n    {\n        gRealtimeArenaRestoringFaint = FALSE;\n        gCurrentTurnActionNumber = 0;\n",
         "    if (gArenaCaughtPending)\n    {\n        gArenaCaughtPending = FALSE;\n        gRealtimeArenaQuietIntro = FALSE;\n"
         "        SetGpuReg(REG_OFFSET_DISPCNT, gArenaQuietDisplay);\n"
         "        gSprites[gBattlerSpriteIds[1]].invisible = TRUE; // it is in the ball\n"
         "        SetHealthboxSpriteInvisible(gHealthboxSpriteIds[1]);\n"
         "        gBattlerAttacker = 0;\n        gBattlerTarget = gActiveBattler = 1;\n        gCurrentTurnActionNumber = 0;\n"
         "        gBattlerByTurnOrder[0] = 0;\n        gBattlerByTurnOrder[1] = 1;\n"
         "        gActionsByTurnOrder[0] = B_ACTION_EXEC_SCRIPT;\n        gActionsByTurnOrder[1] = B_ACTION_NOTHING_FAINTED;\n"
         "        gActionsByTurnOrder[2] = B_ACTION_FINISHED;\n        gCurrentActionFuncId = B_ACTION_EXEC_SCRIPT;\n"
         "        gBattleResources->battleScriptsStack->size = 0;\n"
         "        gBattlescriptCurrInstr = BattleScript_SuccessBallThrow;\n        gBattleMainFunc = RunTurnActionsFunctions;\n"
         "    }\n    else if (gRealtimeArenaRestoringFaint)\n    {\n        gRealtimeArenaRestoringFaint = FALSE;\n        gCurrentTurnActionNumber = 0;\n"),
    ])
    print(f"arena capture: any ball, aimed from the bag; {count} shiny palettes, sparkle and 1 HP guard")
