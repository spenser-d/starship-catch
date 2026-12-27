"""Shared native Starship geometry for cinematic poses and flight hulls."""
import math

# Keep angular spacing constant through the orbit-to-entry camera cut.
ORBIT_END=12
ENTRY_STEPS=12
ANGLES=tuple(-90+45*i/ORBIT_END for i in range(ORBIT_END))+tuple(
    -45+45*i/ENTRY_STEPS for i in range(ENTRY_STEPS+1))

def poly(out,vertices,c):
    for y in range(max(0,min(v[1] for v in vertices)),min(out.h-1,max(v[1] for v in vertices))+1):
        xs=[]
        for (x1,y1),(x2,y2) in zip(vertices,vertices[1:]+vertices[:1]):
            if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            lo,hi=math.ceil(xs[i]),math.floor(xs[i+1])
            out.rect(lo,y,hi-lo+1,1,c)


# The lugs and engine bells stay fixed relative to the gameplay pivot.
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

FLAP_WIDTHS = {
    -2: ((0,1,1,0), (0,0,1,1,1,1,1,1,1,1,1,1)),
    -1: ((1,1,2,1), (0,1,1,2,2,2,2,2,2,2,2,1)),
     1: ((1,2,3,3), (1,2,2,3,3,3,3,3,3,3,3,2)),
     2: ((2,3,4,3), (1,2,3,3,4,4,4,4,4,4,4,3)),
}

def hull(Canvas,SRC,pose=len(ANGLES)-1,game=False,tilt=0):
    """Rasterize a solid ship in local coordinates around its center of mass."""
    out=Canvas(16 if game else 48,48)
    if game:
        # Banking an eight-pixel cylinder a few degrees breaks the straight
        # reflection. Articulate the flaps around the same rigid hull.
        assert len(HULL)==48 and all(len(row)==16 for row in HULL)
        colors={'#':SRC[0],'+':SRC[2],'*':SRC[3]}
        for y,row in enumerate(HULL):
            for x,ch in enumerate(row):
                if ch in colors:out.dot(x,y,colors[ch])
        if tilt:
            # Width outside the hinge at each row, from tucked to extended.
            # The leading flaps tuck in while the opposite pair opens.
            for side in (-1,1):
                front,aft=FLAP_WIDTHS[-side*tilt]
                for start,widths in ((7,front),(33,aft)):
                    for y,width in enumerate(widths,start):
                        for i in range(4):
                            x=12+i if side>0 else 3-i
                            lit=side>0 and (y==8 or 34<=y<=42) and i<width-1
                            out.dot(x,y,SRC[2 if lit else 0] if i<width else (0,0,0,0))
        return out

    # The larger cinematic poses need a continuous rotating silhouette.
    angle=math.radians(ANGLES[pose])
    co,si=math.cos(angle),math.sin(angle)
    cx=out.w/2-.5
    for y in range(48):
        for x in range(out.w):
            u=(x-cx)*co+(y-23.5)*si
            v=24-(x-cx)*si+(y-23.5)*co
            if not 1<=v<46:continue
            a=abs(u)
            radius=min(4, .55+.67*(v-1))
            # Swept fore and aft flaps overlap the pressure hull by a pixel.
            fore=4<=v<11 and a<=min(6,2.2+.88*(v-4)) and v<=9+.34*a
            aft=31<=v<45 and a<=min(6,2.8+.78*(v-31))
            if v>=45:
                if a<3.7:out.dot(x,y,SRC[0])
                continue
            if a<=radius:
                shade=2 if -1<=u<radius-.85 and v<44 else 0
            elif fore or aft:
                shade=2 if u>0 and 4.4<u<5.3 and 36<v<43 else 0
            elif 13<=v<14 and a<5:
                shade=0
            else:
                continue
            out.dot(x,y,SRC[shade])

    # Draw seams and the sunlit steel as continuous strokes. Sampling
    # one-pixel marks from an upright raster creates gaps at oblique angles.
    def at(u,v):
        return round(cx+u*co-(v-24)*si),round(23.5+u*si+(v-24)*co)
    def stroke(a,b,shade):
        out.line(*at(*a),*at(*b),SRC[shade])
    for v in (14,32,41):stroke((-1.4,v),(2.2,v),2)
    stroke((4.7,36),(4.7,42),2)
    stroke((3.5,7.5),(4.5,9),2)
    stroke((.5,4),(.5,43),3)
    # Validate the opaque silhouette and the narrow reflection separately.
    # A one-pixel diagonal counts as connected on this pixel grid.
    for name,visible in [('hull',lambda c:c[3]),('reflection',lambda c:c==SRC[3])]:
        pixels={(i%out.w,i//out.w) for i,c in enumerate(out.p) if visible(c)}
        assert pixels, (name,pose,tilt)
        stack=[pixels.pop()]
        while stack:
            x,y=stack.pop()
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    point=x+dx,y+dy
                    if point in pixels:
                        pixels.remove(point)
                        stack.append(point)
        assert not pixels, ('disconnected',name,pose,tilt)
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
