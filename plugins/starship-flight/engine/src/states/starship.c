#pragma bank 255

/* Dedicated frame-rate flight scene. Native GB Studio scripts still own the
 * menus, introduction, initialization, pause, results and celebrations. */
#ifdef STARSHIP_HOST_TEST
#include "starship_test_host.h"
#else
#include "states/starship.h"
#include "states/flight_deck.h"
#include "states/flight_log.h"
#include "states/starship_hud.h"
#include "states/starship_window.h"
#include "states/starship_sound.h"
#include "actor.h"
#include "camera.h"
#include "input.h"
#include "vm.h"
#include "fade_manager.h"
#include "data_manager.h"
#include "data/game_globals.h"
#endif

#include "states/starship_limits.h"

#define M(NAME) script_memory[VAR_##NAME]
#define REAR (actors + 1)
#define SHIP (actors + 2)
#define EXHAUST (actors + 3)
#define FRONT (actors + 4)

/* Flight positions use 1/16px. Keep the 16x48 hull above the 24px HUD. */
#define FLIGHT_MAX_X (144 * 16)
#define FLIGHT_MAX_Y (504 * 16)

static INT16 flight_abs(INT16 value) { return value < 0 ? -value : value; }
static INT16 flight_clamp(INT16 value, INT16 low, INT16 high) {
    if (value < low) return low;
    if (value > high) return high;
    return value;
}

/* Assumed Ship landing model, 150t dry + 0.25t per fuel unit, 250tf/engine.
 * Q256 flow and impulse stay coupled at every update, including the final
 * partial burn. The display deliberately keeps its authored 10% game scale. */
static UWORD flight_charge(UWORD requested) {
    UWORD available, paid;
    available = ((UWORD)M(FUEL) << 8) - M(FUEL_FRACTION);
    paid = requested < available ? requested : available;
    available -= paid;
    M(FUEL) = (available + 255u) >> 8;
    M(FUEL_FRACTION) = ((UWORD)M(FUEL) << 8) - available;
    return paid;
}

static void flight_fail(UBYTE reason) {
    M(OUTCOME) = 2;
    M(REASON) = reason;
    M(PHASE) = 4;
    M(THRUST) = 0;
    M(SIDE_THRUST) = 0;
    M(CATCH_LOCK) = 0;
    M(SIDE_CLOCK) = M(SIDE_COMMAND) = 0;
}

static void flight_secure(void) {
    INT16 penalty;
    penalty = (flight_abs((INT16)M(X) - CATCH_CENTER)-12)/2;
    if (penalty < 0) penalty = 0;
    M(ALIGN_SCORE) = flight_clamp(400 - penalty * 6, 0, 400);
    penalty = 0;
    if (M(ABS_VX) > 1) penalty += (M(ABS_VX) - 1) * 50;
    if (M(VY) > SOFT_VY) penalty += (M(VY) - SOFT_VY) * 40;
    M(SOFT_SCORE) = flight_clamp(400 - penalty, 0, 400);
    M(FUEL_SCORE) = M(FUEL) >= 16 ? 200 : M(FUEL) * 12;
    M(SCORE) = M(ALIGN_SCORE) + M(SOFT_SCORE) + M(FUEL_SCORE);
    M(PERFECT) = M(SCORE) == 1000;
    if (M(MODE) == 0) {
        if (M(SCORE) > M(BEST_NORMAL)) M(BEST_NORMAL) = M(SCORE);
    } else {
        if (M(SCORE) > M(BEST_HARD)) M(BEST_HARD) = M(SCORE);
    }
    M(OUTCOME) = 1;
    M(PHASE) = 3;
    M(THRUST) = 0;
    M(SIDE_THRUST) = 0;
    M(CATCH_LOCK) = 0;
    M(SIDE_CLOCK) = M(SIDE_COMMAND) = 0;
    M(Y) = SEAT_Y;
}

static void flight_visible(actor_t *actor) {
    actor->flags &= ~(ACTOR_FLAG_HIDDEN | ACTOR_FLAG_DISABLED);
    if (!(actor->flags & ACTOR_FLAG_ACTIVE)) activate_actor(actor);
}

