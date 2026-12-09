"""Editable native pixel artwork. Run with Python 3; no dependencies required."""
from pathlib import Path
import struct, zlib, json, math, zipfile

ROOT = Path(__file__).resolve().parents[1]
def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)

class Canvas:
    def __init__(self, w, h, color=(0,0,0,0)):
        self.w, self.h = w, h
        self.p = [color] * (w*h)
    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h: self.p[y*self.w+x] = c
    def rect(self, x, y, w, h, c):
        for yy in range(y, y+h):
            for xx in range(x, x+w): self.dot(xx, yy, c)
    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1-x0), -abs(y1-y0)
        sx, sy = (1 if x0<x1 else -1), (1 if y0<y1 else -1)
        err=dx+dy
        while True:
            self.dot(x0,y0,c)
            if x0==x1 and y0==y1: break
            e=2*err
            if e>=dy: err+=dy; x0+=sx
            if e<=dx: err+=dx; y0+=sy
    def blit(self, other, x, y):
        for yy in range(other.h):
            for xx in range(other.w):
                c=other.p[yy*other.w+xx]
                if c[3]: self.dot(x+xx,y+yy,c)
    def scale(self, n):
        out=Canvas(self.w*n,self.h*n)
        for y in range(self.h):
            for x in range(self.w): out.rect(x*n,y*n,n,n,self.p[y*self.w+x])
        return out
    def raw(self):
        return b''.join(b'\0'+bytes(v for p in self.p[y*self.w:(y+1)*self.w] for v in p) for y in range(self.h))
    def save(self, path):
        path=ROOT/path
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',self.w,self.h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(self.raw(),9))+chunk(b'IEND',b''))

def rgba(hexcode):
    return tuple(bytes.fromhex(hexcode.lstrip('#')))+(255,)

def make_grid():
    out=Canvas(512,1408,rgba('ffffff'))
    out.rect(32,32,452,1348,rgba('ff00ff'))
    for i in range(17): out.rect(32+i*28,32,4,1348,rgba('000000'))
    for i in range(49): out.rect(32,32+i*28,452,4,rgba('000000'))
    out.save('references/blank-grid-16x48.png')

# The source palette is GB Studio's conventional manual palette. Display colors
# are a separate CGB palette, rounded to actual RGB555 values.
T=(0,0,0,0)
SRC=[rgba(c) for c in ['071821','306850','86c06c','e0f8cf']]
def rgb555(c):
    return tuple(((v>>3)<<3)|((v>>3)>>2) for v in c[:3])+(255,)
DARK,INK,SKY,CREAM=[rgb555(rgba(c)) for c in ['182131','5a6b7b','94a5b5','d6dee7']]
SAGE=rgb555(rgba('b5c6ce'))
ORANGE,LAVENDER,WHITE=[rgb555(rgba(c)) for c in ['ffad73','c6a5e7','fff7ef']]
BG_MAP=dict(zip(SRC,[DARK,INK,SKY,CREAM]))
SP_MAP={SRC[0]:DARK,SRC[2]:INK,SRC[3]:CREAM}
FX_MAP={SRC[0]:ORANGE,SRC[2]:LAVENDER,SRC[3]:WHITE}

def display(im, sprite=False):
    out=Canvas(im.w,im.h)
    table=FX_MAP if sprite=='exhaust' else (SP_MAP if sprite else BG_MAP)
    out.p=[table.get(p,p) if p[3] else T for p in im.p]
    return out

def chromakey(im):
    out=Canvas(im.w,im.h)
    out.p=[p if p[3] else rgba('65ff00') for p in im.p]
    return out

def horizontal(frames):
    out=Canvas(sum(f.w for f in frames),frames[0].h)
    x=0
    for f in frames: out.blit(f,x,0); x+=f.w
    return out

