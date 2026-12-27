#pragma bank 255
#define PANEL_RENDERER
#include "states/starship_window.h"
#include "states/flight_deck.h"
#include "states/starship_limits.h"
#include "states/starship_loss_data.h"

void loss_draw(void) BANKED {
    UBYTE code=M(REASON);
    const panel_t *p;
    if (code>5) code=0;
    if (code==2) {
        if (M(ABS_VX)>SIDE_LIMIT) code=6;
        else if (M(TEMP2)==1 && !M(FUEL)) code=8;

    }
    if (code==3 && deck_mission>=7 && (M(X)<58*16 || M(X)>66*16)) code=10;
    else if (code==3 && !M(DX)) code=7;
    p=losses[code];
    panel_load(p);
    panel_map(p,0);
    panel_show(p);
}
