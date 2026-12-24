#!/usr/bin/env python3
"""Emerald Arena on the 3DS bottom screen.

Shows the port's own battle move plates while the arena runs (tap a move to
use it) and three buttons under them: throw a ball, bag, Pokemon.

usage: arena_bottom_screen.py --tree TREE [--language en|vi]     (after the arena is merged)
"""
from __future__ import annotations

import argparse
from pathlib import Path

GAME = r'''
#ifdef PLATFORM_3DS
#include "battle_controllers.h"
// The 3DS bottom screen (3ds_bottom_ui.c): what it shows, and its taps.
const u8 gText_CtrArenaBall[] = _("NÉM BÓNG");
const u8 gText_CtrArenaBag[] = _("TÚI ĐỒ");
const u8 gText_CtrArenaParty[] = _("POKÉMON");
enum { CTR_ARENA_TAP_BALL = MAX_MON_MOVES, CTR_ARENA_TAP_BAG, CTR_ARENA_TAP_PARTY, CTR_ARENA_TAP_NONE = 0xFF };
static EWRAM_DATA u8 sCtrTap = CTR_ARENA_TAP_NONE;

bool8 CtrArena_OnScreen(void)
{
    return sArena.active && gMain.callback2 == CB2_Arena;
}

// Bits 0-3: moves the arena can use now. Bit 4: a ball can be thrown.
u8 CtrArena_Snapshot(struct ChooseMoveStruct *moves, u8 *cursor)
{
    u32 i;
    u8 usable = 0;
    for (i = 0; i < MAX_MON_MOVES; i++)
    {
        u16 move = gBattleMons[0].moves[i];
        moves->moves[i] = move;
        moves->currentPp[i] = gBattleMons[0].pp[i];
        moves->maxPp[i] = CalculatePPWithBonus(move, gBattleMons[0].ppBonuses, i);
        if (SupportedMove(move) && gBattleMons[0].pp[i]) usable |= 1 << i;
    }
    if (sCapture.ready && CheckBagHasItem(CaptureBall(), 1)) usable |= 1 << 4;
    *cursor = sArena.bodies[0].moveSlot;
    return usable;
}

void CtrArena_Tap(u8 what)
{
    sCtrTap = what;
}

// TRUE when the arena left for one of Emerald's own menus.
static bool8 CtrArena_TakeTap(void)
{
    u8 tap = sCtrTap;
    sCtrTap = CTR_ARENA_TAP_NONE;
    if (tap == CTR_ARENA_TAP_NONE || sArena.resultTimer) return FALSE;
    if (tap < MAX_MON_MOVES)
    {
        if (sCapture.state != ARENA_CAPTURE_IDLE) return FALSE;
        if (!SupportedMove(ArenaMoveId(0, tap)) || !ArenaMovePP(0, tap)) { PlaySE(SE_FAILURE); return FALSE; }
        sArena.bodies[0].moveSlot = tap;
        if (!sArena.paused) sArena.attackBuffer = 7;
        sArena.hudDirty = TRUE;
        return FALSE;
    }
    if (tap == CTR_ARENA_TAP_BALL)
    {
        if (!sCapture.ready || sArena.paused) return FALSE;
        if (sCapture.state == ARENA_CAPTURE_AIM && sCaptureBag) sCtrThrow = TRUE;
        else if (sCapture.state == ARENA_CAPTURE_IDLE)
        {
            // Like L+R: a Master Ball is only thrown when picked in the bag.
            if (gArenaCaptureBall == ITEM_MASTER_BALL) gArenaCaptureBall = ITEM_NONE;
            gArenaCaptureFromBag = TRUE;
        }
        return FALSE;
    }
    if (ClashBusy() || GuardBusy() || SpecialBusy(0) || SpecialBusy(1) || sCapture.state != ARENA_CAPTURE_IDLE)
        return FALSE;
    gArenaMenuRequest = tap == CTR_ARENA_TAP_BAG ? 1 : 2;
    ArenaExit(FALSE);
    return TRUE;
}
#endif

'''

