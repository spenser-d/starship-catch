#pragma bank 255

/* Dedicated frame-rate flight scene. Native GB Studio scripts still own the
 * menus, introduction, initialization, pause, results and celebrations. */
#ifdef STARSHIP_HOST_TEST
#include "starship_test_host.h"
#else
#include "states/starship.h"
#include "states/starship_hud.h"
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

/* Assumed Ship landing model:150t dry +0.25t per fuel unit,250tf/engine.
 * Q256 flow and impulse stay coupled at every update, including the final
 * partial burn. The display deliberately keeps its authored10% game scale. */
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
    penalty = M(DX) - 32;
    if (penalty < 0) penalty = 0;
    M(ALIGN_SCORE) = flight_clamp(400 - penalty * 6, 0, 400);
    penalty = 0;
    if (M(ABS_VX) > 1) penalty += (M(ABS_VX) - 1) * 50;
    if (M(VY) > SOFT_VY) penalty += (M(VY) - SOFT_VY) * 40;
    M(SOFT_SCORE) = flight_clamp(400 - penalty, 0, 400);
    M(FUEL_SCORE) = M(FUEL) >= 36 ? 200 : M(FUEL) * 50 / 9;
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
    M(Y) = 7424;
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
    if (actors_len < 21) return;
    /* Separate 8x16 rows below the moving jaws. Each can share its
     * scanlines with the hull and exhaust without dropping objects. */
    for (i = 0; i < 2; ++i) {
        wisp = actors + 19 + i;
        y = i ? 516 : 496;
        if (y > M(CAM_Y) + 32) {
            wisp->flags |= ACTOR_FLAG_HIDDEN;
            continue;
        }
        drift = (UBYTE)(sys_time + (i ? 48 : 0));
        if (drift > 127) drift = 255 - drift;
        x = i ? 128 - (drift >> 2) : 4 + (drift >> 1);
        wisp->pos.x = (M(TOWER_SIDE) ? 128 - x : x) * 32;
        wisp->pos.y = y * 32;
        wisp->anim_tick = 255;
        flight_visible(wisp);
    }
}
#endif

