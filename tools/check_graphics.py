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
    for name, addr in re.findall(r'^DEF _(\w+_tileset) 0x(\w+)$', symbols, re.M):
        address = int(addr, 16)
        offset = (address >> 16) * 0x4000 + address % 0x4000
        counts[name] = int.from_bytes(rom[offset:offset+2], 'little')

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
