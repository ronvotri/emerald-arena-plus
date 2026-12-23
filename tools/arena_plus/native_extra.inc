// Arena Plus: native consequences for moves the stock arena leaves to classic
// battles. Included by battle_script_commands.c just before
// RealtimeArena_ResolveDamage; every number comes from Emerald's own tables.
bool8 RealtimeArena_InflictStatus(u8 attacker, u8 target, u8 effect, bool8 ability);

static void ArenaExtra_SaveHp(u8 side)
{
    SetMonData(side ? &gEnemyParty[gBattlerPartyIndexes[side]] : &gPlayerParty[gBattlerPartyIndexes[side]],
               MON_DATA_HP, &gBattleMons[side].hp);
}

static void ArenaExtra_SaveStatus(u8 side)
{
    SetMonData(side ? &gEnemyParty[gBattlerPartyIndexes[side]] : &gPlayerParty[gBattlerPartyIndexes[side]],
               MON_DATA_STATUS, &gBattleMons[side].status1);
}

// Soundproof normally acts in the turn canceller, which the arena never runs.
static bool8 ArenaExtra_Soundproof(u8 target, u16 move)
{
    if (gBattleMons[target].ability != ABILITY_SOUNDPROOF)
        return FALSE;
    switch (move)
    {
    case MOVE_GROWL: case MOVE_SCREECH: case MOVE_METAL_SOUND: case MOVE_SING:
    case MOVE_GRASS_WHISTLE: case MOVE_HYPER_VOICE: case MOVE_UPROAR:
        return TRUE;
    }
    return FALSE;
}

// Variable base power, before the native accuracy and damage commands.
static void ArenaExtra_PrePower(u8 attacker, u8 target, u16 move)
{
    const u8 *saved = gBattlescriptCurrInstr;
    if (move != MOVE_FURY_CUTTER)
        gDisableStructs[attacker].furyCutterCounter = 0;
    if (!ArenaMoves_IsExtra(move))
        return;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_FLAIL: Cmd_remaininghptopower(); break;
    case EFFECT_LOW_KICK: Cmd_weightdamagecalculation(); break;
    case EFFECT_MAGNITUDE: Cmd_magnitudedamagecalculation(); break;
    case EFFECT_RETURN: case EFFECT_FRUSTRATION: Cmd_friendshiptodamagecalculation(); break;
    case EFFECT_ERUPTION: Cmd_scaledamagebyhealthratio(); break;
    case EFFECT_HIDDEN_POWER: Cmd_hiddenpowercalc(); break;
    case EFFECT_FURY_CUTTER:
        gDynamicBasePower = gBattleMoves[move].power << gDisableStructs[attacker].furyCutterCounter;
        break;
    case EFFECT_FACADE:
        if (gBattleMons[attacker].status1 & (STATUS1_PSN_ANY | STATUS1_BURN | STATUS1_PARALYSIS))
            gBattleScripting.dmgMultiplier = 2;
        break;
    case EFFECT_SMELLINGSALT:
        if (gBattleMons[target].status1 & STATUS1_PARALYSIS)
            gBattleScripting.dmgMultiplier = 2;
        break;
    }
    // Magnitude scans for a target of its own; keep the arena's pair.
    gBattlerAttacker = attacker;
    gBattlerTarget = target;
    gBattlescriptCurrInstr = saved;
}