static void flight_render(void) {
    UBYTE stage, ship_frame;
    INT16 display_tilt, display_side;
    M(PX) = M(TOWER_SIDE) ? (FLIGHT_MAX_X - M(X)) / 16 : M(X) / 16;
    M(PY) = M(Y) / 16;
    M(CAM_Y) = flight_clamp(M(PY) + 48, 72, 504);
    /* Flight math uses 1/16px; GB Studio 4.3 engine positions use 1/32px. */
    SHIP->pos.x = (M(TOWER_SIDE) ? FLIGHT_MAX_X - M(X) : M(X)) * 2;
    SHIP->pos.y = M(Y) * 2;
    display_tilt = M(TOWER_SIDE) ? -(INT16)M(TILT) : (INT16)M(TILT);
    display_side = M(TOWER_SIDE) ? -(INT16)M(SIDE_THRUST) : (INT16)M(SIDE_THRUST);
    ship_frame = (UBYTE)(display_tilt + 2);
    /* Base poses0..4; left/right exhaust long5/10 and short15/20.
     * Gas exits opposite the acceleration, including counter-thrust braking. */
    if (display_side)
        ship_frame += (display_side > 0 ? 5 : 10) + ((M(TICK) & 2) ? 10 : 0);
    SHIP->frame = SHIP->frame_start + ship_frame;
    SHIP->anim_tick = 255;
    EXHAUST->pos.x = SHIP->pos.x;
    EXHAUST->pos.y = (M(Y) + 736) * 2;
    EXHAUST->frame = EXHAUST->frame_start + (UBYTE)((3 - M(ENGINE_COUNT)) * 4 + M(TICK) / 6);
    EXHAUST->anim_tick = 255;
    if (M(THRUST) && M(PY) + 30 <= M(CAM_Y)) flight_visible(EXHAUST);
    else EXHAUST->flags |= ACTOR_FLAG_HIDDEN;

    stage = M(ARMS) / 3;
    FRONT->pos.x = (M(TOWER_SIDE) ? 69 : 43) * 32;
    FRONT->pos.y = 464 * 32;
    REAR->pos.x = (M(TOWER_SIDE) ? 69 : 75) * 32;
    REAR->pos.y = 464 * 32;

    /* The plume's first 8x16 pair can briefly share a scanline with the hull
     * and both arms during approach. The hull obscures the rear tip there;
     * omit that tip to keep the hardware allocation at ten objects. */
    /* The HUD covers the lowest24px. CGB color-zero font pixels cannot
     * occlude objects, even with background priority. Keep the partial arm
     * tiles behind that panel until their complete8x16rows clear it. */
    if (M(PY) < 392) {
        FRONT->flags |= ACTOR_FLAG_HIDDEN;
        REAR->flags |= ACTOR_FLAG_HIDDEN;
    } else {
        flight_visible(FRONT);
        if (M(THRUST) && M(PY) >= 425 && M(PY) <= 433)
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
    M(FUEL_PERCENT) = (M(FUEL) + 9) / 18;
    M(SPEED) = flight_abs(M(VY)) * 60 / 16;
    M(DRIFT) = (INT16)M(VX) * 60 / 16;
    M(ALTITUDE) = M(PY) < 464 ? 464 - M(PY) : 0;
    M(ARM_PERCENT) = M(ARMS) * 100 / 24;
    M(SCORE_PERCENT) = M(SCORE) / 10;
    M(BEST_PERCENT) = (M(MODE) == 0 ? M(BEST_NORMAL) : M(BEST_HARD)) / 10;
#ifndef STARSHIP_HOST_TEST
    coastal_mist();
    starship_hud_update();
#endif
}

/* The close-up magnifies the hull, keeping the actual miss from catch
 * center in pixels. The screen is reflected only for the opposite tower. */
static INT16 catch_center(void) {
    INT16 x = (M(X) >> 4) + 36;
    return M(TOWER_SIDE) ? 160 - x : x;
}

static void settle_update(void) {
    static const UBYTE sway[] = {2,2,3,1,0,4,5,5,4,0,1,1,0,4,0,0};
    static const UBYTE pan[] = {8,7,6,5,4,3,2,2,1,1,0};
    UBYTE age, i, t;
    INT16 x;
    actor_t *hull, *beam, *puff;
    age = M(TIMER);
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
    hull->pos.y = (age < 4 ? 258 : age < 9 ? 259 : age < 15 ? 261 : 260) * 32;
    hull->frame = hull->frame_start + sway[age >> 3];
    hull->anim_tick = 255;
    for (i = 0; i < 2; ++i) {
        puff = actors + 15 + i;
        t = age - (i ? 22 : 0);
        if (t >= 50) {
            puff->flags |= ACTOR_FLAG_HIDDEN;
            continue;
        }
        x = (i ? 12 : 4) + (t >> 1);
        if (M(TOWER_SIDE)) x = -x;
        puff->pos.x = (catch_center() - 12 + x) * 32;
        puff->pos.y = ((i ? 315 : 342) - (t >> 2)) * 32;
        puff->frame = puff->frame_start + t / 10;
        puff->anim_tick = 255;
        flight_visible(puff);
    }
    if (++M(TIMER) >= 120) M(PHASE) = 3;
}

/* The secured scene keeps its ship and foreground arm as objects so capture
 * can occur anywhere along the span. Admit particles within the remaining
 * ten-object scanline budget, rather than flickering through the hull/UI. */
static UBYTE banana_scanlines[144];

static UBYTE banana_admit(INT16 y) {
    INT16 first, last, row;
    first = y - 240;
    last = first + 16; /* Hardware objects are8x16, even for8px banana art. */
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
    if (!M(TIMER)) burst_start = sys_time;
    M(TIMER) = (UWORD)(sys_time - burst_start);
#endif
    center = catch_center();
    /* At rest the hull uses 22 objects and the beam uses six. The 12
     * remaining slots can be used where their 16 rows still have room. */
    for (i = 0; i != 144; ++i)
        banana_scanlines[i] = (i >= 20 && i < 116 ? 4 : 0) +
                             (i >= 43 && i < 59 ? 6 : 0);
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
        y = 267 - age * (10 + i % 3) / 4 + age * age / 18;
        if (x < 1 || x > 150 || y < 240 || y > 352 || !banana_admit(y)) {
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
        SHIP->frame = SHIP->frame_start + 2;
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
    INT16 lookahead, projected, path_error, target, command, age;
    INT16 fraction, delta;
    UWORD impulse, cost, paid;
    UBYTE thrust, left, right;
    player_moving = FALSE;
    #ifndef STARSHIP_HOST_TEST
    if (M(PHASE) != 2 && M(PHASE) != 8) {
        starship_hud_clear_indicator();
        if (M(PHASE) == 6) flight_sound_stop();
    }
    #endif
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
    thrust = INPUT_A && !M(INPUT_LATCH) && fuel > 0;
    if (thrust) {
        /* Products are <=63000, safely bounded unsigned16-bit arithmetic. */
        impulse = (21000u * M(ENGINE_COUNT)) / (600u + fuel);
        cost = 96u * M(ENGINE_COUNT);
        paid = flight_charge(cost);
        M(MAIN_PAID) = paid;
        M(MAIN_IMPULSE) = impulse * paid / cost;
    }
    fuel = M(FUEL);
    side = 0;
    /* Side jets respond independently; neutral uses a fueled counter-burst.
     * Opposing directions cancel. Empty tanks coast without powered braking. */
    left = M(TOWER_SIDE) ? (INPUT_RIGHT && !INPUT_LEFT) : (INPUT_LEFT && !INPUT_RIGHT);
    right = M(TOWER_SIDE) ? (INPUT_LEFT && !INPUT_RIGHT) : (INPUT_RIGHT && !INPUT_LEFT);
    command = left && (x > 0 || vx > 0) ? -1 :
              (right && (x < FLIGHT_MAX_X || vx < 0) ? 1 : 0);
    if (!left && !right && vx) command = vx < 0 ? 2 : -2;
    if (command && fuel > 0) {
        age = (INT16)M(SIDE_COMMAND) == command ? M(SIDE_CLOCK) : 0;
        side = command < 0 ? -1 : 1;
        /* Visible jets respond immediately, while the large hull builds
         * lateral momentum over22updates. Brake burns stop it over15updates. */
        if ((age % (flight_abs(command) == 2 ? 2 : 3)) == 0) {
            paid = flight_charge(64);
            fraction = (INT16)M(SIDE_FRACTION) + side * (INT16)(paid * 4u);
            delta = fraction / 256;
            vx += delta;
            M(SIDE_FRACTION) = fraction - delta * 256;
            fuel = M(FUEL);
        }
        M(SIDE_COMMAND) = command;
        M(SIDE_CLOCK) = (age + 1) % 12;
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
    M(VERTICAL_FRACTION) = fraction - delta * 256;
    vx = flight_clamp(vx, -8, 8);
    vy = flight_clamp(vy, -8, 16);
    x += vx; y += vy;
    if (x < 0) { x = 0; if (vx < 0) vx = 0; }
    else if (x > FLIGHT_MAX_X) { x = FLIGHT_MAX_X; if (vx > 0) vx = 0; }
    if (y < 0) { y = 0; if (vy < 0) vy = 0; }
    else if (y > FLIGHT_MAX_Y) { y = FLIGHT_MAX_Y; if (vy > 0) vy = 0; }
    /* Grade the usable receiving span, rather than a single tip coordinate. */
    dx = x < CATCH_SPAN_LEFT ? CATCH_SPAN_LEFT - x :
         (x > CATCH_SPAN_RIGHT ? x - CATCH_SPAN_RIGHT : 0);
    abs_vx = flight_abs(vx);

    if (M(MODE) == 0 || !INPUT_B) {
        /* Acquire the descending glide path well above the tower, including
         * sideways travel toward the receiving span. Closure follows approach
         * height, so braking doesn't make the arms race shut or reset. */
        lookahead = flight_clamp((7424 - y) / (vy > 4 ? vy : 4), 1, 96);
        projected = x + vx * lookahead;
        path_error = projected < CATCH_SPAN_LEFT ? CATCH_SPAN_LEFT - projected :
            (projected > CATCH_SPAN_RIGHT ? projected - CATCH_SPAN_RIGHT : 0);
        if (vy > 0 && y >= 5888 && path_error <= 96) M(CATCH_LOCK) = 1;
        if (y < 5632 || path_error > 160 || vy < -2) M(CATCH_LOCK) = 0;
        target = M(CATCH_LOCK) ? flight_clamp((y - 5888) / 64 + 1, 1, 24) : 0;
        if (arms < target) ++arms;
        else if (arms > target) --arms;
    } else if (INPUT_B) { if (arms < 24) ++arms; }
    else if (arms > 0) --arms;

    M(X) = x; M(Y) = y; M(VX) = vx; M(VY) = vy;
    M(TILT) = tilt; M(FUEL) = fuel; M(ARMS) = arms;
    M(TICK) = clock; M(PREV_Y) = previous_y; M(THRUST) = thrust;
    M(SIDE_THRUST) = side;
    M(DX) = dx; M(ABS_VX) = abs_vx; M(ABS_VY) = flight_abs(vy);

    if (x < 752 && y > 6912) flight_fail(1);
    else if (M(MODE) != 0 && INPUT_B && arms >= 20 && y >= 6912 && y < 7360 && dx <= 128) flight_fail(4);
    else if (previous_y < 7424 && y >= 7424 && vy > 0) {
        if (dx > 96 || (M(MODE) != 0 && flight_abs(tilt) > 1)) flight_fail(3);
        /* Normal grades an aligned rough catch through the softness score.
         * Hard retains the physical impact limits and manual arm timing. */
        else if (M(MODE) != 0 && (vy > HARD_MAX_VY || abs_vx > 6)) flight_fail(2);
        else if (arms < 24) flight_fail(5);
        else flight_secure();
    }

    flight_render();
#ifndef STARSHIP_HOST_TEST
    if (M(PHASE) == 2) flight_sound_update();
    else flight_sound_stop();
#endif
}