#ifndef STARSHIP_HOST_TEST
static void coastal_mist(void) {
    UBYTE i, drift;
    actor_t *wisp;
    INT16 x, y;
    if (actors_len != 9) return;
    /* In the upper atmosphere, recycle the two idle shore actors for
     * nearer streaks of vapor. Faster travel gives depth without touching
     * the sky tilemap or adding a single object to the terminal approach. */
    if (M(CAM_Y) < 376) {
        /* VM slots are unsigned. Keep offsets above the camera negative. */
        const INT16 camera = (INT16)M(CAM_Y);
        for (i=0;i<2;++i) {
            wisp=actors+7+i;
            y = (i ? 342 : 212) - ((camera - 72) >> 2);
            if (y > camera + 31 || y < camera - 46) {
                wisp->flags |= ACTOR_FLAG_HIDDEN;
                continue;
            }
            x = i ? 128 - ((camera - 220) >> 2) : (camera - 140) >> 2;
            wisp->pos.x=(M(TOWER_SIDE)?128-x:x)*32;
            wisp->pos.y=y*32;
            wisp->anim_tick=255;
            flight_visible(wisp);
        }
        return;
    }
    /* Separate 8x16 rows below the moving jaws. Each can share its
     * scanlines with the hull and exhaust without dropping objects. */
    for (i = 0; i < 2; ++i) {
        wisp = actors + 7 + i;
        y = i ? 516 : 496;
        if (y > M(CAM_Y) + 32) {
            wisp->flags |= ACTOR_FLAG_HIDDEN;
            continue;
        }
        drift = (UBYTE)(sys_time + (i ? 48 : 0));
        if (drift > 127) drift = 255 - drift;
        x = i ? 128 - (drift >> 2) : 4 + (drift >> 1);
        /* Residual exhaust pushes the existing two banks of mist apart.
         * Leave live flight and both hardware sprite bands unchanged. */
        if (M(PHASE) == 10 && M(MAIN_PAID)) {
            UBYTE age = M(TIMER);
            UBYTE gust = age < 12 ? age : 12 + ((age - 12) >> 2);
            x = i ? x + (gust >> 1) : x - gust;
            if (x < 0) x = 0;
            if (x > 128) x = 128;
        }
        wisp->pos.x = (M(TOWER_SIDE) ? 128 - x : x) * 32;
        wisp->pos.y = y * 32;
        wisp->anim_tick = 255;
        flight_visible(wisp);
    }
}
#endif

/* Exhaust groups in tools/build_art.py point right first, then left.
 * Positive acceleration throws the exhaust to screen left. */
static UBYTE burn_frame(INT16 command) {
    UBYTE tick = M(TICK);
    UBYTE cel = tick >= 18 ? 3 : tick >= 12 ? 2 : tick >= 6 ? 1 : 0;
    UBYTE beat = cel & 1;
    UBYTE stage = 3 - M(ENGINE_COUNT);
    if (!M(THRUST)) return (command > 0 ? 46 : 44) + beat;
    if (command) {
        UBYTE base = M(PREV_Y) >= FINE_STEER_Y && flight_abs(M(SIDE_COMMAND)) == 1 ? 32 : 20;
        return base + (command > 0 ? 6 : 0) + stage * 2 + beat;
    }

    /* With the arms closing, show small, balanced trim pulses as the
     * pilot holds the burn. Center between corrections and at lock.
     * Bias the first pulse toward the middle of the receiving span. */
    if (M(ARMS) >= 12 && M(PY) < 463 && !beat) {
        UBYTE left = M(X) < CATCH_CENTER;
        if (M(TOWER_SIDE)) left ^= 1;
        if (tick >= 12) left ^= 1;
        return (left ? 38 : 32) + stage * 2 + (tick >= 12);
    }
    return stage * 4 + cel;
}