// Damage that ignores the normal formula. TRUE when it was handled here.
static bool8 ArenaExtra_FixedDamage(u8 attacker, u8 target, u16 move)
{
    s32 damage;
    if (ArenaExtra_Soundproof(target, move)
        || (move == MOVE_DREAM_EATER && !(gBattleMons[target].status1 & STATUS1_SLEEP)))
    {
        gMoveResultFlags |= MOVE_RESULT_DOESNT_AFFECT_FOE;
        return TRUE;
    }
    if (!ArenaMoves_IsExtra(move))
        return FALSE;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_SONICBOOM: damage = 20; break;
    case EFFECT_DRAGON_RAGE: damage = 40; break;
    case EFFECT_SUPER_FANG: damage = max(1, gBattleMons[target].hp / 2); break;
    case EFFECT_PSYWAVE: damage = max(1, gBattleMons[attacker].level * (50 + Random() % 101) / 100); break;
    case EFFECT_ENDEAVOR:
        damage = gBattleMons[target].hp - gBattleMons[attacker].hp;
        if (damage <= 0)
        {
            gMoveResultFlags |= MOVE_RESULT_FAILED;
            return TRUE;
        }
        break;
    default:
        return FALSE;
    }
    Cmd_typecalc();
    gMoveResultFlags &= ~(MOVE_RESULT_SUPER_EFFECTIVE | MOVE_RESULT_NOT_VERY_EFFECTIVE);
    gBattleMoveDamage = damage;
    Cmd_adjustsetdamage();
    return TRUE;
}

// Repeated strikes land as one arena hit carrying the native number of hits.
static s32 ArenaExtra_PostDamage(u8 attacker, u16 move, s32 damage)
{
    u32 hits = 1;
    if (move == MOVE_FURY_CUTTER)
    {
        if (damage <= 0)
            gDisableStructs[attacker].furyCutterCounter = 0;
        else if (gDisableStructs[attacker].furyCutterCounter < 4)
            gDisableStructs[attacker].furyCutterCounter++;
    }
    if (damage <= 0 || !ArenaMoves_IsExtra(move))
        return damage;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_DOUBLE_HIT: case EFFECT_TWINEEDLE: hits = 2; break;
    case EFFECT_MULTI_HIT: case EFFECT_TRAP:
        hits = Random() & 3;
        hits = hits > 1 ? (Random() & 3) + 2 : hits + 2; // 2,3: 3/8 each; 4,5: 1/8 each
        break;
    case EFFECT_TRIPLE_KICK: hits = 6; break; // 10 + 20 + 30 power
    }
    return min(65535, damage * (s32)hits);
}

static void ArenaExtra_Raise(u8 side, u8 stat, s8 delta)
{
    s8 stage = gBattleMons[side].statStages[stat] + delta;
    gBattleMons[side].statStages[stat] = stage > MAX_STAT_STAGE ? MAX_STAT_STAGE : stage < MIN_STAT_STAGE ? MIN_STAT_STAGE : stage;
}

// Extra stats of two- and three-stat moves; the first is handled natively.
static void ArenaExtra_MoreStats(u8 side, u16 move)
{
    switch (move)
    {
    case MOVE_BULK_UP: case MOVE_COSMIC_POWER:
        ArenaExtra_Raise(side, move == MOVE_BULK_UP ? STAT_DEF : STAT_SPDEF, 1); break;
    case MOVE_CALM_MIND: ArenaExtra_Raise(side, STAT_SPDEF, 1); break;
    case MOVE_DRAGON_DANCE: ArenaExtra_Raise(side, STAT_SPEED, 1); break;
    }
}

// Effects on the user of a connected hit, a knockout included.
static void ArenaExtra_SelfEffects(u8 attacker, u16 move)
{
    u32 i;
    if (!ArenaMoves_IsExtra(move))
        return;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_OVERHEAT: ArenaExtra_Raise(attacker, STAT_SPATK, -2); break;
    case EFFECT_ATTACK_UP_HIT:
        if (Random() % 100 < gBattleMoves[move].secondaryEffectChance)
            ArenaExtra_Raise(attacker, STAT_ATK, 1);
        break;
    case EFFECT_ALL_STATS_UP_HIT:
        if (Random() % 100 < gBattleMoves[move].secondaryEffectChance)
            for (i = STAT_ATK; i <= STAT_SPDEF; i++)
                ArenaExtra_Raise(attacker, i, 1);
        break;
    }
}

