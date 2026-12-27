#ifndef STARSHIP_WINDOW_H
#define STARSHIP_WINDOW_H
#include <gbdk/platform.h>
#include "states/starship_panels.h"

void panel_update(void) BANKED;
void loss_draw(void) BANKED;

typedef struct {
    UBYTE first, rows, count;
    const UBYTE *tiles, *map;
} panel_t;

#ifdef PANEL_RENDERER
#include "ui.h"
#include "vm.h"
#include "data/game_globals.h"
#define M(NAME) script_memory[VAR_##NAME]

/* Called in the bank holding the tiles. Flight reserves C0..FF.
 * Title and panorama have fewer actors and can also use A0..BF. */
static void panel_load(const panel_t *p) {
    UBYTE i;
    UBYTE attr[20];
    HIDE_WIN;
    VBK_REG = VBK_BANK_1;
    set_bkg_data(p->first, p->count, p->tiles);
    for (i=0; i<20; i++) attr[i]=0x8f;
    for (i=0; i<p->rows; i++) set_win_tiles(0,i,20,1,attr);
    VBK_REG = VBK_BANK_0;
}
static void panel_map(const panel_t *p, UBYTE variant) {
    set_win_tiles(0,0,20,p->rows,p->map + (UWORD)variant*p->rows*20);
}
static void panel_show(const panel_t *p) {
    ui_set_pos(0,144-p->rows*8);
    SHOW_WIN;
}
#endif
#endif
