#ifndef FLIGHT_LOG_TEST
#pragma bank 255
#include "system.h"
#include "load_save.h"
#if SRAM_BANKS_TO_SAVE > 3
#error Bank 3 overlaps a GB Studio save slot
#endif
#endif
#include <string.h>
#include <stddef.h>
#include "states/flight_log.h"

/* MBC5+RAM, 32 KiB. GB Studio owns banks 0..2. Bank 3 holds two 4 KiB
 * pages. The last committed page is never modified while flying. SRAM is
 * enabled by GB Studio data_init. Restore bank and flags after every access. */
typedef struct {
    UBYTE marker, version;
    UWORD sequence, length;
    flight_log_t record;
    UWORD checksum;
} header_t;

#define MARKER 0xCEu
#define VERSION 5u
#define CAPACITY (4096u - sizeof(header_t))
#ifdef FLIGHT_LOG_TEST
static UBYTE simulated_ram[8192];
#define OPEN_BANK()
#define CLOSE_BANK()
#define PAGE(i) ((volatile header_t *)(simulated_ram + (i)*4096u))
#else
#define OPEN_BANK() UBYTE old_bank = _current_ram_bank; SWITCH_RAM_BANK(3, RAM_BANKS_ONLY)
#define CLOSE_BANK() SWITCH_RAM_BANK(old_bank, RAM_BANKS_AND_FLAGS)
#define PAGE(i) ((volatile header_t *)((i) ? 0xB000u : 0xA000u))
#endif
#define STREAM(p) ((volatile UBYTE *)((p)+1))

flight_log_t flight_log;
static UWORD sequence, pending_code, ticks, length, cursor, end;
static UBYTE active, pending_mode, side, mission, count, keys, left, replay_keys, recording;

/* CRC-16/CCITT over all fields except marker and checksum, then the input
 * stream. Called only when loading or committing, never on a flight tick. */
static UWORD crc16(UWORD crc, const volatile UBYTE *p, UWORD n) {
    static const UWORD lut[16] = {
        0x0000,0x1021,0x2042,0x3063,0x4084,0x50a5,0x60c6,0x70e7,
        0x8108,0x9129,0xa14a,0xb16b,0xc18c,0xd1ad,0xe1ce,0xf1ef
    };
    while (n--) {
        crc ^= (UWORD)*p++ << 8;
        crc = (crc << 4) ^ lut[crc >> 12];
        crc = (crc << 4) ^ lut[crc >> 12];
    }
    return crc;
}

static UWORD checksum(const volatile header_t *p) {
    UWORD crc = crc16(0xffffu, &p->version, offsetof(header_t, checksum)-1u);
    return crc16(crc, STREAM(p), p->length);
}

static UBYTE valid(const volatile header_t *p) {
    UWORD i, remaining;
    if (p->marker != MARKER || (p->version < 1u || p->version > VERSION) ||
        p->length > CAPACITY || (p->length & 1u) ||
        p->record.side > 1 || p->record.mode > 1 || p->record.mission > 8 ||
        p->record.unlocked < 1 || p->record.unlocked > 8 ||
        checksum(p) != p->checksum) return 0;
    remaining = p->record.ticks;
    for (i = 0; i < p->length; i += 2) {
        UBYTE run = STREAM(p)[i];
        if (!run || run > remaining) return 0;
        remaining -= run;
    }
    return remaining == 0;
}

void flight_log_load(void) BANKED {
    volatile header_t *p;
    UBYTE a, b;
    OPEN_BANK();
    active = recording = left = 0;
    sequence = cursor = end = 0;
    a = valid(PAGE(0));
    b = valid(PAGE(1));
    if (a || b) {
        /* Serial arithmetic permits the rollover 65535 -> 0. */
        active = b && (!a || (UWORD)(PAGE(1)->sequence - PAGE(0)->sequence) < 0x8000u);
        p = PAGE(active);
        sequence = p->sequence;
        memcpy(&flight_log, (const void *)&p->record, sizeof(flight_log));
        if(p->version<VERSION) flight_log.ticks=0; /* Preserve records, retire incompatible replay. */
    } else {
        memset(&flight_log, 0, sizeof(flight_log));
        flight_log.unlocked = 1;
    }
    CLOSE_BANK();
}

void flight_log_begin(UBYTE difficulty, UBYTE tower, UBYTE task, UWORD code) BANKED {
    OPEN_BANK();
    PAGE(!active)->marker = 0;
    CLOSE_BANK();
    pending_mode = difficulty;
    side = tower;
    mission = task;
    pending_code = code;
    ticks = length = 0;
    count = 0;
    recording = pending_mode <= 1 && side <= 1 && mission <= 8;
}

static void flush_run(void) {
    volatile UBYTE *stream;
    if (length > CAPACITY-2u) {
        recording = 0;
        return;
    }
    OPEN_BANK();
    stream = STREAM(PAGE(!active)) + length;
    stream[0] = count;
    stream[1] = keys;
    CLOSE_BANK();
    length += 2;
}

void flight_log_tick(UBYTE buttons) BANKED {
    if (!recording) return;
    if (ticks == 65535u) { recording = 0; return; }
    ++ticks;
    if (count && (buttons != keys || count == 255)) {
        flush_run();
        count = 0;
    }
    keys = buttons;
    ++count;
}

void flight_log_commit(UWORD score, UWORD streak, UBYTE unlocked) BANKED {
    volatile header_t *p;
    if (!recording || !ticks || score > 1000) return;
    flush_run();
    if (!recording) return;
    recording = 0;
    if (score > flight_log.best[pending_mode]) flight_log.best[pending_mode] = score;
    if (mission && score > flight_log.mission_best[mission-1])
        flight_log.mission_best[mission-1] = score;
    if (streak > flight_log.streak) flight_log.streak = streak;
    if (flight_log.catches != 0xffffffffUL) ++flight_log.catches;
    if (unlocked > flight_log.unlocked && unlocked <= 8) flight_log.unlocked = unlocked;
    flight_log.code = pending_code;
    flight_log.ticks = ticks;
    flight_log.side = side;
    flight_log.mode = pending_mode;
    flight_log.mission = mission;
    OPEN_BANK();
    p = PAGE(!active);
    p->version = VERSION;
    p->sequence = ++sequence;
    p->length = length;
    memcpy((void *)&p->record, &flight_log, sizeof(flight_log));
    p->checksum = checksum(p);
    p->marker = MARKER;
    if (p->sequence == sequence && valid(p)) active ^= 1u;
    else flight_log.ticks = 0;
    CLOSE_BANK();
}

void flight_log_rewind(void) BANKED {
    OPEN_BANK();
    cursor = left = recording = 0;
    end = flight_log.ticks ? PAGE(active)->length : 0;
    if (end > CAPACITY || (end & 1u)) end = 0;
    CLOSE_BANK();
}

UBYTE flight_log_next(void) BANKED {
    if (!left) {
        volatile UBYTE *stream;
        if (cursor >= end) return 0;
        OPEN_BANK();
        stream = STREAM(PAGE(active)) + cursor;
        left = stream[0];
        replay_keys = stream[1];
        CLOSE_BANK();
        cursor += 2;
        if (!left) return 0;
    }
    --left;
    return replay_keys;
}
