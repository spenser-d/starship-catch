#ifndef STARSHIP_GUIDANCE_H
#define STARSHIP_GUIDANCE_H

#include "states/starship_limits.h"
#ifndef STARSHIP_HOST_TEST
#include "states/flight_deck.h"
#define PANEL_ALT (deck_mission==6 ? 92 : ENGINE_PANEL_ALT)
#else
#define PANEL_ALT ENGINE_PANEL_ALT
#endif

/* Approximate remaining powered descent after the final stage change.
 * Keep the release cue quiet if the arms will intercept a gentle burn. */
static UBYTE flight_ease(void) {
    INT16 vy = M(VY);
    if (!M(THRUST) || vy > 3 || M(ALTITUDE) > ENGINE_PANEL_ALT) return 0;
    return M(ALTITUDE) >= (vy == 3 ? 11 : vy == 2 ? 6 : 3);
}

/* The window opens ahead of the modeled braking distance, leaving
 * roughly a fifth of a second to respond to the cue at terminal speed. */
static UBYTE flight_card(void) {
    static const UBYTE burn_alt[] = {0,0,0,0,17,19,22,24,28,31,34,36,38,40,42,44,46};
    INT16 vy = M(VY);
    if (M(ALTITUDE) > PANEL_ALT) return 0;
    if (M(OUTCOME)) return 2;
    /* A gentle approach with height left is at risk of reversing. */
    if (flight_ease()) return 6;
    if (M(THRUST)) return 2 + M(ENGINE_COUNT);
#ifndef STARSHIP_HOST_TEST
    if(deck_mission==5 && M(ALTITUDE)>40) return 2;
    if(deck_code==11001) return M(SIDE_THRUST)?3:2;
    if(deck_mission==6 && M(FUEL) && vy>=12 && M(ALTITUDE)<=burn_alt[vy]+29) return 1;
#endif
    if (M(FUEL) && vy >= 4 && vy <= 16 && M(ALTITUDE) <= burn_alt[vy]+(M(FUEL)>130 ? 6 : 0)) return 1;
    return M(SIDE_THRUST) ? 3 : 2;
}

#endif
