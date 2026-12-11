#pragma bank 255

/* Real-time flight owns pulse 1 (jets and arm relay), pulse 2 (combustion),
 * wave (coasting music) and noise (exhaust). Scripted cues play outside flight. */
#ifndef STARSHIP_HOST_TEST
#include "states/starship_sound.h"
#include "vm.h"
#include "data/game_globals.h"
#endif

#define M(NAME) script_memory[VAR_##NAME]
#define CENTER 0xff
#define PAN_LEFT 0xfe
#define PAN_RIGHT 0xef

static UBYTE active, engines, jet_clock, previous_arms;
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

/* Do not retrigger a sustained burn every frame. Vary the divisor of the
 * noise and bend the bass a few Hz without resetting either oscillator. */
static void main_burn(UBYTE count, UBYTE tick) {
    /* Leave room for the two-step stage offset. Carrying into NR43 bit 3
     * changes noise width mid-burn and can silence the shift register. */
    static const UBYTE colors[] = {0x63,0x65,0x54,0x62,0x64,0x55,0x65,0x63};
    static const UBYTE wobble[] = {0,17,9,25,5,14,2,20};
    UBYTE i = tick & 7;
    if (count != engines) {
        NR21_REG = 0x40;
        NR22_REG = (2 + count) << 4;
        NR23_REG = 0x28 + count * 28;
        NR24_REG = 0x82;
        noise((3 + count * 2) << 4, engines ? 0x64 : 0x44);
    } else {
        NR23_REG = 0x28 + count * 28 + wobble[i];
        NR43_REG = colors[i] + (3 - count);
    }
}

static void jet(INT16 command, UBYTE burning, UBYTE attack) {
    UBYTE left = (command < 0) != (M(TOWER_SIDE) != 0);
    UBYTE braking = command == 2 || command == -2;
    /* Distinct pitches survive mono playback. Center the hiss and pan the
     * brief falling whistle toward the applied acceleration. */
    NR51_REG = left ? PAN_LEFT : PAN_RIGHT;
    NR10_REG = 0x2e;
    NR11_REG = 0;
    NR12_REG = braking ? 0x31 : (attack ? 0x62 : 0x41);
    NR13_REG = left ? 0x90 : 0xe0;
    NR14_REG = 0x86;
    if (!burning) noise(braking ? 0x31 : (attack ? 0x61 : 0x42), left ? 0x45 : 0x42);
}

void flight_sound_stop(void) BANKED {
    if (!active) return;
    NR12_REG = NR22_REG = NR30_REG = NR42_REG = 0;
    NR51_REG = CENTER;
    active = engines = jet_clock = 0;
    previous_command = 0;
}

void flight_sound_init(void) BANKED {
    flight_sound_stop();
    beat = beat_tick = previous_arms = 0;
}

void flight_sound_update(void) BANKED {
    UBYTE count = M(THRUST) ? M(ENGINE_COUNT) : 0;
    INT16 command = M(SIDE_COMMAND);
    coast(count);
    active = 1;
    if (count) {
        main_burn(count, M(TICK));
    } else if (engines) {
        /* A short downward puff when the valves close. */
        NR22_REG = 0;
        noise(0x61, 0x65);
    }
    engines = count;

    if (command) {
        if (command != previous_command || !jet_clock) {
            jet(command, count, command != previous_command);
            jet_clock = M(TICK) < 12 ? 11 : 15;
        }
        --jet_clock;
    } else if (previous_command) {
        NR12_REG = 0;
        NR51_REG = CENTER;
    }
    previous_command = command;

    if (!previous_arms && M(ARMS) && !command) {
        NR10_REG = 0;
        NR11_REG = 0x80;
        NR12_REG = 0x51;
        NR13_REG = 0x59;
        NR14_REG = 0x87;
    }
    previous_arms = M(ARMS);
}
