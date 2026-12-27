#pragma bank 255

/* Dedicated 24px flight HUD. UI patterns occupy CGB bank1 C0..FE;
 * dialogue/menu rendering reclaims them outside flight. */
#include "states/starship_limits.h"
#include "states/starship_hud_tiles.h"
#ifndef STARSHIP_HOST_TEST
#include "states/starship_hud.h"
#include "states/flight_deck.h"
#include "ui.h"
#include "vm.h"
#include "data_manager.h"
#include "actor.h"
#include "data/game_globals.h"
#endif

#define M(NAME) script_memory[VAR_##NAME]
#include "states/starship_guidance.h"
#define HUD_FIRST_TILE 0xC0u
#define HUD_WINDOW_Y 120u
#define HUD_TILE_ATTR 0x8Fu

/* Keep the last displayed quantities, not a shadow map to scan each tick. */
static UBYTE last_arms, last_arm_state, last_aim, last_fuel, last_speed, last_icon;
static UWORD last_alt;
static UBYTE digits[4];

#define TILE(ch) (HUD_FIRST_TILE + hud_ascii[(UBYTE)(ch)])

static void hud_text(UBYTE *row, UBYTE x, const char *text) {
    while (*text && x < 20) row[x++] = TILE(*text++);
}

/* Flight instruments never exceed 464 px and 60 px/s. Extracting
 * decimal places by bounded subtraction avoids SDCC division helpers. */
static void hud_number(UBYTE *dest, UWORD value) {
    UBYTE hundreds = 0, tens = 0;
    UBYTE zero = TILE('0');
    while (value >= 100) { value -= 100; ++hundreds; }
    while (value >= 10) { value -= 10; ++tens; }
    dest[0] = hundreds ? zero + hundreds : HUD_FIRST_TILE;
    dest[1] = hundreds || tens ? zero + tens : HUD_FIRST_TILE;
    dest[2] = zero + (UBYTE)value;
}

/* Four center positions span the receiving arms. Outside, each step
 * represents four pixels. Reflect the needle, not the flight model. */
static UBYTE aim_position(INT16 x) {
    const INT16 radius = CATCH_RADIUS;
    const INT16 offset = x - CATCH_CENTER;
    UBYTE pos;
    if (offset < -radius) {
        pos = (-radius - 1 - offset) >> 6;
        pos = pos > 11 ? 0 : 11 - pos;
    } else if (offset > radius) {
        pos = (offset - radius - 1) >> 6;
        pos = pos > 11 ? 27 : 16 + pos;
    } else {
        /* The span includes both endpoints. Round each quarter up. */
        const UBYTE step = (radius >> 1) + 1;
        const UBYTE inside = offset + radius;
        pos = inside < step ? 12 : inside < 2 * step ? 13 :
              inside < 3 * step ? 14 : 15;
    }
    return M(TOWER_SIDE) ? 27 - pos : pos;
}

static UBYTE speed_icon(INT16 vy) {
    if (vy < 0) return HUD_RISE;
    if (!vy) return HUD_HOVER;
    if (vy <= SOFT_VY) return HUD_SOFT;
    if (vy > (M(MODE) ? HARD_MAX_VY : NORMAL_MAX_VY) && M(ALTITUDE) <= 96) return HUD_FAST;
    return HUD_FALL;
}

static void hud_fuel(UBYTE amount) {
    UBYTE row[6], i, fill, fuel = M(FUEL_PERCENT);
    UBYTE base = HUD_FIRST_TILE + (fuel <= 3 ? HUD_AMBER_BAR : HUD_CYAN_BAR);
    UBYTE pixels = amount / (RETURN_RESERVE / 20);
    if (amount && !pixels) pixels = 1;
    for (i = 0; i < 4; ++i) {
        fill = pixels > 5 ? 5 : pixels;
        row[i] = base + fill;
        pixels -= fill;
    }
    if (amount && amount < 18) {
        row[4] = TILE('<');
        row[5] = TILE('1');
    } else {
        row[4] = fuel == 10 ? TILE('1') : HUD_FIRST_TILE;
        row[5] = TILE('0') + (fuel == 10 ? 0 : fuel);
    }
    set_win_tiles(5, 0, 6, 1, row);
    last_fuel = amount;
}

