#pragma bank 255
#define PANEL_RENDERER
#include "states/starship_window.h"
#include "states/starship_panel_data.h"
#include "input.h"
#include "states/flight_deck.h"

static UBYTE cursor, clamp_age, advance_ticks;

static void page(const panel_t *p) {
    panel_load(p);
    panel_map(p,0);
    panel_show(p);
}

static void finish(UBYTE selection) {
    M(CHOICE)=selection;
    M(PANEL)=0;
}

/* A command starts with PANEL_NEW set. Scripts wait for acknowledgement.
 * A held burn, pause press or preceding menu key must never select twice. */
void panel_update(void) BANKED {
    UBYTE id=M(PANEL);
    UBYTE pressed=joy_pressed;
    if (id>=PANEL_DECK) {
        UBYTE fresh=M(PANEL_NEW);
        M(PANEL_NEW)=0;
        deck_command(id,fresh,pressed);
        return;
    }
    if (M(PANEL_NEW)) {
        M(PANEL_NEW)=0;
        cursor=0;
        advance_ticks=0;
        if (!deck_replay && (deck_code>=12001 || (deck_code>10000 && deck_code<11000))) {
            if(id==PANEL_READY || id==PANEL_PERFECT_READY) advance_ticks=35;
            if(id==PANEL_REPORT) advance_ticks=105;
        }
        if (id == PANEL_REPORT) {
            deck_report();
            return;
        }
        switch (id) {
        case PANEL_HELP1: page(&help1_panel); break;
        case PANEL_HELP2: page(&help2_panel); break;
        case PANEL_HELP3: page(&help3_panel); break;
        case PANEL_PAUSE: page(&pause_panel); break;
        case PANEL_OPTIONS: page(&options_panel); break;
        case PANEL_MISS: loss_draw(); break;
        default:
            if(id==PANEL_SECURED || id==PANEL_PERFECT) {
                panel_load(&catch_panel);
                clamp_age=0;
                panel_map(&catch_panel,5+id-PANEL_SECURED);
                panel_show(&catch_panel);
                break;
            }
            panel_map(&catch_panel,id-PANEL_SECURED);
            panel_show(&catch_panel);
            if(id==PANEL_BANANAS) finish(0);
            break;
        }
        return;
    }
    if (advance_ticks && !(pressed & (J_A|J_B)) && !--advance_ticks) { finish(1); return; }
    /* Confirm capture with two small inward movements of the jaws. */
    if (id==PANEL_SECURED || id==PANEL_PERFECT) {
        if (++clamp_age==3) panel_map(&catch_panel,7+id-PANEL_SECURED);
        if (clamp_age==6) {
            panel_map(&catch_panel,id-PANEL_SECURED);
            finish(0);
        }
    } else if (id<=PANEL_HELP3) {
        if ((pressed & J_B) || (pressed & J_START)) finish(0);
        else if ((pressed & J_A) || (pressed & J_RIGHT)) {
            if(id==PANEL_HELP3) finish(0);
            else {M(PANEL)++;M(PANEL_NEW)=1;}
        } else if ((pressed & J_LEFT) && id>PANEL_HELP1) {
            M(PANEL)--;M(PANEL_NEW)=1;
        }
    } else if (id==PANEL_PAUSE || id==PANEL_OPTIONS) {
        if ((pressed & J_UP) || (pressed & J_DOWN)) {
            cursor=(cursor+((pressed & J_UP)?2:1))%3;
            panel_map(id==PANEL_PAUSE ? &pause_panel : &options_panel,cursor);
            M(CURSOR_CUE)=1;
        } else if ((pressed & J_B)) {
            if(id==PANEL_PAUSE) finish(1);
            else {M(PANEL)=PANEL_REPORT;M(PANEL_NEW)=1;}
        } else if (pressed & (J_A|J_START)) {
            if(cursor==1) deck_retry();
            finish(cursor+1);
        }
    } else if (id==PANEL_REPORT && (pressed & J_B)) {
        M(PANEL)=PANEL_OPTIONS; M(PANEL_NEW)=1;
    } else if (id==PANEL_MISS && (pressed & J_B)) finish(2);
    else if ((pressed & J_A)) {
        if(id==PANEL_MISS) deck_retry();
        finish(1);
    }
}