static void flight_render(void) {
    UBYTE stage, ship_frame, burning;
    INT16 drift, flap, display_side;
    M(PX) = M(TOWER_SIDE) ? (FLIGHT_MAX_X - M(X)) / 16 : M(X) / 16;
    M(PY) = M(Y) / 16;
    M(CAM_Y) = flight_clamp(M(PY) + 48, 72, 504);
    /* Flight math uses 1/16px; GB Studio 4.3 engine positions use 1/32px. */
    SHIP->pos.x = (M(TOWER_SIDE) ? FLIGHT_MAX_X - M(X) : M(X)) * 2;
    SHIP->pos.y = M(Y) * 2;
    /* The gimbal responds on press. Flaps follow actual drift through
     * braking and reversal. Keep the Hard catch tilt check independent. */
    drift = M(TOWER_SIDE) ? -(INT16)M(VX) : (INT16)M(VX);
    /* Bounded integer buckets keep signed division out of the hot path. */
    flap = drift <= -6 ? -2 : drift <= -3 ? -1 : drift >= 6 ? 2 : drift >= 3 ? 1 : 0;
    display_side = M(TOWER_SIDE) ? -(INT16)M(SIDE_THRUST) : (INT16)M(SIDE_THRUST);
    /* Frame zero stays upright even while a new scene activates actors. */
    ship_frame = (UBYTE)(flap < 0 ? flap + 5 : flap);
    SHIP->frame = SHIP->frame_start + ship_frame;
    SHIP->anim_tick = 255;
    EXHAUST->pos.x = SHIP->pos.x;
    EXHAUST->pos.y = (M(Y) + 736) * 2;
    burning = M(THRUST) || display_side;
    EXHAUST->anim_tick = 255;
    if (M(OUTCOME) == 1 && M(MAIN_PAID)) {
        EXHAUST->frame = EXHAUST->frame_start + 12;
        flight_visible(EXHAUST);
    } else if (burning && M(PY) + 30 <= M(CAM_Y)) {
        EXHAUST->frame = EXHAUST->frame_start + burn_frame(display_side);
        flight_visible(EXHAUST);
    }
    else EXHAUST->flags |= ACTOR_FLAG_HIDDEN;

    /* floor(n/3) for n in [0,24]. */
    stage = (M(ARMS) * 86u) >> 8;
    FRONT->pos.x = (M(TOWER_SIDE) ? 69 : 43) * 32;
    FRONT->pos.y = ARM_PIVOT_Y * 32;
    REAR->pos.x = (M(TOWER_SIDE) ? 69 : 75) * 32;
    REAR->pos.y = ARM_PIVOT_Y * 32;

    /* The plume's first 8x16 pair can briefly share a scanline with the hull
     * and both arms during approach. The hull obscures the rear tip there;
     * omit that tip to keep the hardware allocation at ten objects. */
    /* The HUD covers the lowest 24px. CGB color-zero font pixels cannot
     * occlude objects, even with background priority. Keep the partial arm
     * tiles behind that panel until their complete 8x16 rows clear it. */
    if (M(PY) < 392) {
        FRONT->flags |= ACTOR_FLAG_HIDDEN;
        REAR->flags |= ACTOR_FLAG_HIDDEN;
    } else {
        flight_visible(FRONT);
        if (burning && M(PY) >= 425 && M(PY) <= 433)
            REAR->flags |= ACTOR_FLAG_HIDDEN;
        else
            flight_visible(REAR);
    }

    /* actors_render walks the active list; place the front arm ahead of the
     * hull once the tower comes into view, without churn every frame. */
    if (!M(LAYER_SET) && M(PY) >= 392) {
        deactivate_actor(FRONT);
        deactivate_actor(SHIP);
        deactivate_actor(REAR);
        flight_visible(FRONT);
        flight_visible(SHIP);
        flight_visible(REAR);
        M(LAYER_SET) = 1;
    }
    FRONT->frame = FRONT->frame_start + stage;
    REAR->frame = REAR->frame_start + stage;
    FRONT->anim_tick = REAR->anim_tick = 255;

    camera_settings = CAMERA_UNLOCKED;
    camera_x = 80 * 32;
    camera_y = M(CAM_Y) * 32;
    /* Rounded reserve / 18, exact on the 0..180 tank range. */
    M(FUEL_PERCENT) = ((M(FUEL) + 9u) * 57u) >> 10;
    M(SPEED) = flight_abs(M(VY)) * 60 / 16;
    M(DRIFT) = (INT16)M(VX) * 60 / 16;
    M(ALTITUDE) = M(PY) < SEAT_Y/16 ? SEAT_Y/16 - M(PY) : 0;
    /* Only the report consumes these values. Avoid three divisions per tick. */
    if (M(OUTCOME)) {
        M(ARM_PERCENT) = M(ARMS) * 100 / 24;
        M(SCORE_PERCENT) = M(SCORE) / 10;
        M(BEST_PERCENT) = (M(MODE) == 0 ? M(BEST_NORMAL) : M(BEST_HARD)) / 10;
    }
#ifndef STARSHIP_HOST_TEST
    if (M(OUTCOME) == 1) M(HUD_TICK) = 7; /* Final ALT and impact speed. */
    coastal_mist();
    starship_hud_update();
#endif
}

/* Keep the connection between the rails, hull and exhaust intact. The
 * suspension takes the load, rebounds, then returns to the latch datum.
 * All displacement is visual. Report telemetry remains frozen at contact. */
