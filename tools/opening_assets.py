"""Recover native cells and explicit RGB555 palette families from approved plates.

Backgrounds contain no baked ship or plume. Original plates stay editable.
Quantization picks source swatches per native cell, then one declared family per
8x8 tile; it never invents alpha blends or fractional native pixels.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json,hashlib
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'art-source/opening-keyframes'
SOURCE=['#071821','#306850','#86c06c','#e0f8cf']

def rgb555(c):return tuple(((v>>3)<<3)|((v>>3)>>2) for v in c[:3])
def swatch(h):return rgb555(tuple(bytes.fromhex(h)))

PALETTE_HEX={
 'opening_space':['FFF1D6','29D6EF','10496B','081831'],
 'opening_rim':['E7FFFF','08E7EF','189CBD','081831'],
 'opening_water':['42A5C6','187BA5','085A84','083952'],
 'opening_cloud':['FFF1D6','BDD6E7','739CC6','295A8C'],
 'opening_cloud_water':['FFF1D6','A5CEE7','217BA5','085A84'],
 'opening_coast':['F7E7BD','8CB563','4A8C4A','21633A'],
 'opening_cloud_coast':['FFF1D6','BDD6E7','7BAD5A','317B42'],
 'opening_flight':['FFF1D6','ADCEE7','5A9CCE','086BA5'],
}
PALETTES={k:['%02X%02X%02X'%swatch(h) for h in v] for k,v in PALETTE_HEX.items()}
ORBIT_KEYS=list(PALETTE_HEX)[:7]
SKY_KEYS=['opening_flight']

def recover_cells(path):
    im=Image.open(path).convert('RGB');px=im.load();out=Image.new('RGB',(160,144));dest=out.load()
    for y in range(144):
        for x in range(160):
            x0,x1=round(x*im.width/160),round((x+1)*im.width/160)
            y0,y1=round(y*im.height/144),round((y+1)*im.height/144)
            # Whole-cell majority after RGB555 grouping avoids fringe colors.
            colors=Counter(rgb555(px[xx,yy]) for yy in range(y0,y1) for xx in range(x0,x1))
            dest[x,y]=colors.most_common(1)[0][0]
    return out

def clean_horizon(raw):
    # Space and rim tiles must share their darkest swatch. Recover the cyan
    # horizon by column so palette changes cannot leave square halos in space.
    horizon=[]
    for x in range(160):
        hits=[y for y in range(90) if (lambda c:c[0]<100 and c[1]>160 and c[2]>175)(raw.getpixel((x,y)))]
        horizon.append(min(hits) if hits else None)
    known=[x for x,y in enumerate(horizon) if y is not None]
    for x,y in enumerate(horizon):
        if y is None:
            left=max((i for i in known if i<x),default=known[0])
            right=min((i for i in known if i>x),default=known[-1])
            horizon[x]=round((horizon[left]+horizon[right])/2)
        for yy in range(horizon[x]):
            c=raw.getpixel((x,yy))
            raw.putpixel((x,yy),swatch('FFF1D6') if min(c)>200 else swatch('081831'))
    return horizon

@lru_cache(None)
def nearest(c,key):
    colors=[tuple(bytes.fromhex(h)) for h in PALETTES[key]]
    ds=[2*(c[0]-p[0])**2+3*(c[1]-p[1])**2+2*(c[2]-p[2])**2 for p in colors]
    i=min(range(4),key=ds.__getitem__)
    return ds[i],i

def candidates(counts,sky=False):
    if sky:return SKY_KEYS
    n=sum(counts.values())
    green=sum(v for (r,g,b),v in counts.items() if g>r*1.14 and g>b*1.12)
    white=sum(v for (r,g,b),v in counts.items() if min(r,g,b)>170)
    cyan=sum(v for (r,g,b),v in counts.items() if g>160 and b>175 and r<100)
    dark=sum(v for (r,g,b),v in counts.items() if max(r,g,b)<85)
    if green>=3:return ['opening_coast','opening_cloud_coast']
    if cyan>=2:return ['opening_rim','opening_space']
    if dark>n*.55:return ['opening_space','opening_rim']
    if white>=3:return ['opening_cloud','opening_cloud_water']
    return ['opening_water','opening_cloud_water','opening_cloud','opening_space']

def encode(raw,sky=False,horizon=None):
    keys=SKY_KEYS if sky else ORBIT_KEYS
    source=Image.new('RGBA',raw.size);display=Image.new('RGB',raw.size);slots=[];patterns=set()
    for ty in range(0,144,8):
        for tx in range(0,160,8):
            values=[raw.getpixel((tx+x,ty+y)) for y in range(8) for x in range(8)]
            counts=Counter(values);options=candidates(counts,sky)
            if horizon and any(ty<horizon[x] for x in range(tx,tx+8)):
                options=['opening_space','opening_rim']
            key=min(options,key=lambda k:sum(n*nearest(c,k)[0] for c,n in counts.items()))
            indices=tuple(nearest(c,key)[1] for c in values)
            for i,j in enumerate(indices):
                point=(tx+i%8,ty+i//8)
                source.putpixel(point,tuple(bytes.fromhex(SOURCE[3-j][1:]))+(255,))
                display.putpixel(point,tuple(bytes.fromhex(PALETTES[key][j])))
            assert len(set(display.crop((tx,ty,tx+8,ty+8)).getdata()))<=4
            slots.append(keys.index(key));patterns.add(indices)
    return source,display,slots,len(patterns)

def build():
    manifest={'method':'Native-cell majority recovery, RGB555 swatches and region-restricted tile palettes','palettes':PALETTES,'backgrounds':{}}
    for name,file,sky in [('intro_orbit','01-orbit-background.png',False),
                          ('intro_entry','02-entry-background.png',False),
                          ('opening_flight','03-flight-background.png',True)]:
        path=ART/'references'/file
        raw=recover_cells(path)
        horizon=None if sky else clean_horizon(raw)
        source,display,slots,count=encode(raw,sky,horizon)
        source.save(ART/'native'/(name+'-source.png'))
        display.save(ART/'native'/(name+'-colored.png'))
        display.resize((640,576),Image.Resampling.NEAREST).save(ART/(name+'-4x.png'))
        if name!='opening_flight':source.save(ROOT/'assets/backgrounds'/(name+'.png'))
        manifest['backgrounds'][name]={'palette_keys':SKY_KEYS if sky else ORBIT_KEYS,
          'tile_colors':slots,'unique_tiles':count,'size':[160,144],
          'reference_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        assert count<=320,(name,count)
    (ART/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def get_manifest():return json.loads((ART/'manifest.json').read_text())

if __name__=='__main__':
    m=build();print(json.dumps({k:v['unique_tiles'] for k,v in m['backgrounds'].items()},indent=2))
