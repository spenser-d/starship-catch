"""Catch site in final-flight screen pixels. The detail camera is a 2x inset."""
from build_art import Canvas, SRC, T, arms
from world import DETAIL_X, DETAIL_Y, HORIZON

def tower(close=False):
    """Draw both native sizes from one truss and machinery layout.

    Use the close camera's pixel grid for the thin rails and cables. Align
    structural members to even pixels so both scales share the same bays.
    """
    im = Canvas(160,144)
    def point(x,y):
        return (x,y) if close else (DETAIL_X+x//2,DETAIL_Y+y//2)
    def rect(x,y,w,h,c):
        a,b=point(x,y)
        u,v=point(x+w,y+h)
        im.rect(a,b,max(1,u-a),max(1,v-b),SRC[c])
    def line(x,y,u,v,c):im.line(*point(x,y),*point(u,v),SRC[c])

    # The near and far truss faces meet on the central silver column.
    for y in range(34,228,16):
        for x,u in ((16,34),(40,48)):
            line(x,y+2,u,y+15,0);line(x,y+15,u,y+2,0)
            if close:
                line(x+1,y+2,u+1,y+15,0);line(x+1,y+15,u+1,y+2,0)
                line(x,y+1,u,y+14,2)
        if close:
            rect(24,y,1,16,2);rect(30,y,1,16,0)
            for d in (4,8,12):rect(25,y+d,5,1,2)
    for x in (12,34,48):
        rect(x,10,6,218,0);rect(x+2,10,2,218,3)
        if close:rect(x+4,10,1,218,2)
    for y in range(34,228,16):
        rect(10,y,46,4,0);rect(12,y,40,2 if not close else 1,3)
        if close:
            for x in (18,30,42):rect(x,y+2,3,1,2)

    # Four uneven hoist housings, twin aerials and three drum stacks.
    for x,w,y in ((12,8,6),(22,8,8),(32,14,4),(48,6,6)):
        rect(x,y,w,12-y,0);rect(x,y,w-2,2,3);rect(x+2,y+2,2,9-y,2)
    for x,y in ((14,2),(30,0),(50,2)):rect(x,y,1,7,0)
    for x in (18,30,42):
        rect(x,14,10,16,0);rect(x+2,16,4,12,2);rect(x+2,16,1,8,3)
        rect(x,22,10,2,0)
    for y in (10,18,30):
        rect(10,y,46,4,0);rect(10,y,44,1,3)
        if close:
            for x in range(14,54,5):rect(x,y+1,1,2,2)
    for x in (54,57):rect(x,14,1,30,2)

    # Two levels of lift machinery on the last bay and the diagonal struts.
    for i in range(3):
        line(56+i,72,72+i,46,0);line(58,72+i,88,56+i,0)
    rect(36,42,24,32,0)
    for y in (42,56,70):
        rect(36,y,24,4,0);rect(36,y,22,2,3)
    for y in (46,60):
        rect(38,y,6,8,2);rect(40,y,1,8,3)
        rect(46,y,2,8,2);rect(52,y,4,8,2);rect(56,y,2,2,3)
        if close:
            for j in range(3):rect(50,y+2*j,4,1,0)
    if close:
        rect(50,42,65,4,0);rect(56,42,58,1,3)
        rect(62,56,9,4,0);line(53,79,76,57,2)
        for x in (57,61,65):
            rect(x,41,2,8,0);rect(x,42,1,4,3)
    else:
        rear=arms(0,False)
        rear.rect(32,0,16,16,T)
        im.blit(rear,43,32)
    return im


def shoreline():
    """Barrier islands, tidal flats and the winding inlet below the tower."""
    im=Canvas(160,144,SRC[1])
    def r(x,y,w,c):im.rect(x,y,w,1,SRC[c])
    # Patches of reflected sunlight on the open bay.
    r(0,HORIZON,160,3)
    for x in (0,48,64,104,128):
        r(x+2,HORIZON+3,5,3);r(x+9,HORIZON+6,3,3)
    # Each bank is defined by its two shorelines. Reuse a few tile-sized
    # contours so the coastline survives the flight pattern budget.
    for x,y,w in [(0,88,22),(48,90,21),(80,88,24),(132,88,32),(8,96,15),
                  (92,98,20),(104,80,32),(0,80,22),(52,84,13)]:
        for j,k in enumerate((4,0,2,7)):
            r(x+k,y+j,w-k,3 if j==0 else 0 if j==3 else 2)
    # Linked inlets through the green fringe of the bay. A shallow
    # headland sweeps inland, leaving an open channel by the launch site.
    for j in range(32):
        y=88+j
        x=(148,141,132,124,120,117,111,108,107,103,98,94,92,93,96,95)[j//2]-j%2*2
        r(x,y,160-x,2);r(x,y,2,3)
        if j>=8:
            bank=x+18+(0,0,1,3,5,6,4,3)[j%8]
            r(bank,y,14,1);r(bank-3,y,3,0)
    for j in range(24):
        y=96+j
        x=(12,24,40,52,67,73,68,63,59,65,75,78)[j//2]+j%2*2
        r(0,y,x,2);r(x,y,3,0)
        if j>=6:
            r(x-20,y,9,1);r(x-11,y,2,0)
    return im