// Same result bits as RealtimeArena_ResolveSecondary: 1 stat, 2 interrupt, 8 burn.
static u8 ArenaExtra_Secondary(u8 attacker, u8 target, u16 move)
{
    u8 effect = gBattleMoves[move].effect, stat = 0, before, status = 0;
    if (!ArenaMoves_IsExtra(move))
        return 0;
    if (effect == EFFECT_SMELLINGSALT && gBattleMons[target].status1 & STATUS1_PARALYSIS)
    {
        gBattleMons[target].status1 &= ~STATUS1_PARALYSIS;
        ArenaExtra_SaveStatus(target);
        return 0;
    }
    if (effect != EFFECT_FAKE_OUT && Random() % 100 >= gBattleMoves[move].secondaryEffectChance)
        return 0;
    switch (effect)
    {
    case EFFECT_POISON_HIT: case EFFECT_POISON_TAIL: case EFFECT_TWINEEDLE: status = MOVE_EFFECT_POISON; break;
    case EFFECT_POISON_FANG: status = MOVE_EFFECT_TOXIC; break;
    case EFFECT_PARALYZE_HIT: case EFFECT_THUNDER: case EFFECT_SECRET_POWER: status = MOVE_EFFECT_PARALYSIS; break;
    case EFFECT_THAW_HIT: status = MOVE_EFFECT_BURN; break;
    case EFFECT_TRI_ATTACK:
        status = Random() % 3;
        status = status == 0 ? MOVE_EFFECT_BURN : status == 1 ? MOVE_EFFECT_FREEZE : MOVE_EFFECT_PARALYSIS;
        break;
    case EFFECT_DEFENSE_DOWN_HIT: stat = STAT_DEF; break;
    case EFFECT_SPEED_DOWN_HIT: stat = STAT_SPEED; break;
    case EFFECT_ACCURACY_DOWN_HIT: stat = STAT_ACC; break;
    case EFFECT_SPECIAL_ATTACK_DOWN_HIT: stat = STAT_SPATK; break;
    case EFFECT_SPECIAL_DEFENSE_DOWN_HIT: stat = STAT_SPDEF; break;
    // Confusion has no arena state; like Bite's flinch it becomes an interrupt.
    case EFFECT_FLINCH_HIT: case EFFECT_FLINCH_MINIMIZE_HIT: case EFFECT_TWISTER:
    case EFFECT_CONFUSE_HIT: case EFFECT_FAKE_OUT: case EFFECT_SKY_ATTACK:
        return gBattleMons[target].ability != ABILITY_SHIELD_DUST
            && gBattleMons[target].ability != (effect == EFFECT_CONFUSE_HIT ? ABILITY_OWN_TEMPO : ABILITY_INNER_FOCUS) ? 2 : 0;
    }
    if (status)
        return RealtimeArena_InflictStatus(attacker, target, status, FALSE) && status == MOVE_EFFECT_BURN ? 8 : 0;
    if (stat && gBattleMons[target].ability != ABILITY_SHIELD_DUST)
    {
        before = gBattleMons[target].statStages[stat];
        ChangeStatBuffs(SET_STAT_BUFF_VALUE(1) | STAT_BUFF_NEGATIVE, stat, 0, NULL);
        return gBattleMons[target].statStages[stat] < before;
    }
    return 0;
}

u16 ArenaExtra_Recoil(u8 attacker, u16 move, u16 dealt)
{
    if (!ArenaMoves_IsExtra(move) || gBattleMons[attacker].ability == ABILITY_ROCK_HEAD)
        return 0;
    if (gBattleMoves[move].effect == EFFECT_RECOIL)
        return max(1, dealt / 4);
    if (gBattleMoves[move].effect == EFFECT_DOUBLE_EDGE)
        return max(1, dealt / 3);
    return 0;
}

static u8 ArenaExtra_StatusOf(u16 move)
{
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_SLEEP: return MOVE_EFFECT_SLEEP;
    case EFFECT_POISON: return MOVE_EFFECT_POISON;
    case EFFECT_TOXIC: return MOVE_EFFECT_TOXIC;
    case EFFECT_PARALYZE: return MOVE_EFFECT_PARALYSIS;
    case EFFECT_WILL_O_WISP: return MOVE_EFFECT_BURN;
    }
    return 0;
}