static UBYTE rough_contact(void) {
    return M(VY) > 5 || M(ABS_VX) > 3;
}

static void absorb_load(UBYTE age, UBYTE save) {
    static const signed char light[] = {0,0,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0};
    static const signed char heavy[] = {1,2,3,3,3,3,2,2,1,0,-1,-1,-1,0,0,1,1,0,0,0};
    static const signed char arrest[] = {2,4,5,5,5,4,3,2,0,-1,-2,-2,-1,0,1,2,2,1,0,0};
    INT16 load, ride;
    if (age >= 20) return;
    load = save ? arrest[age] : M(PERFECT) ? 0 :
           rough_contact() ? heavy[age] : light[age];
    ride = (ARM_PIVOT_Y + load) * 32;
    FRONT->pos.y = REAR->pos.y = SHIP->pos.y = ride;
    EXHAUST->pos.y = ride + 46 * 32;
    /* The camera settles below the loaded carriage as it decelerates.
     * Keep its center inside the scrollable area (maximum y=504). */
    camera_y = (M(CAM_Y) - (load >= 4 ? 2 : load >= 2 ? 1 : 0)) * 32;
}

/* A failed intercept continues for a third of a second. The two jaws
 * retract together while the hull carries its last velocity. A tower
 * strike kicks the hull away from the truss instead of passing through. */
static void miss_update(void) {
    UBYTE age = M(TIMER), t = age + 1;
    UBYTE stage;
    INT16 x, drop;
    EXHAUST->flags |= ACTOR_FLAG_HIDDEN;
    if (M(REASON) == 2 && !M(MODE) && M(ARMS) == 24 &&
        !(M(TEMP2) == 1 && !M(FUEL))) {
        absorb_load(age, 1);
    } else {
        stage = (M(ARMS) * 86u) >> 8;
        stage = stage > (t >> 1) ? stage - (t >> 1) : 0;
        FRONT->frame = FRONT->frame_start + stage;
        REAR->frame = REAR->frame_start + stage;
        x = M(X) + (INT16)M(VX) * t;
        drop = ((INT16)M(VY) * t) / 16 + ((t * t) >> 6);
        if (M(REASON) == 4) {
            /* Keep the obstructing rail and bell visibly in contact. */
            FRONT->frame = FRONT->frame_start + 8;
            REAR->frame = REAR->frame_start + 8;
            drop = 0;
            x = M(X);
        }
        if (M(REASON) == 1) {
            x = M(X) + t * 8;
            drop >>= 1;
        }
        x = flight_clamp(x, 0, FLIGHT_MAX_X);
        SHIP->pos.x = (M(TOWER_SIDE) ? FLIGHT_MAX_X - x : x) * 2;
        SHIP->pos.y = (M(PY) + drop) * 32;
    }
#ifndef STARSHIP_HOST_TEST
    coastal_mist();
#endif
    if (++M(TIMER) >= 20) M(PHASE) = 3;
}

/* Phase 10 is purely visual. The last paid impulse, not held input,
 * determines whether an engine is running when the arms lock. */
static void shutdown_update(void) {
    static const UBYTE cel[] = {12,13,13,14,15,16,0,17,17,18,19,16,16,0};
    UBYTE frame = cel[M(TIMER) / 3];
    absorb_load(M(TIMER), 0);
    if (M(MAIN_PAID) && frame) {
        EXHAUST->frame = EXHAUST->frame_start + frame;
        flight_visible(EXHAUST);
    } else EXHAUST->flags |= ACTOR_FLAG_HIDDEN;
#ifndef STARSHIP_HOST_TEST
    coastal_mist();
#endif
    if (++M(TIMER) >= 42) M(PHASE) = 3;
}

/* The close-up magnifies the hull, keeping the actual miss from catch
 * center in pixels. The screen is reflected only for the opposite tower. */
static INT16 catch_center(void) {
    INT16 x = (M(X) >> 4) + 36;
    return M(TOWER_SIDE) ? 160 - x : x;
}

