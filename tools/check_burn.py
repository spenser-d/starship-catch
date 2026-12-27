"""Flight 25 ROM regression sweep. Run after check_interface.py.

Reuse the same first visible Hard BURN frame in all trials. Only controller
buttons drive the simulation. The release trial approximates a player's
response with a 12-frame delay after the EASE state first becomes active.
"""
import io
import json
from hashlib import sha256
from pathlib import Path
from pyboy import PyBoy
from check_cadence import ROM, addresses

DEST = Path(__file__).resolve().parents[1] / 'artifacts/flight25'


def main():
    evidence = json.loads((DEST/'verification.json').read_text())
    assert sha256(ROM.read_bytes()).hexdigest() == evidence['romSha256']
    addr = addresses(ROM)
    game = PyBoy(str(ROM), window='null', ram_file=io.BytesIO(bytes(32768)))
    game.set_emulation_speed(0)

    def read(name):
        a = addr[name]
        return game.memory[a] + 256 * game.memory[a+1]

    def trial(delay, release=False, interval=0):
        cue.seek(0)
        game.load_state(cue)
        if delay:
            game.tick(delay, True, False)
        game.button_press('a')
        release_at = None
        gaps = []
        for frame in range(900):
            if interval and frame % interval == 0:
                left = frame // interval % 2 == 0
                game.button_release('right' if left else 'left')
                game.button_press('left' if left else 'right')
            if frame == release_at:
                game.button_release('a')
            before = read('tick')
            game.tick(1, True, False)
            if read('tick') == before:
                gaps.append(frame)
            if release and release_at is None and read('vy') == 3 and read('altitude') >= 11:
                release_at = frame+12
            if read('outcome'):
                return dict(delay=delay, release=release_at, reverseEvery=interval,
                            score=read('score'), impact=read('speed'), fuel=read('fuel'),
                            reason=read('reason'), gaps=gaps)
        raise AssertionError('No contact within 900 frames')

    try:
        for duration, button in evidence['inputs']['hard']:
            if button:
                game.button_press(button)
            game.tick(duration, True, False)
            if button:
                game.button_release(button)
            if game.frame_count == evidence['captures']['approach']['frame']:
                break
        assert read('altitude') == 54 and read('phase') == 2
        cue = io.BytesIO()
        game.save_state(cue)
        holds = [trial(n) for n in range(46)]
        early = [trial(r["delay"], release=True) for r in holds if not r["fuel"]]
        stress = [trial(0, interval=n) for n in range(3,22,3)]
        perfect = [r['delay'] for r in holds if r['score']==1000]
        assert perfect == list(range(min(perfect),max(perfect)+1)) and {10,11} <= set(perfect)
        assert early and all(r["score"] and r['release'] is not None for r in early)
        scores = [r['score'] for r in holds[min(perfect):]]
        assert scores == sorted(scores, reverse=True), scores
        assert not any(r['gaps'] for r in holds + early + stress)
        print('Perfect delays',perfect,'recovered',len(early),'steering tests',len(stress))
        (DEST/'burn.json').write_text(json.dumps(dict(romSha256=evidence['romSha256'],
            holds=holds,releaseTrials=early,steering=stress),indent=2)+'\n')
    finally:
        game.stop(False)


if __name__ == '__main__':
    main()
