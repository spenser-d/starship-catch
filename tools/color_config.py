"""Bright coastal RGB555 palettes and explicit 8x8 background attributes.

Values are native palette-resource order. GB Studio emits sprite colors as
[p0,p0,p1,p3]; p1 therefore holds each sprite's visible middle shade.
All channels are exact expanded five-bit values, not approximate web colors.
"""
import uuid
from world import TOWER_OFFSET

PALETTES = {
    'sky_and_tower': ['F7F7FF','7BBDEF','5A738C','102139'],
    'ocean': ['D6F7FF','7BBDEF','397BA5','183952'],
    'marsh': ['FFF7DE','94BD7B','63844A','294A39'],
    'baked_steel_on_sky': ['FFFFEF','B5C6DE','7BBDEF','182139'],
    'baked_plume_on_sky': ['FFFFF7','D69CFF','7BBDEF','FF9C52'],
    'baked_plume_on_ocean': ['FFFFF7','D69CFF','397BA5','FF9C52'],
    'coastal_transition': ['D6F7FF','7BBDEF','397BA5','294A39'],
    'ui': ['F7F7FF','FFD629','7BDEFF','081018'],
    'sprite_steel': ['FFF7D6','8CB5D6','8CB5D6','10294A'],
    'sprite_exhaust': ['FFF7EF','D6B5FF','D6B5FF','FFAD63'],
    'sprite_banana': ['FFFF9C','FFD629','FFD629','8C4A18'],
    'upper_atmosphere': ['7BDEFF','294A63','5A738C','102139'],
    'middle_atmosphere': ['D6F7FF','397BA5','5A738C','102139'],
    'opening_flight': ['FFF7D6','ADCEE7','5A9CCE','086BA5'],
}
BACKGROUND_SLOTS = ['sky_and_tower','ocean','marsh','baked_steel_on_sky',
                    'baked_plume_on_sky','baked_plume_on_ocean','coastal_transition','ui']
SPRITE_SLOTS = ['sprite_steel','sprite_exhaust','sprite_banana'] + ['sprite_steel']*5
FLIGHT_BACKGROUND_SLOTS = BACKGROUND_SLOTS[:]
FLIGHT_BACKGROUND_SLOTS[3:5] = ['opening_flight','opening_flight']
PALETTE_IDS = {name: str(uuid.uuid5(uuid.UUID('79f3bb9a-225f-401c-9917-12a421d72245'),
                                  'palette-'+name)) for name in PALETTES}
# Each rectangle is (slot, x, y, width, height), in tiles. Later entries win.
_TALL = [(1,0,43,20,2),(6,0,45,20,1),(2,0,46,20,2)]
_SHORT = [(1,0,13,20,2),(6,0,15,20,1),(2,0,16,20,2)]
BACKGROUND_REGIONS = {
    'flight': [(3,0,0,20,(240+TOWER_OFFSET)//8)] + [(slot,x,y+TOWER_OFFSET//8,w,h) for slot,x,y,w,h in _TALL],
    'secured': _TALL,
    'intro_tower': _SHORT + [(7,0,0,20,2),(7,0,17,20,1)],
    'intro_ship': [(6,0,15,20,1),(1,0,16,20,1),(3,8,2,4,12),
                   (7,0,0,20,2),(7,0,17,20,1)],
    'title': _SHORT + [(3,12,5,2,7),(4,12,12,2,1),(5,12,13,2,2),
                       (7,0,0,20,4),(7,0,16,20,2)],
}

def tile_slots(name, width, height):
    """Full row-major palette-index array; width/height are tile dimensions."""
    mirrored=name.endswith('_right')
    if mirrored:name=name[:-6]
    slots=[0]*(width*height)
    for slot,x,y,w,h in BACKGROUND_REGIONS.get(name,[]):
        for yy in range(max(0,y),min(height,y+h)):
            for xx in range(max(0,x),min(width,x+w)):
                slots[yy*width+xx]=slot
    if mirrored:
        slots=[slot for y in range(height) for slot in reversed(slots[y*width:(y+1)*width])]
    return slots

def check_palettes():
    for colors in PALETTES.values():
        assert len(colors)==4
        for color in colors:
            assert all(v == ((v>>3)<<3 | (v>>3)>>2) for v in bytes.fromhex(color)),color
    return True

check_palettes()