static void settle_update(void) {
    /* Cels index skirt displacement 0,+1,+3,+2,-1,-2 about a fixed
     * pivot. Quiet locks barely move. Heavy catches swing twice. */
    static const UBYTE quiet[] = {0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0};
    static const UBYTE sway[] = {2,3,1,0,4,4,4,0,1,1,0,0,0,0,0,0};
    static const UBYTE heavy[] = {2,2,3,1,0,4,5,5,4,0,1,1,0,4,0,0};
    static const UBYTE pan[] = {8,7,6,5,4,3,2,2,1,1,0};
    UBYTE age, i, t, rough;
    INT16 x;
    actor_t *hull, *beam, *puff;
    age = M(TIMER);
#ifndef STARSHIP_HOST_TEST
    /* Resolve the last pose on a new press. A held burn never skips. */
    if (joy_pressed & J_A) age = M(TIMER) = 63;
#endif
    rough = rough_contact();
    hull = actors + 13;
    beam = actors + 14;
    if (!age) {
        /* Same activation order as the approach. The beam covers the
         * attachment points even when the ship is at a span edge. */
        deactivate_actor(beam);
        deactivate_actor(hull);
        flight_visible(beam);
        flight_visible(hull);
    }
    camera_y = (312 - (age < 40 ? pan[age >> 2] : 0)) * 32;
    hull->pos.x = (catch_center() - 16) * 32;
    hull->pos.y = (age < 4 ? 258 : age < 9 ? 259 : rough && age < 15 ? 261 : 260) * 32;
    i = age >> 2;
    hull->frame = hull->frame_start + (M(PERFECT) ? quiet[i] : rough ? heavy[i] : sway[i]);
    hull->anim_tick = 255;
    for (i = 0; i < 2; ++i) {
        puff = actors + 15 + i;
        t = age - (i ? 20 : 6);
        if (t >= 40) {
            puff->flags |= ACTOR_FLAG_HIDDEN;
            continue;
        }
        /* Vent jet expands quickly, then drifts along the coast. */
        x = (i ? 12 : 4) + (t < 8 ? t : 8 + ((t - 8) >> 2));
        if (M(TOWER_SIDE)) x = -x;
        puff->pos.x = (catch_center() - 12 + x) * 32;
        puff->pos.y = ((i ? 315 : 342) - (t >> 2)) * 32;
        puff->frame = puff->frame_start + (t >> 3);
        puff->anim_tick = 255;
        flight_visible(puff);
    }
    if (++M(TIMER) >= 64) M(PHASE) = 3;
}

/* Keep the celebration within the wide hull and front arm scanline budget. */
static UBYTE banana_scanlines[144];

static UBYTE banana_admit(INT16 y) {
    INT16 first, last, row;
    first = y;
    last = first + 16; /* Hardware objects are 8x16, even for 8px banana art. */
    if (first < 0) first = 0;
    if (last > 144) last = 144;
    for (row = first; row < last; ++row)
        if (banana_scanlines[row] >= 10) return 0;
    for (row = first; row < last; ++row) ++banana_scanlines[row];
    return 1;
}

static void banana_update(void) {
    UBYTE i;
    INT16 age, horizontal, x, y, center;
    actor_t *banana;
#ifndef STARSHIP_HOST_TEST
    static UWORD burst_start;
    /* The particle pass may span a VBlank on real hardware. Anchor age to
     * GBDK's hardware-frame clock, rather than stretching a two-second burst
     * when an engine update takes longer than one display frame. */
    if (joy_pressed & J_A) {
        for (i = 1; i != 13; ++i) actors[i].flags |= ACTOR_FLAG_HIDDEN;
        M(PHASE) = 3;
        return;
    }
    if (!M(TIMER)) burst_start = sys_time;
    M(TIMER) = (UWORD)(sys_time - burst_start);
#endif
    center = M(PX) + 4; /* Wide hull center minus half the particle width. */
    for (i = 0; i != 144; ++i)
        banana_scanlines[i] = (i >= 16 && i < 64 ? 2 : 0) +
                              (i >= 24 && i < 40 ? 6 : 0) +
                              (i >= 16 && i < 32 ? 2 : 0);
    for (i = 0; i != 12; ++i) {
        banana = actors + i + 1;
        age = M(TIMER) - (INT16)i * 3;
        if (age < 0) {
            banana->flags |= ACTOR_FLAG_HIDDEN;
            continue;
        }
        horizontal = (INT16)(3 + i % 4);
        if (!(i & 1)) horizontal = -horizontal;
        x = center + horizontal * age / 4;
        y = 27 - age * (10 + i % 3) / 4 + age * age / 18;
        if (x < 1 || x > 150 || y < 0 || y > 112 || !banana_admit(y)) {
            banana->flags |= ACTOR_FLAG_HIDDEN;
        } else {
            banana->pos.x = x * 32;
            banana->pos.y = y * 32;
            banana->frame = banana->frame_start + (M(TIMER) / 8 + i) % 4;
            banana->anim_tick = 255;
            flight_visible(banana);
        }
    }
#ifndef STARSHIP_HOST_TEST
    M(TIMER) = (UWORD)(sys_time - burst_start) + 1;
#else
    ++M(TIMER);
#endif
    if (M(TIMER) >= 120) {
        for (i = 1; i != 13; ++i) actors[i].flags |= ACTOR_FLAG_HIDDEN;
        M(PHASE) = 3;
    }
}

