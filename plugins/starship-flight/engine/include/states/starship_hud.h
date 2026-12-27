#ifndef STATE_STARSHIP_HUD_H
#define STATE_STARSHIP_HUD_H

#include <gbdk/platform.h>

/* Called only while phase==2, after the native flight state derives telemetry.
 * HUD_TICK=-1 reloads glyphs, attributes and cached meter/guidance rows. */
void starship_hud_update(void) BANKED;
void starship_hud_clear_indicator(void) BANKED;

#endif