def ship(tilt=0):
    # Explicit row placement, no rotation/resampling. Constant anchored canvas.
    base=Canvas(16,48)
    for y in range(2,45):
        if y<4: left,right=7,8
        elif y<6: left,right=6,9
        elif y<9: left,right=5,10
        else: left,right=4,11
        for x in range(left,right+1):
            c=SRC[0] if y<11 else SRC[2]
            if y<11 and x==left+1: c=SRC[2]
            if y>=11:
                if x in (5,6): c=SRC[3]
                if x>=10: c=SRC[0]
                if y in (16,24,32,40) and x<10: c=SRC[2]
                if x==4: c=SRC[0]
            base.dot(x,y,c)
    # Swept forward flaps hug the dark tapered nose; aft flaps form a dark skirt.
    for y in range(8,13):
        left=4 if y<10 else 3
        base.rect(left,y,1,1,SRC[0]); base.rect(12 if y>=10 else 11,y,1,1,SRC[0])
    for y in range(33,44):
        extension=1 if y<36 else 2
        base.rect(4-extension,y,extension,1,SRC[0])
        base.rect(12,y,extension,1,SRC[0])
        base.dot(4-extension,y,SRC[2])
    base.rect(4,44,8,1,SRC[0]); base.rect(6,45,4,1,SRC[0])
    # One-pixel catch lug cues near forward flaps.
    base.dot(3,13,SRC[3]); base.dot(12,13,SRC[3])
    if tilt==0: return base
    out=Canvas(16,48)
    for y in range(48):
        shift=round(tilt*(24-y)/24)
        for x in range(16):
            p=base.p[y*16+x]
            if p[3]: out.dot(x+shift,y,p)
    return out

def flame(frame):
    out=Canvas(16,32)
    lengths=[26,30,28,32]
    for y in range(lengths[frame]):
        half=2 if y<4 else (1 if y<22 else 0)
        center=7+(1 if (y+frame)%7==0 and y>9 else 0)
        for x in range(center-half,center+half+1):
            c=SRC[3] if abs(x-center)<1 and y<25 else SRC[2]
            if y<3 and abs(x-center)==2: c=SRC[0]
            out.dot(x,y,c)
    return out

def arms(closed=False,front=False):
    out=Canvas(48,24)
    end=39 if closed else 34
    if front:
        out.rect(0,13,end,4,SRC[0]); out.rect(2,14,end-4,1,SRC[2])
        out.rect(2,13,end-4,1,SRC[3]); out.rect(end-2,11,4,6,SRC[0])
        out.rect(end-1,11,3,1,SRC[3])
        for x in range(4,end-3,7): out.rect(x,14,1,2,SRC[0])
    else:
        out.rect(0,6,end,3,SRC[0]); out.rect(1,6,end-3,1,SRC[3])
        out.rect(end-1,5,3,4,SRC[0]); out.rect(end,5,2,1,SRC[2])
        out.line(1,22,20,9,SRC[0])
    return out

def background():
    out=Canvas(160,144,SRC[2])
    # Cloud banks, ocean and marshy industrial shoreline from the supplied view.
    for x,y,w in [(-8,31,28),(59,37,27),(103,28,30),(136,46,30),(5,70,31),(78,77,24)]:
        out.rect(x,y,w,3,SRC[3]); out.rect(x+5,y-3,w-12,3,SRC[3])
        out.rect(x+10,y-5,6,2,SRC[3])
    out.rect(0,104,160,20,SRC[1]); out.rect(0,104,160,1,SRC[3])
    for y in (109,115,120):
        for x in range((y%3)*6,160,19): out.rect(x,y,5,1,SRC[2])
    out.rect(0,124,160,20,SRC[0])
    out.line(0,120,63,124,SRC[1]); out.line(63,124,122,119,SRC[1])
    for x,w,h in [(0,12,3),(15,9,5),(61,15,3),(80,9,6),(98,13,4),(116,7,10),(145,12,6)]:
        out.rect(x,126-h,w,h,SRC[1]); out.rect(x,126-h,w,1,SRC[3])
    for x in (125,132,139):
        out.rect(x,116,5,11,SRC[3]); out.rect(x,115,4,1,SRC[2])
        out.rect(x+4,117,1,10,SRC[1])
    # Main catch tower: heavy lattice, rooftop machinery box, exterior lift.
    out.rect(27,37,18,92,SRC[0])
    out.rect(27,37,2,92,SRC[1]); out.rect(43,37,2,92,SRC[3])
    for y in range(43,126,12):
        out.rect(29,y,14,1,SRC[1])
        out.line(29,y+1,41,y+11,SRC[1]); out.line(41,y+1,29,y+11,SRC[1])
        out.dot(35,y+6,SRC[3])
    out.rect(26,35,23,8,SRC[0]); out.rect(28,36,18,5,SRC[1])
    out.rect(29,36,15,1,SRC[3]); out.rect(31,31,1,4,SRC[0])
    out.rect(23,46,3,79,SRC[1])
    for y in range(47,126,6): out.rect(23,y,3,1,SRC[0])
    out.rect(21,127,30,4,SRC[1]); out.rect(24,127,25,1,SRC[3])
    return out

