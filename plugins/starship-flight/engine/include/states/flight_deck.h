#ifndef FLIGHT_DECK_H
#define FLIGHT_DECK_H
#include <gbdk/platform.h>
extern UBYTE deck_replay, deck_mission, deck_frozen;
extern UWORD deck_code;
void deck_command(UBYTE panel, UBYTE fresh, UBYTE pressed) BANKED;
void deck_start(void) BANKED;
void deck_report(void) BANKED;
void deck_retry(void) BANKED;
#endif