// 0 = not special, 1 = status on the target, 2 = acts on the user.
u8 ArenaExtra_SpecialKind(u16 move)
{
    if (!ArenaMoves_IsExtra(move) || gBattleMoves[move].power)
        return 0;
    if (ArenaExtra_StatusOf(move))
        return 1;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_RESTORE_HP: case EFFECT_SOFTBOILED: case EFFECT_MORNING_SUN: case EFFECT_SYNTHESIS:
    case EFFECT_MOONLIGHT: case EFFECT_REST: case EFFECT_REFRESH: case EFFECT_HAZE:
        return 2;
    }
    return 0;
}

bool8 ArenaExtra_AiUseful(u8 side, u16 move)
{
    if (ArenaExtra_SpecialKind(move) == 1)
        return !gBattleMons[side ^ 1].status1;
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_HAZE: return FALSE;
    case EFFECT_REFRESH: return (gBattleMons[side].status1 & (STATUS1_PSN_ANY | STATUS1_BURN | STATUS1_PARALYSIS)) != 0;
    }
    return gBattleMons[side].hp * 2 < gBattleMons[side].maxHP;
}

bool8 ArenaExtra_ResolveSpecial(u8 attacker, u8 target, u16 move)
{
    const u8 *savedScript = gBattlescriptCurrInstr;
    u8 savedStack = gBattleResources->battleScriptsStack->size;
    u8 scratch[16] = {0};
    u32 failure = (u32)(scratch + 7), i;
    struct BattlePokemon *mon = &gBattleMons[attacker];
    if (attacker == 0) gBattleResults.lastUsedMovePlayer = move;
    else gBattleResults.lastUsedMoveOpponent = move;
    if (ArenaExtra_SpecialKind(move) == 1)
    {
        if (gBattleMons[target].status1 || ArenaExtra_Soundproof(target, move)
            || (move == MOVE_THUNDER_WAVE && IS_BATTLER_OF_TYPE(target, TYPE_GROUND)))
            return FALSE;
        gBattlerAttacker = attacker;
        gBattlerTarget = target;
        gCurrentMove = move;
        gMoveResultFlags = 0;
        scratch[1] = failure; scratch[2] = failure >> 8;
        scratch[3] = failure >> 16; scratch[4] = failure >> 24;
        gBattlescriptCurrInstr = scratch;
        Cmd_accuracycheck();
        gBattlescriptCurrInstr = savedScript;
        gBattleResources->battleScriptsStack->size = savedStack;
        if (gMoveResultFlags & MOVE_RESULT_NO_EFFECT)
            return FALSE;
        // Shield Dust only stops secondary effects, so mark this one primary.
        return RealtimeArena_InflictStatus(attacker, target, ArenaExtra_StatusOf(move),
                                           gBattleMons[target].ability == ABILITY_SHIELD_DUST);
    }
    switch (gBattleMoves[move].effect)
    {
    case EFFECT_HAZE:
        for (i = STAT_ATK; i < NUM_BATTLE_STATS; i++)
            gBattleMons[0].statStages[i] = gBattleMons[1].statStages[i] = DEFAULT_STAT_STAGE;
        return TRUE;
    case EFFECT_REFRESH:
        if (!(mon->status1 & (STATUS1_PSN_ANY | STATUS1_TOXIC_COUNTER | STATUS1_BURN | STATUS1_PARALYSIS)))
            return FALSE;
        mon->status1 = 0;
        ArenaExtra_SaveStatus(attacker);
        return TRUE;
    }
    if (mon->hp >= mon->maxHP)
        return FALSE;
    if (gBattleMoves[move].effect == EFFECT_REST)
    {
        if (mon->ability == ABILITY_INSOMNIA || mon->ability == ABILITY_VITAL_SPIRIT)
            return FALSE;
        mon->hp = mon->maxHP;
        mon->status1 = STATUS1_SLEEP_TURN(3);
        ArenaExtra_SaveStatus(attacker);
    }
    else
        mon->hp = min(mon->maxHP, mon->hp + max(1, mon->maxHP / 2));
    ArenaExtra_SaveHp(attacker);
    return TRUE;
}