BUTTONS = r'''
/* Emerald Arena (realtime_arena.c): the moves as in a turn, and under them
 * the ball, the bag and the party. */
#define ARENA_BTN_Y 194
#define ARENA_BTN_H 28

static void DrawArenaButtons(const ViewState *s)
{
    static const u8 hits[3] = {HIT_QUICK_BALL, HIT_ACTION + 1, HIT_ACTION + 2};
    const u8 *labels[3] = {gText_CtrArenaBall, gText_CtrArenaBag, gText_CtrArenaParty};
    const Rgb hues[3] = {s->arenaUsable & 16 ? sHueFight : sHueEmpty, sHueBag, sHueMon};

    for (int i = 0; i < 3; ++i)
    {
        int x = 6 + i * 104;
        int oy = Plate(x, ARENA_BTN_Y, 100, ARENA_BTN_H, hues[i],
                       s->pressed == hits[i] ? PLATE_STATE_PRESSED : PLATE_STATE_NORMAL);

        TextIn(labels[i], x, oy, 100, ARENA_BTN_H, &sNormal, 'c', STYLE_WHITE, 4);
        AddHit(x, ARENA_BTN_Y, 100, ARENA_BTN_H, hits[i]);
    }
}

static void DrawBattleMoves(const ViewState *s)
{
    for (int i = 0; i < MAX_MON_MOVES; ++i)
        DrawMovePlate(s, i);
    if (s->arena)
    {
        DrawArenaButtons(s);
        return;
    }
'''


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    ap.add_argument("--language", choices=("en", "vi"), default="vi")
    args = ap.parse_args()
    tree, game = args.tree.resolve(), GAME
    if args.language == "en":
        game = game.replace("NÉM BÓNG", "THROW BALL").replace("TÚI ĐỒ", "BAG")

    def edit(rel: str, *pairs: tuple[str, str]) -> None:
        path = tree / rel
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            if text.count(old) != 1:
                raise SystemExit(f"{rel}: expected one {old.strip().splitlines()[0]!r}, found {text.count(old)}")
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")

    edit("src/realtime_arena.c",
         ("static void CB2_Arena(void)\n{\n", "static void CB2_Arena(void);\n" + game + "static void CB2_Arena(void)\n{\n"),
         ("    if (JOY_NEW(SELECT_BUTTON) && !ClashBusy()", "#ifdef PLATFORM_3DS\n    if (CtrArena_TakeTap()) return;\n#endif\n"
          "    if (JOY_NEW(SELECT_BUTTON) && !ClashBusy()"))
    edit("src/arena_capture.inc",
         ("static EWRAM_DATA u8 sCaptureBag = FALSE;", "static EWRAM_DATA u8 sCtrThrow = FALSE; // the 3DS ball button, tapped while aiming\n"
          "static EWRAM_DATA u8 sCaptureBag = FALSE;"),
         ("        CaptureSetState(ARENA_CAPTURE_AIM);\n", "        CaptureSetState(ARENA_CAPTURE_AIM);\n        sCtrThrow=FALSE;\n"),
         ("    if(sCaptureBag?!JOY_NEW(A_BUTTON):held)", "    if(sCaptureBag?!JOY_NEW(A_BUTTON)&&!sCtrThrow:held)"))

    # The small font is a placeholder in the 3DS program: its glyphs are read
    # from the game data, as text.c does.
    glyphs = ("gFontSmallLatinGlyphs+glyph*32", "((const u16 *)Port_ResolveFontPointer(gFontSmallLatinGlyphs))+glyph*32")
    edit("src/realtime_arena.c", glyphs,
         ("static void PrintWindow(u8 window, u32 x, u32 y,", "extern const void *Port_ResolveFontPointer(const void *ptr);\n"
          "static void PrintWindow(u8 window, u32 x, u32 y,"))
    edit("src/arena_quality.inc", glyphs)
    edit("src/realtime_arena.c",
         ('    SetVBlankCallback(NULL);\n    ArenaFeedback_Destroy();\n    for (i = 0; i < 2; i++)\n',
          '    // 3DS: the arena stays on the top screen, dimmed, under the bag and the party.\n    if (gArenaMenuRequest) CtrBattleMenu_HoldScene();\n    SetVBlankCallback(NULL);\n    ArenaFeedback_Destroy();\n    for (i = 0; i < 2; i++)\n'),
         ('static void ArenaExit(bool8 fainted)\n{\n', 'void CtrBattleMenu_HoldScene(void);\nstatic void ArenaExit(bool8 fainted)\n{\n'))

    port = "3ds_port/src/"
    edit(port + "3ds_bottom_ui.c",
         ("    u8 safariBalls;\n    u8 partyBalls", "    u8 safariBalls;\n    u8 arena, arenaUsable;            /* Emerald Arena: on, CtrArena_Snapshot's bits */\n    u8 partyBalls"),
         ("void CtrMenu_PostTap(s16 x, s16 y);\n", "void CtrMenu_PostTap(s16 x, s16 y);\n"
          "/* realtime_arena.c */\nbool8 CtrArena_OnScreen(void);\nu8 CtrArena_Snapshot(struct ChooseMoveStruct *moves, u8 *cursor);\n"
          "void CtrArena_Tap(u8 what);\nextern const u8 gText_CtrArenaBall[], gText_CtrArenaBag[], gText_CtrArenaParty[];\n"))
    edit(port + "3ds_bottom_mode.inc",
         ("    /* The legendaries' cutscenes have the top screen", "    if (CtrArena_OnScreen())\n        return MODE_BATTLE_MOVE;\n"
          "    /* The legendaries' cutscenes have the top screen"))
    edit(port + "3ds_bottom_snapshot.inc",
         ("    case MODE_BATTLE_MOVE:\n    {\n        u8 b = sAsked.battler;\n        SnapshotBattle(s);\n",
          "    case MODE_BATTLE_MOVE:\n    {\n        u8 b = sAsked.battler;\n        SnapshotBattle(s);\n"
          "        if (CtrArena_OnScreen())\n        {\n            s->arena = TRUE;\n"
          "            s->arenaUsable = CtrArena_Snapshot(&s->moves4, &s->cursor);\n            break;\n        }\n"))
    edit(port + "3ds_bottom_actions.inc",
         ("        if (mode != MODE_BATTLE_INFO)\n            sBattleTap = id;\n",
          "        if (CtrArena_OnScreen())\n        {\n            if (id >= HIT_MOVE && id < HIT_MOVE + MAX_MON_MOVES)\n"
          "                CtrArena_Tap(id - HIT_MOVE);\n            else if (id == HIT_QUICK_BALL)\n                CtrArena_Tap(MAX_MON_MOVES);\n"
          "            else if (id == HIT_ACTION + 1 || id == HIT_ACTION + 2)\n                CtrArena_Tap(MAX_MON_MOVES + id - HIT_ACTION);\n        }\n"
          "        else if (mode != MODE_BATTLE_INFO)\n            sBattleTap = id;\n"))
    edit(port + "3ds_bottom_battledraw.inc",
         ("    colour = data->type < NUMBER_OF_MON_TYPES ? sTypeColour[data->type] : sHueEmpty;\n    dark = PLATE_DARK(colour);\n    shadow",
          "    colour = data->type < NUMBER_OF_MON_TYPES ? sTypeColour[data->type] : sHueEmpty;\n"
          "    /* A move the arena has no version of: grey. */\n    if (s->arena && !(s->arenaUsable >> i & 1))\n        colour = sHueEmpty;\n"
          "    dark = PLATE_DARK(colour);\n    shadow"),
         ("s->moves4.maxPp[i]), i), MoveSplitEnabled());",
          "s->moves4.maxPp[i]), i),\n                    MoveSplitEnabled() | (s->arena && !(s->arenaUsable >> i & 1) ? 2 : 0));"),
         ("\nstatic void DrawBattleMoves(const ViewState *s)\n{\n    for (int i = 0; i < MAX_MON_MOVES; ++i)\n        DrawMovePlate(s, i);\n", BUTTONS))
    print("arena bottom screen: moves, ball, bag, party")


if __name__ == "__main__":
    main()