def background_with_rear(closed):
    out=background()
    rear=arms(closed)
    # Bake the rear arm into background tiles, saving five OAM objects.
    converted=Canvas(rear.w,rear.h)
    converted.p=rear.p[:]
    out.blit(converted,43,32)
    return out

FONT={
'A':['010','101','111','101','101'],'B':['110','101','110','101','110'],
'C':['011','100','100','100','011'],'D':['110','101','101','101','110'],
'E':['111','100','110','100','111'],'F':['111','100','110','100','100'],
'G':['011','100','101','101','011'],'H':['101','101','111','101','101'],
'I':['111','010','010','010','111'],'J':['001','001','001','101','010'],
'K':['101','101','110','101','101'],'L':['100','100','100','100','111'],
'M':['101','111','111','101','101'],'N':['101','111','111','111','101'],
'O':['010','101','101','101','010'],'P':['110','101','110','100','100'],
'Q':['010','101','101','111','011'],'R':['110','101','110','101','101'],
'S':['011','100','010','001','110'],'T':['111','010','010','010','010'],
'U':['101','101','101','101','111'],'V':['101','101','101','101','010'],
'W':['101','101','111','111','101'],'X':['101','101','010','101','101'],
'Y':['101','101','010','010','010'],'Z':['111','001','010','100','111'],
'0':['111','101','101','101','111'],'1':['010','110','010','010','111'],
'2':['110','001','010','100','111'],'3':['110','001','010','001','110'],
'4':['101','101','111','001','001'],'5':['111','100','110','001','110'],
'6':['011','100','111','101','111'],'7':['111','001','010','010','010'],
'8':['111','101','111','101','111'],'9':['111','101','111','001','110'],
'/':['001','001','010','100','100'],'-':['000','000','111','000','000'],
'+':['000','010','111','010','000'],'.':['000','000','000','000','010'],
':':['000','010','000','010','000'],' ':['000']*5}
def text(im,s,x,y,c):
    for letter in s.upper():
        for yy,row in enumerate(FONT.get(letter,FONT[' '])):
            for xx,v in enumerate(row):
                if v=='1': im.dot(x+xx,y+yy,c)
        x+=4

def hud(stage):
    out=Canvas(160,144)
    out.rect(0,0,160,25,DARK); out.rect(0,133,160,11,DARK)
    text(out,'FUEL',6,5,CREAM); text(out,'072' if stage<2 else '061',6,13,SAGE)
    out.rect(23,14,24,4,INK); out.rect(23,14,18 if stage<2 else 15,4,SAGE)
    text(out,'V/S',60,5,CREAM); text(out,['08','02','00'][stage],60,13,SAGE)
    text(out,'H/S',96,5,CREAM); text(out,['02','01','00'][stage],96,13,SAGE)
    text(out,'ALT',132,5,CREAM); text(out,['24','06','00'][stage],132,13,SAGE)
    out.rect(6,23,148,1,INK)
    text(out,['ALIGN / BRAKE','HOLD THE CENTER','SHIP SECURED'][stage],6,137,CREAM)
    return out

def scene(stage, tick=0):
    out=display(background())
    closed=stage==2
    out.blit(display(arms(closed),True),43,32)
    x,y,tilt=[(100,26,-1),(72,32,0),(72,32,0)][stage]
    if stage==0:
        x-=round(28*min(23,tick)/23); y+=round(6*min(23,tick)/23)
    out.blit(display(ship(tilt),True),x,y)
    if stage<2: out.blit(display(flame(tick%4),'exhaust'),x,y+46)
    out.blit(display(arms(closed,True),True),43,32)
    if stage<2:
        out.line(87,45,91,45,DARK); out.dot(89,43,DARK); out.dot(89,47,DARK)
    out.blit(hud(stage),0,0)
    return out

def save_apng(frames, path, delay=100):
    w,h=frames[0].w,frames[0].h
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))
    data+=chunk(b'acTL',struct.pack('>II',len(frames),0))
    seq=0
    for i,fr in enumerate(frames):
        data+=chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,delay,1000,0,0)); seq+=1
        compressed=zlib.compress(fr.raw(),9)
        if i==0: data+=chunk(b'IDAT',compressed)
        else: data+=chunk(b'fdAT',struct.pack('>I',seq)+compressed); seq+=1
    data+=chunk(b'IEND',b'')
    (ROOT/path).write_bytes(data)

