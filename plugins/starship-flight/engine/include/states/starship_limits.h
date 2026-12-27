#ifndef STARSHIP_LIMITS_H
#define STARSHIP_LIMITS_H

/* Canonical left tower, in sixteenths of a pixel per position or tick. */
#define CATCH_CENTER (62 * 16)
#define CATCH_RADIUS (M(MODE) ? 64 : 112)
#define CATCH_SPAN_LEFT (CATCH_CENTER - CATCH_RADIUS)
#define CATCH_SPAN_RIGHT (CATCH_CENTER + CATCH_RADIUS)
/* Flight sprite landmarks, measured from the nose in opening_design.HULL.
 * The closed front rail and both shoulder lugs meet at sprite row 13. */
#define ARM_PIVOT_Y 464
#define RAIL_Y ((ARM_PIVOT_Y + 13) * 16)
#define LUG_OFFSET (13 * 16)
#define BELL_OFFSET (45 * 16)
#define SEAT_Y (RAIL_Y - LUG_OFFSET)
#define STROKE_TICKS 32
/* Prompt midway through the available lead at terminal descent speed. */
#define GRIP_ALT ((BELL_OFFSET - LUG_OFFSET) / 16 + STROKE_TICKS / 2)
#define RAIL_OVERLAP (16 * 16)
#define SIDE_LIMIT (M(MODE) ? 2 : 4)

#define SOFT_VY 2
#define NORMAL_MAX_VY 7
#define HARD_MAX_VY 4
#define RETURN_RESERVE 180
#define FINE_STEER_Y (432 * 16)
#define ENGINE_PANEL_ALT 72

#endif