void starship_init(void) BANKED {
    UBYTE i;
    /* Scene initialization scripts own every gameplay variable. */
#ifndef STARSHIP_HOST_TEST
    flight_sound_init();
    camera_x = 80 * 32;
    camera_y = 72 * 32;
    /* PLAYER is the renderer's active-list tail sentinel. Keep the hidden
     * player pinned so scrolling cannot disable it and break the next scene's
     * actor activation chain (including the celebration particles). */
    PLAYER.flags &= ~ACTOR_FLAG_DISABLED;
    PLAYER.flags |= ACTOR_FLAG_HIDDEN | ACTOR_FLAG_PINNED;
    if (!(PLAYER.flags & ACTOR_FLAG_ACTIVE)) activate_actor(&PLAYER);
#endif
    camera_settings = CAMERA_UNLOCKED;
    camera_offset_x = camera_offset_y = 0;
    camera_deadzone_x = camera_deadzone_y = 0;
    player_moving = FALSE;
#ifndef STARSHIP_HOST_TEST
    if (M(ENTRY_PENDING)) {
        /* The no-fade match cut needs a valid hull on the first rendered
         * frame, before the editable initialization script finishes. Keep
         * the cinematic endpoint visible while scene data is installed. */
        for (i = 1; i < actors_len; ++i)
            if (actors + i != SHIP) actors[i].flags |= ACTOR_FLAG_HIDDEN;
        flight_visible(SHIP);
        SHIP->pos.x = (M(TOWER_SIDE) ? 32 : 112) * 32;
        SHIP->pos.y = 16 * 32;
        SHIP->frame = SHIP->frame_start;
        SHIP->anim_tick = 255;
        EXHAUST->flags |= ACTOR_FLAG_HIDDEN;
        camera_x = 80 * 32;
        camera_y = 72 * 32;
        /* Scene palette data changes without an animated fade. */
        fade_applypalettechange();
    }
#endif
}

