#pragma bank 255

/* Real-time flight owns pulse 1 (gimbal, guidance and arm relay), pulse 2 (combustion),
 * wave (coasting music) and noise (exhaust). Scripted cues play outside flight. */
#ifndef STARSHIP_HOST_TEST
#include "states/starship_sound.h"
#include "vm.h"
#include "data/game_globals.h"
#endif

#define M(NAME) script_memory[VAR_##NAME]
#include "states/starship_guidance.h"
#define CENTER 0xff
#define PAN_LEFT 0xfe
#define PAN_RIGHT 0xef

static UBYTE active, engines, previous_arms, burn_called, easing, cue_hold;
static INT16 previous_command;
static UBYTE beat, beat_tick;

/* A 32-sample pluck. The low D returns between melody notes so one
 * wavetable voice can suggest both the bass and the answering phrase. */
static const UBYTE pluck[] = {
    0x68,0xac,0xdb,0xa9,0x98,0x87,0x89,0x87,
    0x65,0x43,0x21,0x01,0x23,0x44,0x55,0x56
};
enum {
    D3=1602, G3=1714, A3=1750, B3=1783, Cs4=1812, D4=1825,
    E4=1849, Fs4=1871, G4=1881, A4=1899, B4=1915, Cs5=1930, D5=1936
};
static const UWORD descent[] = {
    D3,0,A3,D4, 0,Fs4,0,A4,   D3,0,Fs4,0, E4,0,D4,0,
    B3,0,Fs4,0, A4,0,B4,0,    B3,0,Fs4,A4, 0,Fs4,0,D4,
    G3,0,D4,G4, 0,B4,0,D5,    G3,0,B4,0, A4,0,G4,0,
    A3,0,E4,0, Fs4,0,E4,0,    A3,0,Cs4,E4, 0,A4,0,Cs5
};

static void coast(UBYTE burning) {
    UWORD note;
    UBYTE i;
    if (!active) {
        NR30_REG = 0;
        for (i = 0; i < 16; ++i) AUD3WAVE[i] = pluck[i];
        NR30_REG = 0x80;
    }
    if (!beat_tick) {
        note = descent[beat];
        beat = (beat + 1) & 63;
        if (note && !burning && M(ALTITUDE) > 96) {
            NR31_REG = 216;
            NR32_REG = 0x40;
            NR33_REG = note;
            NR34_REG = 0xc0 | (note >> 8);
        }
    } else if (beat_tick == 3) NR32_REG = 0x60;
    if (++beat_tick == 6) beat_tick = 0;
}

static void noise(UBYTE envelope, UBYTE color) {
    NR42_REG = envelope;
    NR43_REG = color;
    NR44_REG = 0x80;
}

/* Separate drive signatures for trim, one, two and three main engines.
 * The low byte never overflows during the small pressure modulation.
 * Bit 3 in the noise register stays clear to avoid changing LFSR width. */
static void main_burn(UBYTE drive, UBYTE tick) {
    static const UBYTE pitch[] = {0x80,0x08,0x28,0x10};
    static const UBYTE octave[] = {0x82,0x85,0x84,0x83};
    static const UBYTE level[] = {0x10,0x20,0x30,0x40};
    static const UBYTE exhaust[] = {0x20,0x40,0x60,0x80};
    static const UBYTE texture[] = {0x64,0x45,0x53,0x62};
    static const UBYTE wobble[] = {0,6,3,12,5,9,2,7};
    UBYTE i = tick & 7;
    if (drive != engines) {
        NR21_REG = drive == 3 ? 0x80 : drive ? 0x40 : 0;
        NR22_REG = level[drive];
        NR23_REG = pitch[drive];
        NR24_REG = octave[drive];
        noise(exhaust[drive], drive == 3 ? 0x43 : texture[drive]);
        if (drive && engines > drive && engines <= 3 && !M(SIDE_COMMAND) && !cue_hold) {
            NR51_REG = CENTER;
            NR10_REG = 0x1a;
            NR11_REG = 0;
            NR12_REG = 0x41;
            NR13_REG = 0xd0;
            NR14_REG = 0x85;
        }
    } else {
        NR23_REG = pitch[drive] + wobble[i];
        NR43_REG = texture[drive] + (i & 1);
    }
}

/* A short, panned actuator sound at each change of direction. The
 * center engine carries the sustained steering sound on pulse 2. */
static void gimbal(INT16 command) {
    UBYTE left = (command < 0) != (M(TOWER_SIDE) != 0);
    NR51_REG = left ? PAN_LEFT : PAN_RIGHT;
    NR10_REG = 0x1b;
    NR11_REG = 0x40;
    NR12_REG = (command == 2 || command == -2) ? 0x31 : 0x51;
    NR13_REG = left ? 0x58 : 0x98;
    NR14_REG = 0x85;
}

static void relay(UBYTE ignition) {
    NR51_REG = CENTER;
    NR10_REG = 0;
    NR11_REG = ignition ? 0x40 : 0x80;
    NR12_REG = ignition ? 0x62 : 0x31;
    NR13_REG = ignition ? 0x4a : 0x14;
    NR14_REG = 0x87;
}

void flight_sound_stop(void) BANKED {
    if (!active) return;
    NR12_REG = NR22_REG = NR30_REG = NR42_REG = 0;
    NR51_REG = CENTER;
    active = cue_hold = 0;
    engines = 4;
    previous_command = 0;
}

void flight_sound_init(void) BANKED {
    flight_sound_stop();
    beat = beat_tick = previous_arms = burn_called = easing = cue_hold = 0;
    engines = 4;
}

void flight_sound_update(void) BANKED {
    /* 4 is silent. Trim has a quieter channel pair than one main engine. */
    UBYTE drive = M(THRUST) ? M(ENGINE_COUNT) : M(SIDE_THRUST) ? 0 : 4;
    INT16 command = M(SIDE_COMMAND);
    UBYTE shifting = drive != engines;
    UBYTE ease = flight_ease();
    UBYTE warning = !burn_called && !M(THRUST) && flight_card() == 1;
    coast(drive != 4);
    active = 1;
    if (cue_hold) --cue_hold;
    if (drive != 4) {
        main_burn(drive, M(TICK));
    } else if (engines != 4) {
        NR22_REG = 0;
        noise(engines ? 0x41 : 0x21, 0x65);
    }
    engines = drive;

    /* Guidance owns pulse 1 during its attack. Releasing the D-pad must
     * not mute the warning or swallow a simultaneous release cue. */
    if (M(ALTITUDE) > PANEL_ALT) burn_called = 0;
    else if (M(THRUST) || warning) burn_called = 1;
    if (ease && !easing) {
        NR51_REG = CENTER;
        NR10_REG = 0x2c;
        NR11_REG = 0x80;
        NR12_REG = 0x52;
        NR13_REG = 0x42;
        NR14_REG = 0x87;
        cue_hold = 7;
    } else if (warning) {
        relay(1);
        cue_hold = 7;
    } else if (!cue_hold) {
        if (command && command != previous_command) gimbal(command);
        else if (!command && previous_command) {
            NR12_REG = 0;
            NR51_REG = CENTER;
        } else if (!command && !shifting &&
                   ((previous_arms < 12 && M(ARMS) >= 12) ||
                    (!previous_arms && M(ARMS)))) relay(0);
    }
    easing = ease;
    previous_command = command;
    previous_arms = M(ARMS);
}
