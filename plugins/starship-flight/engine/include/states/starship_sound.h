#ifndef STARSHIP_SOUND_H
#define STARSHIP_SOUND_H

#include <gbdk/platform.h>

void flight_sound_init(void) BANKED;
void flight_sound_update(void) BANKED;
void flight_sound_stop(void) BANKED;

#endif
