#pragma bank 255

/* Dedicated24px flight HUD. UI patterns occupy CGB bank1 C0..FE;
 * dialogue/menu rendering reclaims them outside flight. */
#include "states/starship_hud.h"
#include "states/starship_hud_tiles.h"
#include "ui.h"
#include "vm.h"
#include "data_manager.h"
#include "actor.h"
#include "data/game_globals.h"

#define M(NAME) script_memory[VAR_##NAME]
#define HUD_FIRST_TILE 0xC0u
#define HUD_WINDOW_Y 120u
#define HUD_TILE_ATTR 0x8Fu

static UBYTE hud_previous_arms;
static UBYTE hud_cached_tiles[60];

static UBYTE hud_tile(UBYTE ch, UBYTE warning) {
    UBYTE i;
    if (warning) {
        for (i = 0; i != HUD_WARNING_CHAR_COUNT; ++i)
            if (hud_warning_characters[i] == ch)
                return HUD_FIRST_TILE + HUD_WARNING_OFFSET + i;
    }
    if (ch >= '0' && ch <= '9') return HUD_FIRST_TILE + 1 + ch - '0';
    if (ch >= 'A' && ch <= 'Z') return HUD_FIRST_TILE + 11 + ch - 'A';
    if (ch == '%') return HUD_FIRST_TILE + 37;
    if (ch == '<') return HUD_FIRST_TILE + 38;
    if (ch == '>') return HUD_FIRST_TILE + 39;
    return HUD_FIRST_TILE;
}

static void hud_text(UBYTE *row, UBYTE x, const unsigned char *text, UBYTE warning) {
    while (*text && x < 20) row[x++] = hud_tile(*text++, warning);
}

static void hud_number(UBYTE *row, UBYTE x, UWORD value) {
    if (value > 999) value = 999;
    if (value >= 100) row[x] = hud_tile('0' + value / 100, 0);
    if (value >= 10) row[x + 1] = hud_tile('0' + (value / 10) % 10, 0);
    row[x + 2] = hud_tile('0' + value % 10, 0);
}

static void hud_meter(UBYTE *row, UBYTE x, UBYTE count,
                      UWORD amount, UWORD maximum, UBYTE amber) {
    UBYTE i, fill, offset;
    UWORD pixels;
    pixels = amount * count * 5 / maximum;
    offset = amber ? HUD_AMBER_BAR_OFFSET : HUD_GREEN_BAR_OFFSET;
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
    INT16 vy;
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
    vy = (INT16)M(VY);

    /* Instruments report the flight; the player judges the burns and path. */
    for (i = 0; i != 20; ++i) row[i] = HUD_FIRST_TILE;
    hud_text(row, 0, "FUEL", 0);
    hud_meter(row, 5, 8, fuel, 100, fuel <= 3);
    if (fuel == 100) row[15] = hud_tile('1', 0);
    if (fuel >= 10) row[16] = hud_tile('0' + (fuel / 10) % 10, 0);
    row[17] = hud_tile('0' + fuel % 10, 0);
    row[18] = hud_tile('%', 0);
    hud_commit(0, row);

    for (i = 0; i != 20; ++i) row[i] = HUD_FIRST_TILE;
    hud_text(row, 0, vy < 0 ? "ASCENT" : (vy > 0 ? "DESCENT" : "HOVER"), 0);
    hud_number(row, 8, M(SPEED));
    hud_text(row, 12, "ALT", 0);
    hud_number(row, 16, M(ALTITUDE));
    hud_commit(1, row);

    for (i = 0; i != 20; ++i) row[i] = HUD_FIRST_TILE;
    hud_text(row, 0, "ARMS", 0);
    if (!arms) hud_text(row, 5, "OPEN", 0);
    else if (arms == 24) hud_text(row, 5, "CLOSED", 0);
    else if (arms < hud_previous_arms) hud_text(row, 5, "OPENING", 0);
    else hud_text(row, 5, "CLOSING", 0);
    hud_meter(row, 15, 5, arms, 24, 0);
    hud_previous_arms = arms;
    hud_commit(2, row);
    tower_indicator_update();
    if (reveal) {
        ui_set_pos(WIN_LEFT_X, HUD_WINDOW_Y);
        SHOW_WIN;
    }
}
