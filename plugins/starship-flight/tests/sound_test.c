/* Verify register writes and voice ownership. The emulator tests sound output. */
#include <assert.h>
#include "starship_test_host.h"
static UBYTE NR10_REG, NR11_REG, NR12_REG, NR13_REG, NR14_REG;
static UBYTE NR21_REG, NR22_REG, NR23_REG, NR24_REG;
static UBYTE NR30_REG, NR31_REG, NR32_REG, NR33_REG, NR34_REG, AUD3WAVE[16];
static UBYTE NR42_REG, NR43_REG, NR44_REG, NR51_REG = 0xff;

#include "../engine/src/states/starship_sound.c"

int main(void) {
    M(ALTITUDE) = 424;
    flight_sound_init();
    flight_sound_update();
    M(SIDE_THRUST) = M(SIDE_COMMAND) = -1;
    flight_sound_update();
    assert(NR51_REG == 0xfe && NR42_REG && NR12_REG);
    assert(NR30_REG && NR32_REG && NR34_REG && AUD3WAVE[2]);
    UBYTE left_pitch = NR13_REG;
    assert(NR22_REG == 0x10 && NR42_REG == 0x20);

    M(TOWER_SIDE) = 1;
    flight_sound_init();
    flight_sound_update();
    assert(NR51_REG == 0xef && NR13_REG != left_pitch);
    M(SIDE_THRUST) = M(SIDE_COMMAND) = 0;
    flight_sound_update();
    assert(NR51_REG == 0xff && !NR12_REG);

    M(THRUST) = 1;
    M(SIDE_COMMAND) = 1;
    M(ENGINE_COUNT) = 3;
    flight_sound_update();
    assert(NR12_REG && NR22_REG && NR42_REG == 0x80);
    UBYTE full = NR22_REG;
    assert(NR24_REG == 0x83 && NR43_REG == 0x43);
    NR24_REG = NR44_REG = 0;
    flight_sound_update();
    assert(!NR24_REG && !NR44_REG);  /* No repeated ignition on hold. */
    for (int i = 2; i > 0; --i) {
        M(ENGINE_COUNT) = i;
        flight_sound_update();
        assert(NR22_REG < full && NR22_REG && NR24_REG && NR44_REG);
        assert(NR24_REG == (i == 2 ? 0x84 : 0x85));
        assert(NR43_REG == (i == 2 ? 0x53 : 0x45));
        full = NR22_REG;
    }
    for (int i = 1; i <= 3; ++i) {
        M(ENGINE_COUNT) = i;
        for (int tick = 0; tick < 24; ++tick) {
            M(TICK) = tick;
            flight_sound_update();
            assert(!(NR43_REG & 8));  /* Always use long-mode noise. */
        }
    }
    M(THRUST) = M(SIDE_COMMAND) = 0;
    flight_sound_update();
    assert(!NR22_REG && NR42_REG == 0x41);
    flight_sound_stop();
    assert(!NR12_REG && !NR22_REG && !NR30_REG && !NR42_REG && NR51_REG == 0xff);
    NR12_REG = 0x82;
    flight_sound_init();
    assert(NR12_REG == 0x82);  /* Leave the scripted latch alone. */
    M(ALTITUDE) = 96;
    M(ARMS) = 1;
    NR34_REG = 0;
    flight_sound_update();
    assert(NR12_REG == 0x31 && !NR34_REG);
    flight_sound_stop();
    flight_sound_update();
    assert(!NR12_REG);  /* Resuming does not close the arms again. */
    M(FUEL) = 170;
    M(VY) = 16;
    M(ALTITUDE) = 53;
    flight_sound_update();
    assert(!NR12_REG);
    M(ALTITUDE) = 52;
    flight_sound_update();
    assert(NR12_REG == 0x62 && NR13_REG == 0x4a);
    M(SIDE_COMMAND) = 1;
    flight_sound_update();
    assert(NR51_REG == 0xff && NR12_REG == 0x62);
    M(SIDE_COMMAND) = 0;
    flight_sound_update();
    assert(NR12_REG == 0x62); /* Steering release cannot cut the warning. */
    NR12_REG = 0;
    for (int i=0;i<7;++i) flight_sound_update();
    assert(!NR12_REG);  /* One ignition cue per approach. */
    M(THRUST) = 1;
    M(ENGINE_COUNT) = 3;
    flight_sound_update();
    M(ENGINE_COUNT) = 2;
    flight_sound_update();
    assert(NR12_REG == 0x41 && NR13_REG == 0xd0);
    M(ARMS) = 11;
    flight_sound_update();
    M(ARMS) = 12;
    flight_sound_update();
    assert(NR12_REG == 0x31 && NR13_REG == 0x14);
    NR12_REG = 0;
    flight_sound_update();
    assert(!NR12_REG);
    M(SIDE_COMMAND) = 1; /* Guidance takes priority over the gimbal. */
    M(VY) = 3;
    flight_sound_update();
    assert(NR51_REG == 0xff && NR12_REG == 0x52 && NR13_REG == 0x42);
    M(SIDE_COMMAND) = 0;
    flight_sound_update();
    assert(NR12_REG == 0x52);
    NR12_REG = 0;
    flight_sound_update();
    assert(!NR12_REG);
    return 0;
}
