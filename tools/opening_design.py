"""Shared native Starship geometry for cinematic poses and flight hulls."""
import math

# Orbit has its own object bank. Entry reserves a smaller five-pose
# prefix which survives the seamless handoff to the flight scene.
ORBIT_END=12
ANGLES=tuple(-90+45*i/ORBIT_END for i in range(ORBIT_END+1))+(-33.75,-22.5,-11.25,0)

def poly(out,vertices,c):
    for y in range(max(0,min(v[1] for v in vertices)),min(out.h-1,max(v[1] for v in vertices))+1):
        xs=[]
        for (x1,y1),(x2,y2) in zip(vertices,vertices[1:]+vertices[:1]):
            if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            lo,hi=math.ceil(xs[i]),math.floor(xs[i+1])
            out.rect(lo,y,hi-lo+1,1,c)


# Each row is centred on the engine line. The top lugs, two clear jet rows
# and aft bell line are fixed relative to the gameplay pivot in all five leans.
HULL = [
    '................','.......##.......','......#++#......','......#+*#......',
    '.....##+*+#.....','.....##+*+#.....','....###+*++#....','...####+*++##...',
    '..#####+*++#+#..','..#####+*++###..','..##.##+*++#....','....###+*++#....',
    '....###+*++#....','...####+*++##...','....##+++++#....','....###+*++#....',
] + ['....###+*++#....']*16 + [
    '....##+++++#....','...####+*++##...','...####+*++#+#..','..#####+*++#+#..',
    '..#####+*++#+#..','..#####+*++#+#..','..#####+*++#+#..','..#####+*++#+#..',
    '..#####+*++#+#..','..####+++++#+#..','..#####+*++#+#..','..#####+*++###..',
    '..############..','....##+##+##....','................','................',
]

def hull(Canvas,SRC,pose=len(ANGLES)-1,game=False):
    # Sample from a common silhouette, so the flaps and steel bands don't
    # disconnect or change lengths as the ship rolls through the diagonal.
    assert len(HULL)==48 and all(len(row)==16 for row in HULL)
    out=Canvas(16 if game else 48,48)
    cx=out.w/2-0.5
    angle=math.radians(ANGLES[pose]); co,si=math.cos(angle),math.sin(angle)
    shades={'#':SRC[0],'+':SRC[2],'*':SRC[3]}
    for y in range(48):
        for x in range(out.w):
            u=round(7.5+(x-cx)*co+(y-23.5)*si)
            v=round(23.5-(x-cx)*si+(y-23.5)*co)
            if 0<=u<16 and 0<=v<48 and HULL[v][u]!='.':
                out.dot(x,y,shades[HULL[v][u]])
    return out

def engine_offset(pose):
    angle=math.radians(ANGLES[pose])
    return round(-21*math.sin(angle)),round(21*math.cos(angle))

def plume(Canvas,SRC,pose=len(ANGLES)-1,flicker=0):
    out=Canvas(48,48); angle=math.radians(ANGLES[pose]);co,si=math.cos(angle),math.sin(angle)
    def points(vertices):
        return [(round(24+x*co-y*si),round(24+x*si+y*co)) for x,y in vertices]
    length=18 if flicker else 21
    poly(out,points([(-4,0),(-2,8),(-3,12),(0,length),(2,12),(1,8),(3,0)]),SRC[2])
    poly(out,points([(-2,0),(-1,9),(0,length-3),(1,7),(1,0)]),SRC[3])
    return out
