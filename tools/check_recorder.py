"""Exercise the last-flight recorder across cold PyBoy boots.

Requires the native build's matching .debug symbols. Pass --output DIR to
keep a report and screenshots. The only data passed between emulator
instances is the RAM image written by PyBoy.stop, never a save state.
"""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import struct

from pyboy import PyBoy
from build_panels import PANEL
from check_cadence import ROM, addresses


class Boot:
    def __init__(self, rom, ram, output):
        self.addr = addresses(rom)
        symbols = Path(str(rom) + '.debug', 'symbols.noi').read_text()
        self.log_address = int(re.search(r'DEF _flight_log 0x(\w+)', symbols)[1], 16)
        self.game = PyBoy(str(rom), window='null', ram_file=io.BytesIO(ram))
        self.game.set_emulation_speed(0)
        self.output = output
        self.game.tick(150, True, False)

    def read(self, key):
        a = self.addr[key]
        return self.game.memory[a] | self.game.memory[a+1] << 8

    def records(self):
        # flight_log_t, little-endian SDCC layout
        a = self.log_address
        fields = struct.unpack('<I13H4B', bytes(self.game.memory[a:a+34]))
        return dict(catches=fields[0], best=fields[1:3], streak=fields[3],
                    missions=fields[4:12], code=fields[12], ticks=fields[13],
                    unlocked=fields[14], mode=fields[15], side=fields[16], mission=fields[17])

    def capture(self, name):
        if self.output:
            self.game.screen.image.save(self.output / (name + '.png'))

    def tap(self, button, delay=32):
        self.game.button_press(button)
        self.game.tick(7, True, False)
        self.game.button_release(button)
        if delay:
            self.game.tick(delay, True, False)

    def wait(self, condition, limit=900):
        for _ in range(limit):
            if condition():
                return
            self.game.tick(1, True, False)
        raise AssertionError((self.game.frame_count, {k:self.read(k) for k in
            ('phase', 'panel', 'choice', 'outcome', 'reason', 'x', 'y', 'score')}))

    def deck(self):
        self.tap('select')
        self.wait(lambda: self.read('panel') == PANEL['deck'])
        self.game.tick(32, True, False)

    def fly(self, replay, burn_alt):
        if replay:
            self.tap('up')
            self.tap('a')
            self.capture('last-replay')
            self.tap('a', 0)
        else:
            self.tap('start', 0)
        self.wait(lambda: self.read('phase') == 2 and not self.read('entry_pending'))
        def state():
            return tuple(self.read(k) for k in
                         ('x','y','vx','vy','fuel','arms','engine_count','tower_side','mode'))

        # A direct replay may enter phase 2 and finish its first physics
        # update in the same display frame, unlike the cinematic launch.
        assert self.read('tick') in (0, 1)
        trace = [state()] if self.read('tick') else []
        direction = 'right' if self.read('tower_side') else 'left'
        opposite = 'left' if direction == 'right' else 'right'
        stepped = False
        tapped = False
        held = set()
        for _ in range(1500):
            if not replay:
                keys=set()
                vx=self.read('vx')
                if vx>32767: vx-=65536
                stop=self.read('x')-992+vx*(abs(vx)-1)*1.5
                if abs(stop)>8 or vx:
                    cmd=-1 if stop>8 else 1 if stop< -8 else (1 if vx<0 else -1)
                    if vx*cmd<0 or abs(vx)<8:
                        keys.add(direction if cmd<0 else opposite)
                if self.read('altitude')<=burn_alt: keys.add('a')
                if self.read('altitude')<=48 and not tapped:
                    keys.add('b')
                    tapped=True
                for k in held-keys:self.game.button_release(k)
                for k in keys-held:self.game.button_press(k)
                held=keys
            if replay and not stepped and self.read('main_paid'):
                # Pause during a burn, advance one update, then resume.
                # Include the stepped update in the full live/replay comparison.
                def snapshot():
                    return state() + tuple(self.read(k) for k in
                        ('tick', 'engine_stage', 'main_paid', 'main_impulse'))

                frozen = snapshot()
                self.tap('select', 8)
                assert snapshot() == frozen, (frozen, snapshot())
                tick = self.read('tick')
                self.tap('right', 5)
                assert self.read('tick') == (tick + 1) % 24
                trace.append(state())
                self.game.button('select', delay=1)
                stepped = True
            before = self.read('tick')
            self.game.tick(1, True, False)
            if before != self.read('tick'):
                trace.append(state())
            if self.read('outcome'):
                break
        for k in held:self.game.button_release(k)
        assert self.read('outcome') == 1, (replay, self.read('reason'), len(trace))
        assert not replay or stepped, 'Replay never reached a powered descent'
        score = self.read('score')
        self.capture('replayed-contact' if replay else 'live-contact')
        self.wait(lambda: self.read('panel') in (PANEL['ready'], PANEL['perfect_ready'], PANEL['report']))
        if self.read('panel') != PANEL['report']:
            self.game.tick(20, True, False)
            self.tap('a')
            self.wait(lambda: self.read('panel') == PANEL['report'])
        self.capture('replayed-report' if replay else 'live-report')
        return trace, score

    def save(self):
        ram = io.BytesIO()
        self.game.stop(ram_file=ram)
        result = ram.getvalue()
        assert len(result) == 32768, len(result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM)
    parser.add_argument('--burn-alt', type=int, default=31)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)

    blank = bytes(32768)
    live = Boot(args.rom, blank, args.output)
    try:
        trace, score = live.fly(False, args.burn_alt)
        records = live.records()
        assert records['catches'] == records['streak'] == 1, records
        assert records['best'] == (score, 0) and score > 0, records
        assert records['ticks'] == len(trace), (records, len(trace))
        saved = live.save()
        assert saved[:24576] == blank[:24576] and saved != blank
    finally:
        live.game.stop(False)

    replay = Boot(args.rom, saved, args.output)
    try:
        replay.deck()
        assert replay.records() == records, replay.records()
        replay_trace, replay_score = replay.fly(True, args.burn_alt)
        assert score == replay_score and len(trace) == len(replay_trace), (score, replay_score, len(trace), len(replay_trace))
        for i, (actual, expected) in enumerate(zip(replay_trace, trace)):
            assert actual == expected, (i, actual, expected)
        assert replay.records() == records, replay.records()
        after = replay.save()
        assert after == saved, 'Replay modified SRAM'
    finally:
        replay.game.stop(False)

    check = Boot(args.rom, after, args.output)
    try:
        check.deck()
        for button in ('up', 'up', 'a'):
            check.tap(button)
        check.capture('pilot-log')
        assert check.records() == records, check.records()
    finally:
        check.game.stop(False)

    report = dict(romSha256=sha256(args.rom.read_bytes()).hexdigest(),
                  saveSha256=sha256(saved).hexdigest(), coldBoots=3,
                  ticksMatched=len(trace), score=score, records=records,
                  replayChangedSave=False, hardwareTested=False)
    print(json.dumps(report))
    if args.output:
        (args.output/'recorder.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
