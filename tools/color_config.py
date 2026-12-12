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
# CGB swatches for the supplied v3.2 environment and the illustrated menu.
def swatches(*colors):
    return [bytes(((v>>3)<<3 | (v>>3)>>2) for v in bytes.fromhex(c)).hex().upper()
            for c in colors]

PALETTES.update(
    clouds=swatches('F5F3DA','CBD7DE','A5BBD0','8092AC'),
    high_haze=swatches('FFF1D6','ADCEE7','5A9CCE','A5BBD0'),
    ocean=swatches('DBE7DB','94AA9B','7394A5','496E64'),
    marsh=swatches('D4E5E6','94AD91','648471','395D59'),
    sky_and_tower=swatches('D4E5E6','455C72','A5BBD0','101C31'),
    sea_truss=swatches('D4E5E6','455C72','7394A5','101C31'),
    flight_steel=swatches('E7F3EF','8496AD','8496AD','101C31'),
    catch_steel=swatches('F2F6E2','94AABE','94AABE','18273B'),
    catch_shadow=swatches('B5CADE','425A73','425A73','101C31'),
    catch_lights=swatches('FFE694','667B91','A5BBD0','101C31'),
    catch_type=swatches('FFF7D6','FFD66B','6996AB','101C31'),
    catch_vent=swatches('FFFFFF','E8F4F7','E8F4F7','C7D9E3'),
    steel_logo=swatches('FFF7DE','7BDEFF','2173B5','081831'),
    gold_logo=swatches('FFF7AD','FFBD31','D64A21','081831'),
    title_ship=swatches('F2F6E2','94AABE','354F69','081831'),
    title_flame=swatches('FFF7EF','D6B5FF','FFAD63','081831'),
    title_rim=swatches('D6FFFF','29DEEF','107BBD','081831'),
    title_water=swatches('FFF7DE','8CCEE7','187BA5','083952'),
    sprite_mist=swatches('F7FFFF','BDE7F7','BDE7F7','73B5CE'),
    sprite_marker=swatches('FFD629','8CB5D6','8CB5D6','10294A'),
)
BACKGROUND_SLOTS=['clouds','ocean','marsh','opening_flight','sky_and_tower',
                  'sea_truss','high_haze','ui']
SECURED_SLOTS=['clouds','sky_and_tower','catch_lights','catch_type',
               'clouds','clouds','clouds','ui']
TITLE_SLOTS=['steel_logo','gold_logo','title_ship','title_flame',
             'title_rim','title_water','steel_logo','ui']
SPRITE_SLOTS = ['sprite_steel','sprite_exhaust','sprite_banana','sprite_mist',
                'sprite_marker'] + ['sprite_steel']*3
PALETTE_IDS = {name: str(uuid.uuid5(uuid.UUID('79f3bb9a-225f-401c-9917-12a421d72245'),
                                  'palette-'+name)) for name in PALETTES}
# Each rectangle is (slot, x, y, width, height), in tiles. Later entries win.
def coast_slots(y):
    slots=[(1,0,y+10,20,8),(4,3,y+2,3,8),(4,6,y+4,4,4),
           (4,18,y+8,1,2)]
    for x,w in [(3,3),(18,1)]:
        slots.append((5,x,y+10,w,8))
    return slots

BACKGROUND_REGIONS = {
    'flight': [(3,0,0,20,26),(6,0,26,20,14)] + coast_slots((240+TOWER_OFFSET)//8),
    'secured': [(1,1,30,7,15),(1,8,35,7,3),(1,8,37,3,2),
                (1,8,42,4,2),(2,5,35,2,4),(3,0,45,20,3)],
    'title': [(1,0,4,12,4),(2,12,0,8,8),(3,12,6,2,2),
              (4,0,8,20,3),(5,0,10,20,1),(1,0,16,20,2)],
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