def save_gif(frames,path):
    # Deliberately simple LZW: reset every two literal pixels so code width
    # remains fixed, avoiding external imaging dependencies.
    palette=list(dict.fromkeys(p for fr in frames for p in fr.p))
    table_bits=max(2,math.ceil(math.log2(len(palette))))
    palette+= [DARK]*((1<<table_bits)-len(palette))
    clear=1<<table_bits; end=clear+1; code_bits=table_bits+1
    w,h=frames[0].w,frames[0].h
    data=b'GIF89a'+struct.pack('<HHBBB',w,h,0xf0|(table_bits-1),0,0)
    data+=bytes(v for c in palette for v in c[:3])
    data+=b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'
    for fr in frames:
        codes=[]
        for i,p in enumerate(fr.p):
            if i%2==0: codes.append(clear)
            codes.append(palette.index(p))
        codes.append(end)
        packed=bytearray(); bits=0; nbits=0
        for code in codes:
            bits|=code<<nbits; nbits+=code_bits
            while nbits>=8:
                packed.append(bits&255); bits>>=8; nbits-=8
        if nbits: packed.append(bits&255)
        data+=b'\x21\xf9\x04\x04'+struct.pack('<H',12)+b'\x00\x00'
        data+=b'\x2c'+struct.pack('<HHHHB',0,0,w,h,0)+bytes([table_bits])
        for i in range(0,len(packed),255):
            block=packed[i:i+255]; data+=bytes([len(block)])+block
        data+=b'\x00'
    (ROOT/path).write_bytes(data+b'\x3b')

