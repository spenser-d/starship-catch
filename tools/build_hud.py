"""Readable, project-owned 5x7 HUD type and native Game Boy meter tiles."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT = {
    ' ': '00000/00000/00000/00000/00000/00000/00000',
    '0': '01110/11011/11011/11011/11011/11011/01110',
    '1': '00110/01110/00110/00110/00110/00110/01111',
    '2': '01110/11011/00011/00110/01100/11000/11111',
    '3': '11110/00011/00011/01110/00011/00011/11110',
    '4': '00011/00111/01111/11011/11111/00011/00011',
    '5': '11111/11000/11000/11110/00011/11011/01110',
    '6': '01110/11000/11000/11110/11011/11011/01110',
    '7': '11111/00011/00110/00110/01100/01100/01100',
    '8': '01110/11011/11011/01110/11011/11011/01110',
    '9': '01110/11011/11011/01111/00011/00011/01110',
    'A': '01110/11011/11011/11111/11011/11011/11011',
    'B': '11110/11011/11011/11110/11011/11011/11110',
    'C': '01111/11000/11000/11000/11000/11000/01111',
    'D': '11110/11011/11011/11011/11011/11011/11110',
    'E': '11111/11000/11000/11110/11000/11000/11111',
    'F': '11111/11000/11000/11110/11000/11000/11000',
    'G': '01111/11000/11000/11011/11011/11011/01111',
    'H': '11011/11011/11011/11111/11011/11011/11011',
    'I': '11111/00110/00110/00110/00110/00110/11111',
    'J': '00111/00011/00011/00011/11011/11011/01110',
    'K': '11011/11011/11110/11100/11110/11011/11011',
    'L': '11000/11000/11000/11000/11000/11000/11111',
    'M': '10001/11011/11111/10101/10001/10001/10001',
    'N': '10001/11001/11001/10101/10011/10011/10001',
    'O': '01110/11011/11011/11011/11011/11011/01110',
    'P': '11110/11011/11011/11110/11000/11000/11000',
    'Q': '01110/11011/11011/11011/11111/01110/00011',
    'R': '11110/11011/11011/11110/11100/11011/11011',
    'S': '01111/11000/11000/01110/00011/00011/11110',
    'T': '11111/00110/00110/00110/00110/00110/00110',
    'U': '11011/11011/11011/11011/11011/11011/01110',
    'V': '11011/11011/11011/11011/11011/01110/00100',
    'W': '11011/11011/11011/11011/11111/11111/11011',
    'X': '11011/11011/01110/00100/01110/11011/11011',
    'Y': '11011/11011/11011/01110/00110/00110/00110',
    'Z': '11111/00011/00110/00110/01100/11000/11111',
    '%': '11001/11011/00010/00100/01000/11011/10011',
    '!': '00110/00110/00110/00110/00110/00000/00110',
    '/': '00001/00011/00010/00100/01000/11000/10000',
    '<': '00100/01100/11111/11111/11111/01100/00100',
    'chevron': '00010/00110/01100/11000/01100/00110/00010',
    '>': '01000/01100/00110/00011/00110/01100/01000',
    '^': '00100/01110/11111/00100/00100/00100/00100',
    'v': '00100/00100/00100/00100/11111/01110/00100',
    '=': '00000/00000/11111/00000/11111/00000/00000',
}
# Store only the letters used by the flight panel. The remaining slots hold
# the moving alignment pointer and the speed instrument.
CHARACTERS = ' 0123456789%<ABCDEFGHILMNOPRSTU'


def glyph(ch, ink=0):
    pixels = [[3]*8 for _ in range(8)]
    rows = FONT[ch].split('/')
    assert len(rows) == 7 and all(len(row) == 5 for row in rows)
    for y,row in enumerate(rows):
        for x,bit in enumerate(row):
            if bit == '1': pixels[y][x+1] = ink
    if ch.isalpha() and ch != 'v' and len(ch)==1:
        # Smaller cyan legends leave breathing room around full-height values.
        pixels=[[3]*8]+[[2 if v==0 else v for v in pixels[row]]
                         for row in (0,1,3,5,6)]+[[3]*8,[3]*8]
    return pixels

def meter(fill, ink):
    pixels = [[3]*8 for _ in range(8)]
    # Empty segments are small ticks, so a partially filled bar reads
    # clearly even on the handheld display.
    for x in range(1, 6):
        pixels[6][x] = ink
        if x <= fill:
            for y in range(1, 6):
                pixels[y][x] = 0 if y == 1 else ink
    return pixels


def ruler(center, position=None):
    pixels = [[3]*8 for _ in range(8)]
    if center:
        pixels[7] = [2]*8
        for y in range(2, 7):
            pixels[y][0] = pixels[y][7] = 2
        pixels[2][1] = pixels[2][6] = 2
    else:
        pixels[6][3] = pixels[6][4] = pixels[5][3] = 0
        pixels[6][0] = pixels[6][7] = 2
    if position is not None:
        # Four steps per tile. The needle turns cyan inside the gate.
        x = 2 * position
        for y, width in enumerate((6, 6, 4, 4, 2, 2)):
            start = max(0, min(8-width, x + 1 - width//2))
            pixels[y][start:start+width] = [0 if y == 0 else (2 if center else 1)]*width
    return pixels


def build():
    bank = [glyph('chevron' if ch == '<' else ch) for ch in CHARACTERS]
    offsets = {}
    def add(name, patterns):
        offsets[name] = len(bank)
        bank.extend(patterns)
    add('CYAN_BAR', [meter(fill, 2) for fill in range(6)])
    add('AMBER_BAR', [meter(fill, 1) for fill in range(6)])
    for name, ch, ink in [('RISE','^',0), ('HOVER','=',2), ('FALL','v',0),
                          ('FAST','v',1), ('SOFT','v',2), ('LEFT','chevron',1), ('RIGHT','>',1)]:
        add(name, [glyph(ch, ink)])
    for name, center in [('SCALE', False), ('GATE', True)]:
        add(name, [ruler(center, pos) for pos in (None, 0, 1, 2, 3)])
    assert len(bank) <= 63, 'CGB UI tiles C0..FE, FF is the cache sentinel'
    ascii_map = [max(0, CHARACTERS.find(chr(i))) for i in range(96)]
    lines=['/* Generated by tools/build_hud.py; edit its native pixel patterns. */',
           '#ifndef STARSHIP_HUD_TILES_H','#define STARSHIP_HUD_TILES_H',
           *(f'#define HUD_{name} {offset}u' for name,offset in offsets.items()),
           f'#define HUD_GLYPH_COUNT {len(bank)}u',
           'static const unsigned char hud_ascii[] = {',
           '    ' + ', '.join(map(str,ascii_map)),
           '};',
           'static const unsigned char hud_glyphs[] = {']
    for pixels in bank:
        values=[]
        for row in pixels:
            values += [sum((value&1)<<(7-x) for x,value in enumerate(row)),
                       sum(((value>>1)&1)<<(7-x) for x,value in enumerate(row))]
        lines.append('    '+', '.join(f'0x{value:02x}' for value in values)+',')
    lines += ['};','#endif','']
    path=ROOT/'plugins/starship-flight/engine/include/states/starship_hud_tiles.h'
    path.write_text('\n'.join(lines))
    print(f'HUD: {len(bank)} native tiles, 5x5 legends, 5x7 numerals, cyan/amber instruments')

if __name__=='__main__': build()
