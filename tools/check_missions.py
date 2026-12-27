"""Play through Flight Deck by controller input against an unmodified debug ROM.

Each menu route gets a cold boot and isolated blank battery RAM. Debug symbols
are read-only telemetry. The pilot takes no shortcuts between flights.
"""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from pyboy import PyBoy
from check_cadence import ROM, addresses, PANEL

ROUTES = {'school': (0, 3), 'missions': (1, 8), 'challenge': (2, 1), 'endurance': (3, 3)}


def play(rom, route, captures=None):
    focus, flights = ROUTES[route]
    addr = addresses(rom)
    symbols = Path(str(rom)+'.debug/symbols.noi').read_text()
    mission, code = [int(re.search(r'DEF _deck_'+name+r' 0x(\w+)', symbols)[1], 16)
                     for name in ('mission', 'code')]
    game = PyBoy(str(rom), window='null', ram_file=io.BytesIO(bytes(32768)))
    game.set_emulation_speed(0)
    inputs, results = [], []
    held = ''

    def read(key):
        a = addr[key] if isinstance(key, str) else key
        return game.memory[a]+256*game.memory[a+1]

    def capture(name):
        if captures:
            game.screen.image.save(captures/f'{route}-{name}.png')

    def tick(n=1, key=''):
        nonlocal held
        if key != held:
            if held:
                game.button_release(held)
            if key:
                game.button_press(key)
            held = key
        game.tick(n, True, False)
        if inputs and inputs[-1][1] == key:
            inputs[-1][0] += n
        else:
            inputs.append([n,key])

    def tap(key):
        tick(6, key)
        tick(30)

    def wait(condition, limit=750):
        for _ in range(limit):
            if condition():
                return
            tick()
        raise AssertionError(f'{route} timeout at {game.frame_count}, phase={read("phase")} panel={read("panel")}')

    def fly(index):
        wait(lambda: read('phase') == 2 and not read('panel') and not read('outcome'))
        expected = {'missions':(index,0), 'school':(0,11000+index),
                    'challenge':(0,1729), 'endurance':(0,10000+index)}[route]
        actual = (game.memory[mission],read(code))
        assert actual == expected, (route, index, actual, expected)
        side = read('tower_side')
        hard = route in ('challenge', 'endurance') or (route == 'missions' and index > 2)
        assert read('mode') == int(hard)
        # Neutral braking removes at most 56 sixteenths of lateral travel.
        # Steer toward x=62 from either side and let the gimbal settle.
        start = game.frame_count
        # Start holding during the lockout to verify the actual M5 gate.
        gates = {5:45, 6:72}
        ignition = gates.get(actual[0],38)
        auto = route == 'school' and index == 1
        stages = set()
        gaps = []
        start_fuel = read('fuel')
        first_burn = None
        for frame in range(1050):
            x, alt, vy = read('x'), read('altitude'), read('vy')
            key = ''
            if abs(x - 62*16) > 56:
                key = 'right' if (x < 62*16) != bool(side) else 'left'
            elif not auto and alt <= ignition and 1 < vy <= 16:
                key = 'a'
            before = read('tick')
            tick(1,key)
            if read('tick') == before:
                gaps.append(frame)
            if read('main_paid'):
                if first_burn is None:
                    first_burn = alt
                    capture(f'{index}-burn')
                stages.add(read('engine_count'))
            if read('outcome'):
                break
        info = dict(index=index, mission=actual[0], code=actual[1], side=side,
                    start=start, contact=game.frame_count, startFuel=start_fuel,
                    fuel=read('fuel'), score=read('score'), impact=read('speed'),
                    x16=read('x'), reason=read('reason'), stages=sorted(stages),
                    firstBurn=first_burn, gaps=gaps)
        print(route, info, flush=True)
        assert read('outcome') == 1 and info['score'] > 0, info
        assert not gaps, info
        assert first_burn is not None
        if actual[0] == 5:
            assert first_burn == 40
        if actual[0] == 6:
            assert max(stages) == 2
        if actual[0] in (7,8):
            assert abs(info['x16']-62*16) <= 4*16
        wait(lambda: read('panel') in (PANEL['ready'], PANEL['perfect_ready']))
        tick(20)
        tap('a')
        wait(lambda: read('panel') == PANEL['report'])
        tick(20)
        capture(f'{index}-report')
        results.append(info)

    try:
        tick(150)
        tap('select')
        assert read('panel') == PANEL['deck']
        capture('menu')
        for _ in range(focus):
            tap('down')
        tap('a')
        capture('brief')
        for i in range(1, flights+1):
            if i > 1 and route in ('school','missions'):
                tap('a')
                wait(lambda: read('panel') == PANEL['advance'])
                tick(25)
                capture(f'{i}-brief')
            tap('a')
            fly(i)
        if route == 'endurance':
            assert results[-1]['startFuel'] < results[0]['startFuel']
            # Deliberately miss the next tower. Retry must reset the run.
            tap('a')
            wait(lambda: read('panel') == PANEL['miss'], 1100)
            tick(30)
            capture('miss')
            assert read('streak') == 0
            tap('a')
            wait(lambda: read('phase') == 2 and not read('outcome'))
            assert read(code) == 10001 and read('fuel') == results[0]['startFuel']
        else:
            tap('a')
            wait(lambda: read('phase') == 0 and not read('panel'))
        return dict(flights=results, inputs=inputs)
    except Exception:
        capture('error')
        raise
    finally:
        game.stop(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM)
    parser.add_argument('--json', type=Path)
    parser.add_argument('--captures', type=Path)
    parser.add_argument('--route', choices=ROUTES)
    args = parser.parse_args()
    if args.captures:
        args.captures.mkdir(parents=True, exist_ok=True)
    report = {'romSha256':sha256(args.rom.read_bytes()).hexdigest()}
    for route in ([args.route] if args.route else ROUTES):
        report[route] = play(args.rom,route,args.captures)
        if route == 'challenge':
            assert report[route] == play(args.rom,route), 'Code 1729 diverged on cold boot'
            report[route]['repeatable'] = True
    if args.json:
        args.json.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
