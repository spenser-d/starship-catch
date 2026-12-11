#pragma bank 255

/* Dedicated 24px flight HUD. UI patterns occupy CGB bank1 C0..FE;
 * dialogue/menu rendering reclaims them outside flight. */
#include "states/starship_limits.h"
#include "states/starship_hud_tiles.h"
#ifndef STARSHIP_HOST_TEST
#include "states/starship_hud.h"
#include "ui.h"
#include "vm.h"
#include "data_manager.h"
#include "actor.h"
#include "data/game_globals.h"
#endif

#define M(NAME) script_memory[VAR_##NAME]
#define HUD_FIRST_TILE 0xC0u
#define HUD_WINDOW_Y 120u
#define HUD_TILE_ATTR 0x8Fu

static UBYTE hud_previous_arms;
static UBYTE hud_cached_tiles[60];

#define TILE(ch) (HUD_FIRST_TILE + hud_ascii[(UBYTE)(ch)])

static void hud_text(UBYTE *row, UBYTE x, const char *text) {
    while (*text && x < 20) row[x++] = TILE(*text++);
}

static void hud_number(UBYTE *row, UBYTE x, UWORD value) {
    if (value > 999) value = 999;
    if (value >= 100) row[x] = TILE('0' + value / 100);
    if (value >= 10) row[x + 1] = TILE('0' + (value / 10) % 10);
    row[x + 2] = TILE('0' + value % 10);
}

/* Four center positions span the receiving arms. Outside, each step
 * represents four pixels. Reflect the needle, not the flight model. */
static UBYTE aim_position(INT16 x) {
    UBYTE pos;
    if (x < CATCH_SPAN_LEFT) {
        pos = (CATCH_SPAN_LEFT - 1 - x) >> 6;
        pos = pos > 11 ? 0 : 11 - pos;
    } else if (x > CATCH_SPAN_RIGHT) {
        pos = (x - CATCH_SPAN_RIGHT - 1) >> 6;
        pos = pos > 11 ? 27 : 16 + pos;
    } else {
        pos = 12 + (x - CATCH_SPAN_LEFT) / ((CATCH_SPAN_RIGHT - CATCH_SPAN_LEFT) / 4 + 1);
    }
    return M(TOWER_SIDE) ? 27 - pos : pos;
}

static UBYTE speed_icon(INT16 vy) {
    if (vy < 0) return HUD_RISE;
    if (!vy) return HUD_HOVER;
    if (vy <= SOFT_VY) return HUD_SOFT;
    if (vy > HARD_MAX_VY && M(ALTITUDE) <= 96) return HUD_FAST;
    return HUD_FALL;
}

static void hud_meter(UBYTE *row, UBYTE x, UBYTE count,
                      UWORD amount, UWORD maximum, UBYTE amber) {
    UBYTE i, fill, offset;
    UWORD pixels;
    pixels = amount * count * 5 / maximum;
    if (amount && !pixels) pixels = 1;
    offset = amber ? HUD_AMBER_BAR : HUD_CYAN_BAR;
    for (i = 0; i != count; ++i) {
        fill = pixels > 5 ? 5 : pixels;
        row[x + i] = HUD_FIRST_TILE + offset + fill;
        pixels -= fill;
    }
}

static void hud_commit(UBYTE y, UBYTE *row) {
    UBYTE x, first, last;
    UBYTE *cache;
    cache = hud_cached_tiles + y * 20;
    first = 20;
    last = 0;
    for (x = 0; x != 20; ++x) {
        if (row[x] != cache[x]) {
            cache[x] = row[x];
            if (first == 20) first = x;
            last = x;
        }
    }
    if (first != 20) set_win_tiles(first, y, last - first + 1, 1, row + first);
}

void starship_hud_clear_indicator(void) BANKED {
    if (actors_len < 19) return;
    actors[17].flags |= ACTOR_FLAG_HIDDEN;
    actors[18].flags |= ACTOR_FLAG_HIDDEN;
}

