"""Check linked CGB tile payloads including the player and shared sky prefix."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(path):
    rom = path.read_bytes()
    symbols = Path(str(path)+'.debug/symbols.noi').read_text()
    counts = {}
    offsets = {}
    for name, addr in re.findall(r'^DEF _(\w+_tileset) 0x(\w+)$', symbols, re.M):
        address = int(addr, 16)
        offset = (address >> 16) * 0x4000 + address % 0x4000
        offsets[name] = offset + 2
        counts[name] = int.from_bytes(rom[offset:offset+2], 'little')

    # The last entry cel stays on screen as GB Studio replaces the sheet.
    # Its six 8x16 objects must remain byte-identical in bank zero throughout.
    def upright(sheet):
        key = 'sprite_' + sheet + '_tileset'
        if counts[key] < 12:
            raise ValueError(f'{sheet} splits the upright hull across VRAM banks')
        start = offsets[key]
        return rom[start:start+12*16]
    if upright('entry_ship') != upright('handoff_ship'):
        raise ValueError('Entry and flight have different upright hull tiles')

    def read(path):
        return json.loads(path.read_text())

    project = ROOT/'project'
    defaults = read(project/'settings.gbsres')['defaultPlayerSprites']
    sprites = {s['id']:s['symbol'] for s in map(read, (ROOT/'assets/sprites').glob('*.gbsres'))}
    scenes = {}
    for res in sorted((project/'scenes').glob('*/scene.gbsres')):
        scene = read(res)
        name = res.parent.name
        bg = 'bg_' + name + ('_tileset_descent_sky' if scene['tilesetId'] else '')
        banks = [counts[bg+'_tileset'], counts.get(bg+'_cgb_tileset', 0)]
        # Flight uses 8x16 objects. Each sheet advances both banks by the
        # larger payload. The player loads independently of the actor cache.
        player = scene.get('playerSpriteSheetId') or defaults[scene['type']]
        actors = sorted({read(f)['spriteSheetId'] for f in (res.parent/'actors').glob('*.gbsres')})
        loads = {}
        for i, sheet in enumerate([player]+actors):
            symbol = sprites[sheet]
            loads[('player_' if i==0 else '')+symbol] = max(
                counts[symbol+'_tileset'], counts.get(symbol+'_bank2_tileset',0))
        used = sum(loads.values())
        available = 192 - max(0, (max(banks)-128+1)//2)*2
        if max(banks)>192 or used>available:
            raise ValueError(f'{name} VRAM overflow, BG {banks}, OBJ {used}/{available}')
        scenes[name] = dict(backgroundBanks=banks, sprites=loads, allocated=used,
                            available=available, spare=available-used)
    return dict(romSha256=hashlib.sha256(rom).hexdigest(), scenes=scenes)


if __name__=='__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'build/rom/starship-catch.gb'
    print(json.dumps(check(path), indent=2))