static void hud_aim(UBYTE aim) {
    UBYTE label[7], tick, x, gate;
    UBYTE old = last_aim >> 2;
    gate = aim >> 2;
    if (old != gate) {
        if (last_aim != 255) {
            tick = HUD_FIRST_TILE + (old == 3 ? HUD_GATE : HUD_SCALE);
            set_win_tiles(13 + old, 1, 1, 1, &tick);
        }
        if (last_aim == 255 || old == 3 || gate == 3 || (old < 3) != (gate < 3)) {
            if (gate == 3) hud_text(label, 0, "IN GATE");
            else {
                hud_text(label, 0, "  AIM  ");
                if (gate < 3) label[6] = HUD_FIRST_TILE + HUD_RIGHT;
                else label[0] = HUD_FIRST_TILE + HUD_LEFT;
            }
            set_win_tiles(13, 0, 7, 1, label);
        }
    }
    x = 13 + gate;
    tick = HUD_FIRST_TILE + (gate == 3 ? HUD_GATE : HUD_SCALE) + 1 + (aim & 3);
    set_win_tiles(x, 1, 1, 1, &tick);
    last_aim = aim;
}

static void hud_arms(UBYTE arms) {
    /* 35 meter pixels for 24 arm positions. */
    static const UBYTE widths[] = {
        0,1,2,4,5,7,8,10,11,13,14,16,17,18,20,21,23,24,26,27,29,30,32,33,35
    };
    UBYTE i, fill, row[12], pixels = widths[arms];
    INT16 vx=(INT16)M(VX);
    UBYTE state;
    if (M(TOWER_SIDE)) vx=-vx;
    state = arms ? (arms<24 ? 3 : M(Y)+BELL_OFFSET < RAIL_Y ? 1 :
                     M(OUTCOME)==1 ? 5 : 2) :
            M(ALTITUDE)<=GRIP_ALT && !M(DX) ? 4 : (UBYTE)(16+vx);
    if (state != last_arm_state) {
        if (!arms && (state==4 || last_arm_state==4)) last_arms=255;
        if (state >= 8) {
            hud_text(row,0,"DRIFT       ");
            if (vx) row[6]=HUD_FIRST_TILE+(vx<0 ? HUD_LEFT : HUD_RIGHT);
            hud_number(row+7, vx<0 ? -(INT16)M(DRIFT) : (INT16)M(DRIFT));
        } else {
            hud_text(row,0,state==1 ? "ARMS CLOSED " : state==2 ? "HULL INSIDE " :
                          state==5 ? "SHIP SEATED " : state==3 ? "ARMS CLOSING" :
                          "ARMS   TAP B");
        }
        set_win_tiles(0,2,12,1,row);
        last_arm_state = state;
    }
    if (arms == last_arms && arms) return;
    if (!arms) {
        if (last_arms != 0) {
            hud_text(row,0,state==4 ? "       " : "B CLOSE");
            set_win_tiles(13,2,7,1,row);
        }
        last_arms=0;
        return;
    }
    for (i = 0; i < 7; ++i) {
        fill = pixels > 5 ? 5 : pixels;
        row[i] = HUD_FIRST_TILE + HUD_CYAN_BAR + fill;
        pixels -= fill;
    }
    set_win_tiles(13, 2, 7, 1, row);
    last_arms = arms;
}

void starship_hud_clear_indicator(void) BANKED {
    if (actors_len != 9) return;
    actors[5].flags |= ACTOR_FLAG_HIDDEN;
    actors[6].flags |= ACTOR_FLAG_HIDDEN;
}