// Held items whose effect the arena keeps: native damage, critical, accuracy
// and reward code reads them, the arena applies them itself, or they have no
// effect on a battle at all.
bool8 ArenaExtra_ItemAllowed(u8 holdEffect)
{
    if (holdEffect >= HOLD_EFFECT_GROUND_POWER && holdEffect <= HOLD_EFFECT_UP_GRADE)
        return TRUE;
    switch (holdEffect)
    {
    case HOLD_EFFECT_CURE_PAR: case HOLD_EFFECT_CURE_SLP: case HOLD_EFFECT_CURE_PSN:
    case HOLD_EFFECT_CURE_BRN: case HOLD_EFFECT_CURE_FRZ: case HOLD_EFFECT_CURE_STATUS:
    case HOLD_EFFECT_BUG_POWER: case HOLD_EFFECT_STEEL_POWER: case HOLD_EFFECT_SOUL_DEW:
    case HOLD_EFFECT_DEEP_SEA_TOOTH: case HOLD_EFFECT_DEEP_SEA_SCALE: case HOLD_EFFECT_LIGHT_BALL:
    case HOLD_EFFECT_LUCKY_PUNCH: case HOLD_EFFECT_METAL_POWDER: case HOLD_EFFECT_THICK_CLUB:
    case HOLD_EFFECT_STICK: case HOLD_EFFECT_SCOPE_LENS: case HOLD_EFFECT_FOCUS_BAND:
    case HOLD_EFFECT_EVASION_UP: case HOLD_EFFECT_EXP_SHARE: case HOLD_EFFECT_LUCKY_EGG:
    case HOLD_EFFECT_DOUBLE_PRIZE: case HOLD_EFFECT_FRIENDSHIP_UP: case HOLD_EFFECT_REPEL:
    case HOLD_EFFECT_CAN_ALWAYS_RUN: case HOLD_EFFECT_DRAGON_SCALE:
    case HOLD_EFFECT_MACHO_BRACE: case HOLD_EFFECT_QUICK_CLAW:
        return TRUE;
    }
    return FALSE;
}

// Status berries act the moment the status lands, once, like Oran in the arena.
static void ArenaExtra_StatusBerry(u8 side)
{
    struct BattlePokemon *mon = &gBattleMons[side];
    u32 cures = 0;
    switch (GetItemHoldEffect(mon->item))
    {
    case HOLD_EFFECT_CURE_PAR: cures = STATUS1_PARALYSIS; break;
    case HOLD_EFFECT_CURE_SLP: cures = STATUS1_SLEEP; break;
    case HOLD_EFFECT_CURE_PSN: cures = STATUS1_PSN_ANY | STATUS1_TOXIC_COUNTER; break;
    case HOLD_EFFECT_CURE_BRN: cures = STATUS1_BURN; break;
    case HOLD_EFFECT_CURE_FRZ: cures = STATUS1_FREEZE; break;
    case HOLD_EFFECT_CURE_STATUS: cures = STATUS1_ANY | STATUS1_TOXIC_COUNTER; break;
    }
    if (!(mon->status1 & cures))
        return;
    mon->status1 &= ~cures;
    ArenaExtra_SaveStatus(side);
    gBattleStruct->usedHeldItems[side] = mon->item;
    mon->item = ITEM_NONE;
    SetMonData(side ? &gEnemyParty[gBattlerPartyIndexes[side]] : &gPlayerParty[gBattlerPartyIndexes[side]],
               MON_DATA_HELD_ITEM, &mon->item);
}