static void tower_indicator_update(void) {
    actor_t *tag, *arrow;
    if (actors_len < 19) return;
    tag = actors + 17; arrow = actors + 18;
    /* Pinned positions are screen pixels, completely independent of camera
     * scroll and tile boundaries. The whole card stays at y8 on either side. */
    tag->flags = (tag->flags & ~(ACTOR_FLAG_HIDDEN | ACTOR_FLAG_DISABLED)) | ACTOR_FLAG_PINNED;
    arrow->flags = (arrow->flags & ~(ACTOR_FLAG_HIDDEN | ACTOR_FLAG_DISABLED)) | ACTOR_FLAG_PINNED;
    if (!(tag->flags & ACTOR_FLAG_ACTIVE)) activate_actor(tag);
    if (!(arrow->flags & ACTOR_FLAG_ACTIVE)) activate_actor(arrow);
    tag->pos.x = (M(TOWER_SIDE) ? 112 : 16) * 32;
    arrow->pos.x = (M(TOWER_SIDE) ? 144 : 8) * 32;
    tag->pos.y = arrow->pos.y = 8 * 32;
    tag->frame = tag->frame_start;
    arrow->frame = arrow->frame_start + (M(TOWER_SIDE) ? 1 : 0);
    tag->anim_tick = arrow->anim_tick = 255;
}

static void hud_load(void) {
    UBYTE i;
    UBYTE attributes[60];
    HIDE_WIN;
    VBK_REG = VBK_BANK_1;
    set_bkg_data(HUD_FIRST_TILE, HUD_GLYPH_COUNT, hud_glyphs);
    for (i = 0; i != 60; ++i) {
        attributes[i] = HUD_TILE_ATTR;
        hud_cached_tiles[i] = 255;
    }
    set_win_tiles(0, 0, 20, 3, attributes);
    VBK_REG = VBK_BANK_0;
    hud_previous_arms = M(ARMS);
}

void starship_hud_update(void) BANKED {
    UBYTE i, fuel, arms, state_changed, reveal;
    UBYTE row[20];
    UBYTE aim;
    arms = M(ARMS);
    state_changed = (arms == 0 && hud_previous_arms != 0) ||
                    (arms != 0 && hud_previous_arms == 0) ||
                    (arms == 24 && hud_previous_arms != 24);
    reveal = (INT16)M(HUD_TICK) < 0;
    if (reveal) {
        hud_load();
        M(HUD_TICK) = 0;
    } else {
        ++M(HUD_TICK);
        if (M(HUD_TICK) < 8 && !state_changed) {
            tower_indicator_update();
            return;
        }
        M(HUD_TICK) = 0;
    }
    VBK_REG = VBK_BANK_0;
    fuel = M(FUEL_PERCENT);
    aim = aim_position(M(X));

    /* Left column: reserve, motion, arms. Right column: lateral error
     * above the arm meter. The percentage still refers to the full tank. */
    for (i = 0; i != 20; ++i) row[i] = HUD_FIRST_TILE;
    hud_text(row, 0, "FUEL");
    hud_meter(row, 5, 4, M(FUEL), RETURN_RESERVE, fuel <= 3);
    if (M(FUEL) && M(FUEL) < 18) hud_text(row, 9, "<1%");
    else {
        hud_number(row, 8, fuel);
        row[11] = TILE('%');
    }
    if (aim >= 12 && aim < 16) hud_text(row, 13, "ALIGNED");
    else {
        hud_text(row, 15, "AIM");
        if (aim < 12) row[19] = HUD_FIRST_TILE + HUD_RIGHT;
        else row[13] = HUD_FIRST_TILE + HUD_LEFT;
    }
    hud_commit(0, row);

    for (i = 0; i != 13; ++i) row[i] = HUD_FIRST_TILE;
    row[0] = HUD_FIRST_TILE + speed_icon((INT16)M(VY));
    hud_number(row, 1, M(SPEED));
    hud_text(row, 5, "ALT");
    hud_number(row, 9, M(ALTITUDE));
    for (i = 13; i != 20; ++i) row[i] = HUD_FIRST_TILE + HUD_SCALE;
    row[16] = HUD_FIRST_TILE + HUD_GATE;
    row[13 + (aim >> 2)] += 1 + (aim & 3);
    hud_commit(1, row);

    for (i = 0; i != 13; ++i) row[i] = HUD_FIRST_TILE;
    hud_text(row, 0, "ARMS");
    if (!arms) hud_text(row, 5, "OPEN");
    else if (arms == 24) hud_text(row, 5, "CLOSED");
    else if (arms < hud_previous_arms) hud_text(row, 5, "OPENING");
    else hud_text(row, 5, "CLOSING");
    hud_meter(row, 13, 7, arms, 24, 0);
    hud_previous_arms = arms;
    hud_commit(2, row);
    tower_indicator_update();
    if (reveal) {
        /* ui_set_pos takes screen pixels. The VBlank handler adds WX bias. */
        ui_set_pos(0, HUD_WINDOW_Y);
        SHOW_WIN;
    }
}