def build():
    ship_frames=[ship(t) for t in [-2,-1,0,1,2]]
    assets={
      'starship-tilts':(horizontal(ship_frames),16,48,True),
      'exhaust':(horizontal([flame(i) for i in range(4)]),16,32,True),
      'catch-arms-rear':(horizontal([arms(False),arms(True)]),48,24,True),
      'catch-arms-front':(horizontal([arms(False,True),arms(True,True)]),48,24,True),
      'tower-background':(background(),160,144,False),
      'tower-open-background':(background_with_rear(False),160,144,False),
      'tower-closed-background':(background_with_rear(True),160,144,False),
    }
    stats={}
    for name,(im,fw,fh,sprite) in assets.items():
        im.save('native/'+name+'.png')
        if sprite: chromakey(im).save('native/'+name+'-keyed.png')
        display(im,'exhaust' if name=='exhaust' else sprite).scale(4).save('previews/'+name+'-4x.png')
        valid=set([T,SRC[0],SRC[2],SRC[3]] if sprite else SRC)
        assert set(im.p)<=valid, name+' palette violation'
        assert im.w%8==0 and im.h%8==0, name+' tile alignment'
        tiles=set()
        for ty in range(0,im.h,8):
            for tx in range(0,im.w,8):
                tile=tuple(im.p[(ty+y)*im.w+tx+x] for y in range(8) for x in range(8))
                assert len(set(tile))<=4
                tiles.add(tile)
        stats[name]={'dimensions':[im.w,im.h],'frame_size':[fw,fh], 'frames':im.w//fw,
                     'unique_8x8_tiles':len(tiles),'colors_including_transparency':len(set(im.p))}
    for i,fr in enumerate(ship_frames): fr.save('source/ship-tilt-'+str(i)+'.png')
    for i in range(3):
        scene(i).save('previews/'+['approach','catch','secured'][i]+'-160x144.png')
        scene(i).scale(4).save('previews/'+['approach','catch','secured'][i]+'-4x.png')
    # Small native study: tilt and exhaust. Timed source animation, not gameplay.
    motion=[]
    for i in range(48):
        st=0 if i<24 else (1 if i<36 else 2)
        motion.append(scene(st,i).scale(3))
    save_apng(motion,'previews/catch-study.apng',125)
    save_gif([scene(0 if i<24 else (1 if i<36 else 2),i) for i in range(48)],'previews/catch-study.gif')
    board=Canvas(544,456,DARK)
    text(board,'STARSHIP / CATCH STUDY',12,12,CREAM)
    text(board,'SPACEX REFERENCES / NATIVE ART V2',12,23,SAGE)
    board.rect(12,34,520,1,INK)
    for i,label in enumerate(['01 APPROACH','02 ALIGN','03 SECURED']):
        x=12+i*176
        text(board,label,x,45,SAGE)
        board.blit(scene(i),x,58)
    text(board,'SHIP / FIVE TILT POSES',12,218,CREAM)
    for i,fr in enumerate(ship_frames):
        x=16+i*34
        board.rect(x-1,233,34,100,SKY)
        board.blit(display(fr,True).scale(2),x,235)
    text(board,'EXHAUST / 4 FRAMES',224,218,CREAM)
    board.blit(display(assets['exhaust'][0],'exhaust').scale(2),224,231)
    text(board,'CATCH / OPEN TO CLOSED',224,304,CREAM)
    board.rect(223,312,208,49,SKY)
    for i in range(2):
        board.blit(display(arms(bool(i)),True).scale(2),224+i*104,314)
        board.blit(display(arms(bool(i),True),True).scale(2),224+i*104,314)
    text(board,'THREE COLORS PER OBJECT / SEPARATE EXHAUST PALETTE',12,373,SAGE)
    board.rect(12,386,520,1,INK)
    for i,c in enumerate([DARK,INK,SKY,CREAM]):
        board.rect(12+i*28,398,22,14,c)
    for i,c in enumerate([ORANGE,LAVENDER,WHITE]): board.rect(132+i*18,398,14,14,c)
    text(board,'160 X 144 / RGB555 DISPLAY',202,402,CREAM)
    text(board,'SOURCE ART PREVIEW / NO GAME PHYSICS',12,422,SAGE)
    board.scale(2).save('previews/art-board.png')
    font=Canvas(16*8,3*8,T)
    chars='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/+-.: '
    for i,ch in enumerate(chars): text(font,ch,(i%16)*8,(i//16)*8,SRC[3])
    font.save('native/hud-font.png')
    manifest={
      'title':'Starship Catch - prototype art v2','status':'Standalone source art. Not registered or ROM-tested.',
      'source_sprite_palette':{'dark':'#071821','middle':'#86c06c','light':'#e0f8cf','key':'#65ff00'},
      'display_background_palette':['#%02x%02x%02x'%c[:3] for c in [DARK,INK,SKY,CREAM]],
      'display_sprite_palette':['transparent']+['#%02x%02x%02x'%c[:3] for c in [DARK,INK,CREAM]],
      'display_exhaust_palette':['transparent']+['#%02x%02x%02x'%c[:3] for c in [ORANGE,LAVENDER,WHITE]],
      'ship':{'file':'native/starship-tilts.png','frames':['lean-left-2','lean-left-1','upright','lean-right-1','lean-right-2'],
              'canvas':[16,48],'pivot':[8,24],'engine_anchor':[8,46],'catch_lugs':[[3,13],[12,13]],
              'hardware_objects_per_frame':6,'note':'Authored row offsets approximate tilt; no resampling.'},
      'exhaust':{'file':'native/exhaust.png','canvas':[16,32],'frame_ms':100,'anchor':[8,0]},
      'arms':{'canvas':[48,24],'frames':['open','closed'],'layer_order':['rear arms','ship','front arms'],
              'mockup_origin':[43,32],
              'integration':'Use tower-open-background or tower-closed-background with rear arm baked in. Overlay only foreground arm as a sparse metasprite, not both arm layers as full rectangular sprites.',
              'foreground_objects_per_frame':[5,6],
              'peak_scanline_estimate':8,
              'peak_scanline_note':'Up to six foreground arm objects plus two ship objects; exhaust sits below arms. Estimate assumes sparse 8x16 metasprites with vertical placement covering the full arm height and no other actors.'},
      'hud_font':{'file':'native/hud-font.png','cell':[8,8],'glyph':[3,5],'columns':16,'characters':chars},
      'analysis':stats,
      'import':'Tall ship and arm sheets need custom metasprite/state metadata; do not use the simple 16x16 directional profiles.',
      'preview':'APNG is a scripted source-art study, not an emulator capture or a physics simulation.',
      'reference_posts':['https://x.com/SpaceX/status/2122352509721190612','https://x.com/SpaceX/status/2121715216597827756'],
      'art_changes':'Wider stainless hull, tapered dark nose, swept flaps, long lavender/white plume, gray daylight coast, tower on left with right-facing horizontal catch arms.',
      'grid_reference':'Initial generated chart retained as historical v1 reference only. Native v2 pixels explicitly authored in build_art.py.'
    }
    (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(stats,indent=2))


if __name__=='__main__':
    make_grid()
    build()
