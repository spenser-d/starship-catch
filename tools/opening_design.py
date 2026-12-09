"""Shared native Starship geometry for cinematic poses and flight hulls."""
import math

ANGLES=(-90,-78.75,-67.5,-56.25,-45,-33.75,-22.5,-11.25,0)

def poly(out,vertices,c):
    for y in range(max(0,min(v[1] for v in vertices)),min(out.h-1,max(v[1] for v in vertices))+1):
        xs=[]
        for (x1,y1),(x2,y2) in zip(vertices,vertices[1:]+vertices[:1]):
            if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            lo,hi=math.ceil(xs[i]),math.floor(xs[i+1])
            out.rect(lo,y,hi-lo+1,1,c)

def hull(Canvas,SRC,pose=8,game=False):
    out=Canvas(16 if game else 48,48)
    cx,cy=(8,24) if game else (24,24)
    angle=math.radians(ANGLES[pose]); co,si=math.cos(angle),math.sin(angle)
    def points(vertices):
        return [(round(cx+x*co-y*si),round(cy+x*si+y*co)) for x,y in vertices]
    # Independent whole-cell polygons, with the same contours in every pose.
    for vertices in [
      [(-3,-16),(-6,-12),(-6,-9),(-3,-11)],
      [(3,-16),(6,-12),(6,-9),(3,-11)],
      [(-3,9),(-6,15),(-6,20),(-3,19)],
      [(3,9),(6,15),(6,20),(3,19)]]:
        poly(out,points(vertices),SRC[0])
    poly(out,points([(0,-22),(-2,-18),(-4,-12),(-4,20),(3,20),(3,-12),(2,-18)]),SRC[0])
    poly(out,points([(-3,-12),(-3,19),(-1,19),(-1,-17)]),SRC[2])
    poly(out,points([(0,-20),(0,19),(2,19),(2,-12),(1,-18)]),SRC[3])
    for y in (-2,7,15):
        a,b=points([(-3,y),(2,y)]); out.line(*a,*b,SRC[0])
    a,b=points([(-3,20),(2,20)]); out.line(*a,*b,SRC[2])
    # Small silver outer edges on the swept aft surfaces.
    for x in (-6,5):
        a,b=points([(x,15),(x,19)]); out.line(*a,*b,SRC[2])
    if game:
        # Preserve the exact gameplay catch anchors.
        out.dot(3,13,SRC[3]);out.dot(12,13,SRC[3])
    return out

def engine_offset(pose):
    angle=math.radians(ANGLES[pose])
    return round(-21*math.sin(angle)),round(21*math.cos(angle))

def plume(Canvas,SRC,pose=8,flicker=0):
    out=Canvas(48,48); angle=math.radians(ANGLES[pose]);co,si=math.cos(angle),math.sin(angle)
    def points(vertices):
        return [(round(24+x*co-y*si),round(24+x*si+y*co)) for x,y in vertices]
    length=18 if flicker else 21
    poly(out,points([(-2,0),(-1,10),(0,length),(2,8),(2,0)]),SRC[2])
    poly(out,points([(-1,0),(0,length-2),(1,7),(1,0)]),SRC[3])
    return out
