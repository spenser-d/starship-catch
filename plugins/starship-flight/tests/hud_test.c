/* Exercise the real HUD on the host. Only the display I/O is stubbed. */
#include <assert.h>
#include <string.h>
#include "starship_test_host.h"

#define ACTOR_FLAG_PINNED 128
#define actors_len 0
#define HIDE_WIN ((void)0)
#define SHOW_WIN ((void)0)
#define VBK_BANK_0 0
#define VBK_BANK_1 1
#define set_bkg_data(...) ((void)0)
#define ui_set_pos(x,y) assert((x) == 0 && (y) == 120)
static UBYTE VBK_REG, screen[3][20];

static void set_win_tiles(int x, int y, int w, int h, UBYTE *data) {
    assert(x >= 0 && x + w <= 20 && y >= 0 && y + h <= 3);
    if (VBK_REG == VBK_BANK_0) memcpy(screen[y] + x, data, w);
}

#include "../engine/src/states/starship_hud.c"

static void render(int fuel, int arms) {
    M(FUEL) = fuel;
    M(FUEL_PERCENT) = (fuel + 9) / 18;
    M(ARMS) = arms;
    M(HUD_TICK) = 7;
    starship_hud_update();
    for (int y = 0; y < 3; ++y)
        for (int x = 0; x < 20; ++x)
            assert(screen[y][x] >= HUD_FIRST_TILE && screen[y][x] < HUD_FIRST_TILE + HUD_GLYPH_COUNT);
}

int main(void) {
    int prev = 0;
    M(HUD_TICK) = (UWORD)-1;
    starship_hud_update();
    for (int x = 0; x <= 144 * 16; ++x) {
        M(TOWER_SIDE) = 0;
        int pos = aim_position(x);
        assert(pos >= prev && pos <= 27);
        assert((pos >= 12 && pos < 16) == (x >= 52 * 16 && x <= 72 * 16));
        M(TOWER_SIDE) = 1;
        assert(aim_position(x) == 27 - pos);
        prev = pos;
    }
    M(ALTITUDE) = 97;
    assert(speed_icon(16) == HUD_FALL);
    M(ALTITUDE) = 96;
    assert(speed_icon(9) == HUD_FAST && speed_icon(8) == HUD_FALL);
    assert(speed_icon(3) == HUD_FALL && speed_icon(2) == HUD_SOFT);
    assert(speed_icon(0) == HUD_HOVER && speed_icon(-1) == HUD_RISE);

    M(X) = 112 * 16;
    render(180, 0);
    assert(screen[0][19] == HUD_FIRST_TILE + HUD_RIGHT);
    for (int i = 5; i <= 8; ++i) assert(screen[0][i] == HUD_FIRST_TILE + HUD_CYAN_BAR + 5);
    assert(screen[0][9] == TILE('1') && screen[0][10] == TILE('0'));
    M(X) = 62 * 16;
    render(1, 24);
    assert(screen[0][5] == HUD_FIRST_TILE + HUD_AMBER_BAR + 1);
    assert(screen[0][9] == TILE('<') && screen[0][10] == TILE('1'));
    assert(screen[0][13] == TILE('A') && screen[1][16] > HUD_FIRST_TILE + HUD_GATE);
    for (int i = 13; i <= 19; ++i) assert(screen[2][i] == HUD_FIRST_TILE + HUD_CYAN_BAR + 5);
    render(0, 0);
    assert(screen[0][5] == HUD_FIRST_TILE + HUD_AMBER_BAR);
    assert(screen[0][9] == TILE(' ') && screen[0][10] == TILE('0'));
    return 0;
}
