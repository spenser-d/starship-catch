#ifndef FLIGHT_LOG_H
#define FLIGHT_LOG_H

#ifdef FLIGHT_LOG_TEST
#include <stdint.h>
typedef uint8_t UBYTE;
typedef uint16_t UWORD;
typedef uint32_t UINT32;
#define BANKED
#else
#include <gbdk/platform.h>
#endif

typedef struct {
    UINT32 catches;
    UWORD best[2], streak, mission_best[8];
    UWORD code, ticks;
    UBYTE unlocked, mode, side, mission;
} flight_log_t;

extern flight_log_t flight_log;

/* Call once after data_init. Mode 0/1, mission 0 for free play or 1..8.
 * Store one raw button byte per live physics step (including contact).
 * Only commit controlled catches. Failed attempts simply start over. */
void flight_log_load(void) BANKED;
void flight_log_begin(UBYTE mode, UBYTE side, UBYTE mission, UWORD code) BANKED;
void flight_log_tick(UBYTE buttons) BANKED;
void flight_log_commit(UWORD score, UWORD streak, UBYTE unlocked) BANKED;

/* Replay the last controlled catch. Never record or commit during playback.
 * No replay if ticks == 0. After ticks calls, next() returns neutral. */
void flight_log_rewind(void) BANKED;
UBYTE flight_log_next(void) BANKED;

#endif
