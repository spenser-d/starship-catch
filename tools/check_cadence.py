"""Measure physics ticks per PyBoy display frame on two consecutive towers.

Run after a debug build: python tools/check_cadence.py [--json report.json]
The first run steers to a fixed coordinate and ignites at the specified altitude.
A second clean boot replays exactly the recorded button durations and must match
every sampled flight state. No save states, cartridge save files or RAM writes.
"""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys

from pyboy import PyBoy
from build_panels import PANEL

ROM = Path(__file__).resolve().parents[1] / 'build/rom/starship-catch.gb'


def addresses(rom):
    debug = Path(str(rom) + '.debug')
    base = int(re.search(r'DEF _script_memory 0x(\w+)', (debug/'symbols.noi').read_text())[1], 16)
    return {name.lower(): base + 2 * int(i) for name, i in re.findall(
        r'VAR_(\w+) = (\d+)', (debug/'globals.i').read_text())}


def run(rom, mode, burn_alt, replay=None):
    addr = addresses(rom)
    game = PyBoy(str(rom), window='null', ram_file=io.BytesIO(bytes(32768)))
    game.set_emulation_speed(0)
    inputs, flights = [], []

    def read(name):
        a = addr[name]
        return game.memory[a] + 256 * game.memory[a+1]

    def step(frames, button=''):
        inputs.append([frames, button])
        if button:
            game.button_press(button)
        game.tick(frames, True, False)
        if button:
            game.button_release(button)

    def wait(predicate, limit=650):
        if replay is not None:
            frames, key = replay[len(inputs)]
            if key:
                raise RuntimeError(f'Expected neutral input at frame {game.frame_count}')
            if frames:
                step(frames)
            else:
                inputs.append([0, ''])
            if not predicate():
                raise RuntimeError(f'Replay diverged at frame {game.frame_count}')
            return
        start = game.frame_count
        while not predicate():
            if game.frame_count - start >= limit:
                raise RuntimeError(f'{mode} timeout at frame {game.frame_count}, '
                                   f'phase {read("phase")}, panel {read("panel")}')
            game.tick(1, True, False)
        inputs.append([game.frame_count-start, ''])

    def fly(side):
        wait(lambda: read('phase') == 2 and not read('entry_pending'))
        if read('tower_side') != side or read('mode') != int(mode == 'hard'):
            raise RuntimeError(f'Unexpected mode or side on frame {game.frame_count}')
        start = game.frame_count
        trace = sha256()
        phases = {}
        last_update = start
        longest = 0
        stages = set()
        updates = 0
        startup_gaps = 0
        fields = 'tick x y vx vy tilt arms engine_count fuel fuel_fraction vertical_fraction score outcome'.split()
        for name, button, done in [
            ('steer', 'right' if side else 'left', lambda: read('x') <= 1020),
            ('coast', '', lambda: read('altitude') <= burn_alt),
            ('burn', 'a', lambda: read('outcome') != 0)
        ]:
            frames = 0
            gaps = []
            if replay is not None:
                limit, key = replay[len(inputs)]
                if key != button:
                    raise RuntimeError(f'Input mismatch at {game.frame_count}')
            if button:
                game.button_press(button)
            while True:
                if replay is not None:
                    if frames >= limit:
                        break
                elif done():
                    break
                if frames >= 1000 or read('phase') != 2:
                    raise RuntimeError(f'{name} failed at frame {game.frame_count}')
                before = read('tick')
                game.tick(1, True, False)
                frames += 1
                values = [read(k) for k in fields]
                trace.update(bytes(b for n in values for b in (n & 255, n >> 8)))
                delta = (values[0] - before) % 24
                if delta == 1:
                    updates += 1
                    longest = max(longest, game.frame_count - last_update)
                    last_update = game.frame_count
                elif delta == 0:
                    # Scene setup can span multiple frames on a new tower.
                    # Include all gaps in the budget, even before the fourth tick.
                    if updates < 4:
                        startup_gaps += 1
                    gaps.append(game.frame_count)
                else:
                    raise RuntimeError(f'Unexpected tick jump by {delta} at frame {game.frame_count}')
                if name == 'burn' and read('main_paid'):
                    stages.add(read('engine_count'))
            if button:
                game.button_release(button)
            inputs.append([frames, button])
            phases[name] = dict(frames=frames, updates=frames-len(gaps), gapFrames=gaps)
        if read('outcome') != 1:
            raise RuntimeError(f'{mode} side {side}: missed at ALT {burn_alt}, reason {read("reason")}')
        flights.append(dict(side=side, start=start, contact=game.frame_count,
                            stages=sorted(stages), score=read('score'), phases=phases,
                            gapsBeforeFourthUpdate=startup_gaps,
                            longestUpdateInterval=longest, trace=trace.hexdigest()))

    try:
        step(150)
        if mode == 'hard':
            step(6, 'down')
            step(14)
        step(8, 'start')
        fly(1)
        wait(lambda: read('panel') in (PANEL['ready'], PANEL['perfect_ready']))
        step(16)
        step(8, 'a')
        wait(lambda: read('panel') == PANEL['report'])
        step(30)
        step(8, 'a')
        fly(0)
        return dict(inputs=inputs, flights=flights)
    finally:
        game.stop(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM)
    parser.add_argument('--json', type=Path, help='Write measurements and input sequences')
    parser.add_argument('--burn-alt', type=int, default=44)
    parser.add_argument('--max-gaps', type=int, default=0, help='Allowed gaps per tower')
    args = parser.parse_args()
    report = dict(romSha256=sha256(args.rom.read_bytes()).hexdigest(), burnAltitude=args.burn_alt)
    failed = False
    for mode in ('hard', 'normal'):
        first = run(args.rom, mode, args.burn_alt)
        second = run(args.rom, mode, args.burn_alt, first['inputs'])
        report[mode] = first
        first['repeatable'] = first == second
        if not first['repeatable']:
            print(f'{mode} failed deterministic replay', file=sys.stderr)
            failed = True
        for flight in first['flights']:
            phases = flight['phases']
            gaps = sum(len(p['gapFrames']) for p in phases.values())
            summary = ' '.join(f"{k} {p['updates']}/{p['frames']}" for k, p in phases.items())
            print(f"{mode} side {flight['side']} {summary}, {gaps} gaps, "
                  f"{flight['gapsBeforeFourthUpdate']} before tick 4, max interval {flight['longestUpdateInterval']}, "
                  f"engines {flight['stages']}, score {flight['score']}, repeatable {first['repeatable']}")
            failed |= gaps > args.max_gaps or flight['stages'] != [1, 2, 3]
            if args.burn_alt == 44 and flight['score'] != 1000:
                failed = True
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + '\n')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
