"""Native coastal scenery using the supplied v3.2 contours and shore design."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from PIL import Image
from build_art import Canvas, SRC, T, arms
from world import TOWER_OFFSET, WORLD_HEIGHT
from opening_design import poly

ROOT = Path(__file__).resolve().parents[1]

def variations(t):
    rows=[t[y:y+8] for y in range(0,64,8)]
    for order in (rows,rows[::-1]):
        yield b''.join(order)
        yield b''.join(r[::-1] for r in order)

def fit_patterns(im, limit, protected_rows=0, important=()):
    """Share similar 2bpp cells. Reflections cost no patterns in CGB mode."""
    import numpy as np
    index={color:i for i,color in enumerate(SRC)}
    data=bytes(index[c] for c in im.p)
    raw=[b''.join(data[j:j+8] for j in range(i,i+8*160,160))
         for y in range(0,im.h,8) for i in range(y*160,y*160+160,8)]
    cells=[min(variations(t)) for t in raw]
    counts=Counter(cells)
    keys=list(counts)
    locked=set(cells[:20*protected_rows]) | {cells[i] for i in important}
    assert len(locked)<=limit
    bank=np.frombuffer(b''.join(v for t in keys for v in variations(t)),dtype=np.uint8).astype(np.float32).reshape(-1,64)
    lengths=(bank*bank).sum(axis=1)
    dist=(lengths[::4,None]+lengths[None,:]-2*(bank[::4]@bank.T)).reshape(len(keys),-1,4)
    flip=dist.argmin(axis=2)
    cost=dist.min(axis=2)
    np.fill_diagonal(cost,np.inf)
    for i,t in enumerate(keys):
        if t in locked:cost[i,:]=np.inf
    freq=np.array([counts[t] for t in keys])
    parent=list(range(len(keys)))
    for _ in range(len(keys)-limit):
        i=int((cost.min(axis=1)*freq).argmin())
        j=int(cost[i].argmin())
        parent[i]=j
        freq[j]+=freq[i]
        cost[i,:]=cost[:,i]=np.inf
    lookup={k:i for i,k in enumerate(keys)}
    for idx,(src,t) in enumerate(zip(raw,cells)):
        i=lookup[t]
        j=i
        while parent[j]!=j:j=parent[j]
        if j==i:continue
        orientation=list(variations(t)).index(src)^int(flip[i,j])
        dest=list(variations(keys[j]))[orientation]
        for k,c in enumerate(dest):
            im.dot(idx%20*8+k%8,idx//20*8+k//8,SRC[c])
    return im

@lru_cache(None)
def flight_plate():
    plate=Image.open(ROOT/'art-source/opening-keyframes/native/opening_flight-source.png').convert('RGBA')
    native=Canvas(160,144)
    native.p=list(plate.getdata())
    return fit_patterns(native,124)

def cloud(im,x,y,w,h,bright=True):
    p=SRC
    # Irregular connected banks. Top and lower contours vary independently.
    def points(coords): return [(x+round(u*w/64),y+round(v*h/12)) for u,v in coords]
    poly(im,points([(0,6),(5,5),(8,3),(14,4),(18,1),(25,2),(30,0),
      (36,3),(43,2),(49,5),(56,4),(64,7),(60,9),(55,10),(47,9),
      (40,11),(34,9),(26,10),(20,8),(13,10),(7,8),(0,9)]),p[2])
    poly(im,points([(2,8),(9,7),(14,8),(22,6),(30,7),(36,6),(43,8),
      (50,7),(59,8),(63,8),(55,10),(47,9),(40,11),(34,9),(26,10),
      (20,8),(13,10),(7,8)]),p[0])
    if bright:
        poly(im,points([(10,4),(17,4),(19,2),(24,3),(28,2),(34,4),
           (31,5),(25,4),(21,5),(16,5)]),p[3])
        poly(im,points([(39,4),(43,3),(47,5),(53,5),(49,6),(43,5)]),p[3])

def coast(im,top):
    # Spray, glints, dune edge and puddles move up above the instrument panel.
    def rect(x,y,w,h,c):
        im.rect(x,y+top,w,h,SRC[c])
    def line(x,y,u,v,c):
        im.line(x,y+top,u,v+top,SRC[c])
    rect(0,80,160,64,1)
    rect(0,80,160,1,2)
    for x,y,w in [(3,82,12),(15,85,6),(57,82,10),(91,84,14),(110,81,5),
                  (138,86,6),(55,96,10),(73,100,5),(104,93,11),(12,93,8),(64,110,14)]:
        rect(x,y,w,1,3)
    for x,y,w in [(0,88,25),(26,91,14),(99,87,11),(75,92,28),(144,98,18),
                  (40,101,17),(107,103,20),(78,111,32),(4,110,22)]:
        for j,k in enumerate((2,1,0,-1,3,9)):
            rect(x+k*2,y+j,max(1,w-k*3),1,0)
        rect(x+4,y,w//2,1,2)
    for j in range(56):
        x=148-j*3+(0,0,1,1,1,4,4,6,7,7,5,4,2,2,1,1)[j%16]
        rect(x,88+j,170-x,1,0);rect(x,88+j,5,1,2)
        if j>=13:
            rect(203-3*j,88+j,12,1,2);rect(203-3*j,88+j,2,1,3)
    for x in [132,136,141]:
        rect(x,89,3,7,0);rect(x,89,2,6,2);rect(x,89,1,6,3)
    rect(144,80,8,26,1)
    rect(148,69,3,34,0);rect(148,69,1,33,3);rect(147,68,5,2,0)
    # Leave daylight between the columns and the two planes of bracing.
    rect(24,16,24,128,1)
    for x in (24,35,41):
        rect(x,23,3,121,0);rect(x+1,24,1,120,2)
    for y in range(28,144,10):
        line(26,y,35,y+9,0);line(27,y,36,y+9,2);line(34,y,26,y+9,2)
        line(37,y,41,y+5,0);line(41,y+5,37,y+9,0)
        rect(24,y,20,2,0);rect(26,y,8,1,3)
    rect(24,22,24,6,0);rect(25,23,21,2,2);rect(25,22,22,1,3)
    for x in range(25,48,4):rect(x,20,1,3,0)
    rect(25,20,22,1,2);line(45,28,45,43,2)
    rect(35,42,13,19,0);rect(37,43,4,16,2);rect(41,43,1,16,3)
    for y in (42,51,59):rect(33,y,15,2,0);rect(34,y,11,1,3)
    line(46,60,56,46,0);line(47,60,57,46,0);line(47,60,64,51,0)
    for x,y in [(43,43),(46,58),(26,28),(35,78),(42,98)]:rect(x,y,2,1,3)
    rear=arms(0,False)
    rear.rect(32,0,16,16,T)
    im.blit(rear,43,top+32)

def flight():
    top=240+TOWER_OFFSET
    out=Canvas(160,WORLD_HEIGHT,SRC[1])
    # A single uninterrupted pan. The lower edge of the upper cloud deck
    # curls back into blue, then haze gathers toward the sea.
    out.blit(flight_plate(),0,0)
    for x in range(160):
        # Continue the cloud contours across the plate boundary. The
        # trailing shadow breaks into increasingly thin fingers of blue.
        depth=(12,10,8,6,3,1,0,0,0,1,2,5,9,10,8,7,6,4,2,1)[x//8]
        d=max(0,depth+(0,0,1,1,0,0,-1,-1)[x%8])
        for y in range(d):
            c=out.p[(143-y//2)*160+max(0,x-y)]
            out.dot(x,144+y,c if y<d-2 else SRC[1])
    cloud(out,66,145,82,13)
    cloud(out,86,177,83,14)
    cloud(out,-27,195,82,13)
    cloud(out,32,224,40,8,False)
    cloud(out,100,248,82,15)
    for x in range(160):
        edge=294+(0,1,2,3,4,6,7,6,5,4,4,3,2,1,0,-2,-3,-3,-4,-4)[x//8]
        edge+=(0,1,0,0,0,-1,0,0)[x%8]
        out.rect(x,edge,1,320-edge,SRC[0])
    cloud(out,-16,277,106,20)
    cloud(out,86,281,94,14)
    cloud(out,112,330,62,10)
    cloud(out,-24,355,86,16)
    cloud(out,65,377,43,9,False)
    cloud(out,98,399,81,16)
    for x,y,w,h in [(-27,0,122,26),(67,-11,122,28),(105,15,94,17),(-32,31,56,14),
                      (87,49,98,12),(-32,55,56,14),(45,67,77,8),(108,65,83,10)]:
        cloud(out,x,top+y,w,h)
    coast(out,top)
    # Lock the trusses, lift and both beams during pattern sharing.
    keep=[y*20+x for y in range(top//8+2,top//8+15) for x in (3,4,5,18)]
    keep.extend(y*20+x for y in range(top//8+4,top//8+8) for x in range(6,10))
    return fit_patterns(out,284,18,keep)