void starship_update(void) BANKED {
    INT16 x, y, vx, vy, tilt, fuel, arms, clock, previous_y, dx, abs_vx, side;
    INT16 command, age;
    INT16 fraction, delta;
    UWORD impulse, cost, paid;
    UBYTE thrust, left, right, brake, manual, port, starboard, was_closed;
    player_moving = FALSE;
    #ifndef STARSHIP_HOST_TEST
    if (M(PHASE) != 2 && M(PHASE) != 8 && M(PHASE) != 11) {
        starship_hud_clear_indicator();
        if (M(PHASE) == 6) flight_sound_stop();
    }
    if (M(PANEL)) { panel_update(); return; }
    #endif
    #ifndef STARSHIP_HOST_TEST
    if ((M(PHASE)==8 || M(PHASE)==11) && (INT16)M(HUD_TICK)<0) deck_start();
    #endif
    if (M(PHASE) == 11) {
        /* Retry setup. Install the camera and HUD before live control. */
        if ((INT16)M(HUD_TICK) < 0) flight_render();
        return;
    }
    if (M(PHASE) == 12) { miss_update(); return; }
    if (M(PHASE) == 10) { shutdown_update(); return; }
    if (M(PHASE) == 9) { settle_update(); return; }
    if (M(PHASE) == 7) { banana_update(); return; }
    if (M(PHASE) == 8) {
        /* One continuous camera: finish the entry at the live descent speed,
         * with the same actors, instruments and position. No fuel is spent
         * before control transfers. Held launch buttons are consumed without
         * stopping the movie or freezing the ship at the handoff. */
        M(PREV_Y) = M(Y);
        M(Y) += 8;
        if (++M(TIMER) >= 48) {
            M(ENTRY_PENDING) = 0;
            M(PHASE) = 2;
        }
        flight_render();
        return;
    }
    if (M(PHASE) != 2) return;

#ifndef STARSHIP_HOST_TEST
    /* A frozen replay must not change engine stage or the last paid burn. */
    if (deck_replay) {
        if (joy_pressed & J_SELECT) {
            deck_frozen ^= 1;
            flight_sound_stop();
            starship_hud_update();
        }
        if (deck_frozen && !(joy_pressed & J_RIGHT)) return;
    }
#endif
    x = M(X); y = M(Y); vx = M(VX); vy = M(VY);
    tilt = M(TILT); fuel = M(FUEL); arms = M(ARMS);
    previous_y = y;
    clock = M(TICK) + 1;
    if (clock == 24) clock = 0;

    if (vy >= 12) M(ENGINE_STAGE) = 0;
    else if (M(ENGINE_STAGE) == 2 && vy >= 8) M(ENGINE_STAGE) = 1;
    else if (M(ENGINE_STAGE) == 1 && vy >= 10) M(ENGINE_STAGE) = 0;
    else if (M(ENGINE_STAGE) == 0 && y >= 6144 && vy <= 6) M(ENGINE_STAGE) = 1;
    else if (M(ENGINE_STAGE) == 1 && vy <= 3) M(ENGINE_STAGE) = 2;
    M(ENGINE_COUNT) = 3 - M(ENGINE_STAGE);
    M(MAIN_IMPULSE) = M(MAIN_PAID) = 0;
#ifndef STARSHIP_HOST_TEST
    {
        UBYTE keys;
        if (deck_replay) {
            keys=flight_log_next();
        }
        else {
            keys=frame_joy & (J_A|J_B|J_LEFT|J_RIGHT);
            if (M(INPUT_LATCH)) keys &= ~(J_A|J_B);
            flight_log_tick(keys);
        }
        brake=keys & J_A;manual=keys & J_B;
        port=keys & J_LEFT;starboard=keys & J_RIGHT;
        if (deck_mission==5 && y<424*16) brake=0;
        if (deck_mission==6 && M(ENGINE_COUNT)>2) M(ENGINE_COUNT)=2;
        if (deck_code==11001) brake=y>=426*16;
    }
#else
    brake=INPUT_A && !M(INPUT_LATCH);manual=INPUT_B;
    port=INPUT_LEFT;starboard=INPUT_RIGHT;
#endif
    /* A fresh ignition consumes propellant before producing thrust. */
    if (brake && !M(THRUST) && fuel) {
        flight_charge(6u * 256u);
        fuel = M(FUEL);
    }
    thrust = brake && fuel > 0;
    if (thrust) {
        /* Products are <=63000, safely bounded unsigned 16-bit arithmetic. */
        impulse = (21000u * M(ENGINE_COUNT)) / (600u + fuel);
        cost = 96u * M(ENGINE_COUNT);
        paid = flight_charge(cost);
        M(MAIN_PAID) = paid;
        M(MAIN_IMPULSE) = paid == cost ? impulse : impulse * paid / cost;
    }
    fuel = M(FUEL);
    side = 0;
    /* Steering commands a gimbaled burn. Neutral conserves momentum.
     * Opposing directions cancel. Empty tanks coast without powered braking. */
    left = M(TOWER_SIDE) ? (starboard && !port) : (port && !starboard);
    right = M(TOWER_SIDE) ? (port && !starboard) : (starboard && !port);
    command = left && (x > 0 || vx > 0) ? -1 :
              (right && (x < FLIGHT_MAX_X || vx < 0) ? 1 : 0);
    if (command && fuel > 0) {
        age = (INT16)M(SIDE_COMMAND) == command ? M(SIDE_CLOCK) : 0;
        side = command < 0 ? -1 : 1;
        /* The gimbal responds immediately, while the large hull builds
         * lateral momentum over 22 updates. Countersteer to cancel drift. */
        /* Fine control under power in the last 32 pixels. Keep the first
         * impulse immediate for small corrections. */
        /* A twelve-tick cycle supports 3 and 6 tick intervals. */
        if (age == 0 || age == 6 || ((age == 3 || age == 9) &&
                                     (!thrust || y < FINE_STEER_Y))) {
            paid = flight_charge(64);
            fraction = (INT16)M(SIDE_FRACTION) + side * (INT16)(paid * 4u);
            delta = fraction / 256;
            vx += delta;
            M(SIDE_FRACTION) = fraction - delta * 256;
            fuel = M(FUEL);
        }
        M(SIDE_COMMAND) = command;
        M(SIDE_CLOCK) = age == 11 ? 0 : age + 1;
        if (command == -1) { if (tilt > -2) --tilt; }
        else if (command == 1) { if (tilt < 2) ++tilt; }
        else if (tilt < 0) ++tilt;
        else if (tilt > 0) --tilt;
    } else {
        M(SIDE_CLOCK) = M(SIDE_COMMAND) = 0;
        if (tilt < 0) ++tilt;
        else if (tilt > 0) --tilt;
    }
    fraction = (INT16)M(VERTICAL_FRACTION) + 21 - M(MAIN_IMPULSE);
    delta = fraction / 256;
    vy += delta;
    fraction -= delta * 256;
    /* Saturate the whole Q256 velocity. Banking gravity at terminal speed
     * made braking distance depend on which frame the fraction wrapped.
     * Preserve inward impulses so the first burn still counts. */
    if (vy >= 16) {
        vy = 16;
        if (fraction > 0) fraction = 0;
    } else if (vy <= -8) {
        vy = -8;
        if (fraction < 0) fraction = 0;
    }
    M(VERTICAL_FRACTION) = fraction;
    vx = flight_clamp(vx, -8, 8);
    x += vx; y += vy;
    if (x < 0) { x = 0; if (vx < 0) vx = 0; }
    else if (x > FLIGHT_MAX_X) { x = FLIGHT_MAX_X; if (vx > 0) vx = 0; }
    if (y < 0) { y = 0; if (vy < 0) vy = 0; }
    else if (y > FLIGHT_MAX_Y) { y = FLIGHT_MAX_Y; if (vy > 0) vy = 0; }
    /* Grade the usable receiving span, rather than a single tip coordinate. */
    dx = x < CATCH_SPAN_LEFT ? CATCH_SPAN_LEFT - x :
         (x > CATCH_SPAN_RIGHT ? x - CATCH_SPAN_RIGHT : 0);
    abs_vx = flight_abs(vx);

    /* A tap starts a 32-update sweep. CATCH_LOCK is elapsed travel,
     * independent of the button after launch. Each jaw pose lasts four
     * updates and the 24-step meter tracks the same stroke. */
    was_closed = arms == 24;
    if ((manual || M(CATCH_LOCK)) && M(CATCH_LOCK) < STROKE_TICKS) {
        ++M(CATCH_LOCK);
        arms = (3u * M(CATCH_LOCK) + 1u) >> 2;
    }

    M(X) = x; M(Y) = y; M(VX) = vx; M(VY) = vy;
    M(TILT) = tilt; M(FUEL) = fuel; M(ARMS) = arms;
    M(TICK) = clock; M(PREV_Y) = previous_y; M(THRUST) = thrust;
    M(SIDE_THRUST) = side;
    M(DX) = dx; M(ABS_VX) = abs_vx; M(ABS_VY) = flight_abs(vy);

    /* Native flight owns this reset-on-attempt scratch slot. Remember
     * a sustained climb, even when gravity later turns it into a fast fall. */
    if (vy < -1) M(TEMP2) = 1;
    if (x < 752 && y > 6912) flight_fail(1);
    /* Closed jaws above the bells are empty. Only a descending bell
     * crossing a rail already shut on the previous update can strike it.
     * A closure on the crossing tick admits the hull. A ship entirely
     * outside the opening misses the gate instead of hitting empty air. */
    else if (arms == 24 && previous_y + BELL_OFFSET < RAIL_Y &&
             y + BELL_OFFSET >= RAIL_Y && flight_abs(x - CATCH_CENTER) <= RAIL_OVERLAP &&
             was_closed) flight_fail(4);
    /* While the cylinder runs between the rails, the pilot still owns
     * steering and throttle. A sideways exit clips the nearest jaw. */
    else if (arms == 24 && y + BELL_OFFSET >= RAIL_Y && dx &&
             flight_abs(x - CATCH_CENTER) <= RAIL_OVERLAP) flight_fail(3);
    /* Only the upper support lugs carry the load. Evaluate the actual
     * landing speed, lateral drift and tilt on this crossing. */
    else if (previous_y + LUG_OFFSET < RAIL_Y && y + LUG_OFFSET >= RAIL_Y && vy > 0) {
        if (dx || (M(MODE) && flight_abs(tilt)>1)) flight_fail(3);
        else if (vy > (M(MODE) ? HARD_MAX_VY : NORMAL_MAX_VY) || abs_vx > SIDE_LIMIT) flight_fail(2);
        else if (arms < 24) flight_fail(5);
        else flight_secure();
    }

    flight_render();
#ifndef STARSHIP_HOST_TEST
    if (M(PHASE) == 2 && !deck_frozen) flight_sound_update();
    else flight_sound_stop();
#endif
}
