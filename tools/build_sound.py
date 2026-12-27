"""Original Game Boy pulse and noise cues for GB Studio's VGM importer."""
from collections import defaultdict
import json
from struct import pack, pack_into

from common import ROOT, uid

SOUNDS = ROOT / 'assets/sounds'


class Cue:
    """Schedule register writes on the engine's 256 Hz effect clock."""

    def __init__(self):
        self.rows = defaultdict(dict)

    def note(self, tick, pitch, volume=7, decay=2, channel=1, duty=1, sweep=0):
        period = round(2048 - 131072 / (440 * 2 ** ((pitch - 69) / 12)))
        assert 0 <= period < 2048
        regs = [duty << 6, volume << 4 | decay, period & 255, 0x80 | period >> 8]
        if channel == 1:
            self.rows[tick][0] = [sweep] + regs
        else:
            self.rows[tick][6] = regs

    def noise(self, tick, color, volume, decay=1):
        self.rows[tick][16] = [0, volume << 4 | decay, color, 0x80]

    def save(self, name, end):
        # Include trigger-register writes in the final cuts so the GB Studio
        # importer retains them. Leave the master volume and routing alone.
        voices = {addr for row in self.rows.values() for addr in row}
        assert max(self.rows) < end
        self.rows[end] = {addr: [0] * (5 if addr == 0 else 4) for addr in sorted(voices)}
        data = bytearray(0xc0)
        data[:4] = b'Vgm '
        pack_into('<I', data, 8, 0x161)
        pack_into('<I', data, 0x34, len(data) - 0x34)
        pack_into('<I', data, 0x80, 4194304)
        elapsed = 0
        for tick, row in sorted(self.rows.items()):
            # GB Studio 4.3 maps 735 samples to one SFX interrupt, with
            # a four-bit repeat field. Split longer rests before export.
            while elapsed < tick:
                duration = min(16, tick - elapsed)
                data.extend(pack('<BH', 0x61, duration * 735))
                elapsed += duration
            for start, regs in row.items():
                for i, value in enumerate(regs):
                    data.extend((0xb3, start + i, value))
        data.extend((0x62, 0x66))
        pack_into('<I', data, 4, len(data) - 4)
        pack_into('<I', data, 0x18, (end + 1) * 735)
        filename = name + '.vgm'
        (SOUNDS / filename).write_bytes(data)
        meta = dict(_resourceType='sound', id=uid('sound-' + name),
                    name=name.replace('_', ' ').title(), symbol='sound_' + name,
                    filename=filename, type='vgm')
        (SOUNDS / (filename + '.gbsres')).write_text(json.dumps(meta, indent=2) + '\n')