static void tower_indicator_update(void) {
    actor_t *tag, *arrow;
    UBYTE card;
    if (actors_len != 9) return;
    tag = actors + 5; arrow = actors + 6;
    /* Pinned positions are screen pixels, completely independent of camera
     * scroll and tile boundaries. The whole card stays at y8 on either side. */
    tag->flags = (tag->flags & ~(ACTOR_FLAG_HIDDEN | ACTOR_FLAG_DISABLED)) | ACTOR_FLAG_PINNED;
    arrow->flags = (arrow->flags & ~(ACTOR_FLAG_HIDDEN | ACTOR_FLAG_DISABLED)) | ACTOR_FLAG_PINNED;
    if (!(tag->flags & ACTOR_FLAG_ACTIVE)) activate_actor(tag);
    if (!(arrow->flags & ACTOR_FLAG_ACTIVE)) activate_actor(arrow);
    card = flight_card();
    tag->pos.x = (M(TOWER_SIDE) ? (card ? 120 : 112) : (card ? 8 : 16)) * 32;
    arrow->pos.x = (M(TOWER_SIDE) ? 144 : 8) * 32;
    tag->pos.y = arrow->pos.y = 8 * 32;
    tag->frame = tag->frame_start + card;
    if (card) arrow->flags |= ACTOR_FLAG_HIDDEN;
    arrow->frame = arrow->frame_start + (M(TOWER_SIDE) ? 1 : 0);
    tag->anim_tick = arrow->anim_tick = 255;
}

static void hud_load(void) {
    UBYTE i;
    UBYTE attributes[60];
    HIDE_WIN;
    VBK_REG = VBK_BANK_1;
    set_bkg_data(HUD_FIRST_TILE, HUD_GLYPH_COUNT, hud_glyphs);
    for (i = 0; i != 60; ++i) attributes[i] = HUD_TILE_ATTR;
    set_win_tiles(0, 0, 20, 3, attributes);
    VBK_REG = VBK_BANK_0;

    /* Labels and scales are immutable until another window takes over. */
    for (i = 0; i != 60; ++i) attributes[i] = HUD_FIRST_TILE;
    hud_text(attributes, 0, "FUEL");
    attributes[11] = TILE('%');
    hud_text(attributes + 20, 5, "ALT");
    hud_text(attributes + 40, 0, "ARMS");
    for (i = 33; i != 40; ++i) attributes[i] = HUD_FIRST_TILE + HUD_SCALE;
    attributes[36] = HUD_FIRST_TILE + HUD_GATE;
    for (i = 0; i != 3; ++i) set_win_tiles(0, i, 20, 1, attributes + i * 20);
    last_arms = last_arm_state = last_aim = last_fuel = last_speed = last_icon = 255;
    last_alt = 0xffffu;
}

void starship_hud_update(void) BANKED {
    UBYTE aim, icon, reveal;
    reveal = (INT16)M(HUD_TICK) < 0;
    if (reveal) hud_load();
    M(HUD_TICK) = 0;
    VBK_REG = VBK_BANK_0;

    /* Sample on the same tick as flight_card, including the burn cue.
     * A steady descent normally writes only the three altitude tiles. */
    if (M(ALTITUDE) != last_alt) {
        last_alt = M(ALTITUDE);
        hud_number(digits, last_alt);
        set_win_tiles(9, 1, 3, 1, digits);
    }
    icon = speed_icon((INT16)M(VY));
    if (icon != last_icon || M(SPEED) != last_speed) {
        last_icon = icon;
        last_speed = M(SPEED);
        digits[0] = HUD_FIRST_TILE + icon;
        hud_number(digits + 1, last_speed);
        set_win_tiles(0, 1, 4, 1, digits);
    }
    hud_arms(M(ARMS));
    if (M(FUEL) != last_fuel) hud_fuel(M(FUEL));
    aim = aim_position(M(X));
    if (aim != last_aim) hud_aim(aim);
#ifndef STARSHIP_HOST_TEST
    if (deck_frozen) {
        UBYTE label[7];
        hud_text(label,0," PAUSE ");
        set_win_tiles(13,0,7,1,label);
        /* Restore the label on release even without an aim change. */
        last_aim=255;
    }
#endif
    tower_indicator_update();
    if (reveal) {
        /* ui_set_pos takes screen pixels. The VBlank handler adds WX bias. */
        ui_set_pos(0, HUD_WINDOW_Y);
        SHOW_WIN;
    }
}
