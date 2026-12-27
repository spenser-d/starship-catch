/* Host test from project root:
 * cc -std=c99 -Iplugins/starship-flight/engine/include tools/check_flight_log.c -o /tmp/check-log && /tmp/check-log
 */
#include <assert.h>
#include <stdio.h>
#define FLIGHT_LOG_TEST
#include "../plugins/starship-flight/engine/src/states/flight_log.c"

static void save(UBYTE tag) {
    flight_log_begin(tag & 1, !(tag & 1), tag, 10000 + tag);
    for (int i = 0; i < 607; ++i) flight_log_tick(i < 540 ? 0 : tag);
    flight_log_commit(1000 - tag, tag, tag + 1);
}

static void replay(UBYTE tag) {
    assert(flight_log.mission == tag && flight_log.code == 10000 + tag);
    assert(flight_log.side == !(tag & 1) && flight_log.mode == (tag & 1));
    assert(flight_log.ticks == 607);
    flight_log_rewind();
    for (int i = 0; i < 607; ++i) assert(flight_log_next() == (i < 540 ? 0 : tag));
    assert(!flight_log_next());
}

int main(void) {
    for (int fill = 0; fill <= 255; fill += 255) {
        memset(simulated_ram, fill, sizeof(simulated_ram));
        flight_log_load();
        assert(!flight_log.ticks && !flight_log.catches && flight_log.unlocked == 1);
    }
    save(1);
    flight_log_load();
    replay(1);
    flight_log_begin(1, 0, 0, 1234);
    for (int i = 0; i < 800; ++i) flight_log_tick(i);
    flight_log_load(); /* interrupted before commit */
    replay(1);
    save(2);
    flight_log_load();
    replay(2);
    assert(flight_log.best[0] == 998 && flight_log.best[1] == 999);
    assert(flight_log.catches == 2 && flight_log.streak == 2 && flight_log.unlocked == 3);
    assert(flight_log.mission_best[0] == 999 && flight_log.mission_best[1] == 998);

    /* Flip a bit in each meaningful byte of the latest committed page. */
    UBYTE *page = simulated_ram + active * 4096;
    size_t used = sizeof(header_t) + PAGE(active)->length;
    for (size_t i = 0; i < used; ++i) {
        if (i >= offsetof(header_t, checksum) + sizeof(UWORD) && i < sizeof(header_t)) continue;
        page[i] ^= 1;
        flight_log_load();
        replay(1);
        page[i] ^= 1;
    }
    flight_log_load();
    replay(2);
    flight_log_begin(0, 0, 0, 0);
    for (int i = 0; i < 10000; ++i) flight_log_tick(i);
    flight_log_commit(1000, 3, 4);
    flight_log_load(); /* overlong recordings cannot overwrite the active page */
    replay(2);

    sequence = 65534;
    save(3);
    save(4);
    flight_log_load();
    assert(sequence == 0);
    replay(4);
    save(8);
    flight_log_load();
    replay(8);
    assert(flight_log.best[0] == 998 && flight_log.mission_best[7] == 992);
    puts("Flight log round trip, torn write, corruption, capacity and rollover passed.");
}