def build():
    # D major call. A short answer on pulse two leaves room for the menu.
    cue = Cue()
    for t, pitch in [(0, 74), (24, 81), (48, 83), (88, 78), (120, 81)]:
        cue.note(t, pitch, 6, 2)
        cue.note(t + 16, pitch - 12, 4, 3, channel=2, duty=2)
    cue.save('signal', 194)

    cue = Cue()
    cue.note(0, 81, 5, 1, duty=0)
    cue.note(8, 86, 4, 1, duty=0)
    cue.save('cursor', 24)

    # Two bars in orbit followed by an answering phrase over the clouds.
    cue = Cue()
    for beat, pitch in [(0, 74), (1, 81), (2, 83), (4, 78), (6, 81),
                        (9, 74), (10, 78), (11, 81), (12, 86), (14, 85),
                        (16, 83), (19, 81), (20, 78), (22, 76), (24, 74),
                        (26, 69), (28, 76), (30, 73), (32, 74)]:
        cue.note(beat * 32, pitch, 7 if beat % 4 == 0 else 6, 2 if beat < 32 else 5)
    for bar, root in enumerate([50, 47, 43, 45]):
        for step, interval in [(0, 0), (3, 12), (5, 7), (6, 12)]:
            cue.note((bar * 8 + step) * 32, root + interval, 5, 3, channel=2, duty=2)
    cue.note(1024, 50, 6, 5, channel=2, duty=2)
    for t in (0, 256, 512, 768, 1024):
        cue.noise(t, 0x64, 6)
        cue.noise(t + 64, 0x26, 3)
        cue.noise(t + 128, 0x42, 4)
        cue.noise(t + 192, 0x25, 2)
    for i, volume in enumerate([2, 3, 4, 5, 5, 4, 3, 2]):
        cue.noise(1248 + i * 40, 0x54 + (i & 1), volume, 5)
    cue.save('orbit', 1580)

    # The jaw seats before the latch closes. Keep this transient dry so
    # the valve hiss in the next shot has its own space. Pitches here
    # set the resonances of impacts, not an added music track.
    for name, force, seat in [('precision', 7, 15), ('latch', 9, 23),
                              ('rough', 11, 38)]:
        cue = Cue()
        cue.noise(0, 0x34, force)
        cue.note(0, 55, force - 1, 1, duty=0, sweep=0x1b)
        cue.note(0, 41, force - 1, 2, channel=2, duty=2)
        cue.noise(5, 0x64, force - 1)
        if name == 'rough':
            # Second loading pulse follows the camera rebound.
            cue.noise(21, 0x43, 8)
            cue.note(21, 44, 7, 1, channel=2)
        cue.noise(seat, 0x23, 6)
        cue.note(seat, 76, 4, 1, duty=0, sweep=0x1c)
        cue.note(seat, 48, 5, 2, channel=2)
        cue.noise(seat + 6, 0x55, 4)
        cue.save(name, seat + 56)

    # Emergency arrest loads the structure, then a ratchet slips. No
    # successful lock click. Finish before the 20-frame recovery ends.
    cue = Cue()
    cue.noise(0, 0x33, 12)
    cue.note(0, 66, 9, 1, duty=1, sweep=0x1b)
    cue.note(0, 39, 10, 1, channel=2, duty=2)
    cue.noise(7, 0x64, 10)
    for t, volume in [(19, 8), (31, 6), (47, 4)]:
        cue.note(t, 51, volume, 1, duty=0, sweep=0x1a)
        cue.noise(t, 0x44, volume)
    cue.save('arrest', 75)

    # Vents open at 6 and 20 display frames. Keep the two air releases
    # separate and leave the last part of the close-up unscored.
    cue = Cue()
    cue.noise(26, 0x35, 5, 2)
    cue.noise(43, 0x45, 3, 3)
    cue.noise(85, 0x26, 4, 2)
    cue.noise(100, 0x36, 3, 4)
    cue.save('vent', 155)

    # The report only needs a quiet mechanical confirmation.
    cue = Cue()
    cue.note(0, 69, 4, 1, duty=0)
    cue.note(15, 74, 4, 1, duty=0)
    cue.save('secured', 34)

    cue = Cue()
    for t, pitch in [(0, 74), (24, 81), (48, 83), (88, 78), (120, 81),
                     (144, 86), (192, 90), (216, 88), (240, 86)]:
        cue.note(t, pitch, 7, 2 if t < 240 else 5)
    for t, pitch in [(0, 50), (48, 59), (96, 55), (144, 57), (192, 61), (240, 62)]:
        cue.note(t, pitch, 6, 3, channel=2, duty=2)
        cue.noise(t, 0x43 if t % 96 else 0x63, 4)
    cue.save('perfect', 400)

    # Missed intercept. The drive spins down as the jaws retract.
    cue = Cue()
    cue.note(0, 65, 6, 2, duty=1, sweep=0x2c)
    cue.note(0, 42, 5, 2, channel=2, duty=2)
    cue.noise(0, 0x44, 7)
    cue.noise(18, 0x55, 4, 2)
    cue.save('miss', 62)


if __name__ == '__main__':
    build()
