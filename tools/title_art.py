"""Pixel lettering and the orbital illustration above the native selector."""
from build_art import Canvas, SRC
from daylight import close_ship
from build_hud import FONT

ROW_Y=(94,106,118)

# Squared counters and chamfered terminals. Each face is sheared one
# integer scanline at a time, then lit along its actual exposed edges.
LETTERS = {
    'S':('01111','11000','11000','01110','00011','00011','11110'),
    'T':('11111','11111','01110','01110','01110','01110','01110'),
    'A':('01110','11011','11011','11111','11111','11011','11011'),
    'R':('11110','11011','11011','11110','11100','11110','11011'),
    'H':('11011','11011','11011','11111','11111','11011','11011'),
    'I':('11',)*7,
    'P':('11110','11011','11011','11110','11000','11000','11000'),
    'C':('01111','11001','11000','11000','11000','11001','01111'),
}

def word(out,text,x,y,scale,height):
    face=set()
    for ch in text:
        rows=LETTERS[ch]
        for j in range(height):
            row=rows[j*7//height]
            for i,bit in enumerate(row):
                if bit=='1':
                    for k in range(scale):
                        face.add((x+scale*i+(height-j-1)//4+k,y+j))
        x+=scale*len(rows[0])+2
    for dx,dy,c in [(0,3,1),(-1,2,1),(0,1,0),(1,1,0)]:
        for u,v in face:out.dot(u+dx,v+dy,SRC[c])
    for u,v in face:
        c=3 if v-y<height//2 or (u,v-1) not in face else 2
        if (u,v+1) not in face:c=2
        out.dot(u,v,SRC[c])

def starship(out):
    """Project the catch scene's neutral hull onto the title diagonal."""
    body = close_ship(0)
    nose_x, nose_y = 154, 4
    axis = body.w // 2
    for y in range(nose_y, 64):
        for x in range(96, out.w):
            # Inverse 45-degree projection, with the dark side facing Earth.
            dx, dy = x - nose_x, y - nose_y
            u, v = axis + dx + dy, dy - dx
            if not 0 <= u < body.w or v < 0:
                continue
            if v >= 90:
                # Three cores merge into a single tapered exhaust.
                d = v - 90
                if abs(u - axis) > (27 - d) // 4:
                    continue
                if d < 5:
                    hot = u in (12, 13, 16, 17, 20, 21)
                else:
                    hot = abs(u - axis) <= (19 - d) // 4
                out.dot(x, y, SRC[3 if hot else 2])
                continue

            c = body.p[v * body.w + u]
            if not c[3]:
                continue
            # Against space the black silhouette needs a rim on the far side.
            if c == SRC[0]:
                edge = u == body.w - 1 or not body.p[v * body.w + u + 1][3]
                c = SRC[2 if u >= axis and edge else 1]
            # Group the two thin glints into one continuous diagonal reflection.
            if u == axis and v < 8:
                c = SRC[3]
            if 10 <= v < 87:
                if u == axis:
                    c = SRC[2]
                if u in (13, 14):
                    c = SRC[3]
            if v in (21, 22, 69, 70, 85, 86) and 9 <= u <= 21:
                c = SRC[2 if u < axis else 1]
            if 24 <= u < 28 and 70 <= v < 88:
                c = SRC[0 if u == 24 else 1]
            if 9 <= u <= 22 and v >= 88:
                c = SRC[0]
            out.dot(x, y, c)


def title():
    out=Canvas(160,144,SRC[0])
    for x,y,r in [(4,6,0),(21,4,0),(35,7,0),(65,4,1),(85,6,0),(98,15,0),
                  (12,33,0),(88,34,0),(5,48,0),(46,62,0),(82,64,0),
                  (102,5,0),(111,11,2),(132,4,0),(152,31,1),(144,54,0),
                  (113,60,1),(128,55,0),(129,44,0),(9,70,1),(31,67,0),
                  (54,65,0),(94,56,0),(101,31,0),(121,22,0),(141,60,0)]:
        out.rect(x-r,y,2*r+1,1,SRC[1])
        out.rect(x,y-r,1,2*r+1,SRC[2]);out.dot(x,y,SRC[3])
    # Speed trails stop at the left edge of each word.
    for y,w in [(15,7),(18,5),(24,4),(39,11),(42,8),(49,7),(52,6)]:
        out.rect(0,y,w,1,SRC[2 if y%2 else 1])
    word(out,'STARSHIP',4,10,2,17)
    word(out,'CATCH',6,35,3,23)
    starship(out)
    # Atmospheric limb, ocean and small cloud systems.
    for x in range(160):
        h=66+((x-84)**2//346)
        out.rect(x,h,1,144-h,SRC[1])
        out.rect(x,h,1,3,SRC[2]);out.dot(x,h,SRC[3])
    for x,y,w in [(40,78,19),(58,74,18),(75,72,12),(105,75,18),(119,78,13),
                  (8,85,20),(29,82,14),(44,85,12),(62,81,24),(91,83,12),
                  (104,86,14),(129,83,11),(145,86,10)]:
        out.rect(x,y,w,1,SRC[2]);out.rect(x+4,y-1,w//2,1,SRC[2])
        out.rect(x+3,y,w//2,1,SRC[3])
    # The static menu is part of the title map. Only the little ship moves.
    def legend(label,x,y,c):
        for i,ch in enumerate(label):
            for dy,row in enumerate(FONT[ch].split('/')):
                for dx,bit in enumerate(row):
                    if bit=='1':out.dot(x+7*i+dx,y+dy,SRC[c])
    out.rect(0,88,160,56,SRC[0])
    out.rect(0,88,160,1,SRC[2])
    for y,mode,detail in zip(ROW_Y,('NORMAL','HARD','HOW TO FLY'),('AUTO','PRECISE','')):
        legend(mode,33,y,3)
        if detail:
            legend(detail,89,y,2)
            out.rect(80,y+3,4,1,SRC[1])
    out.rect(12,128,136,1,SRC[1])
    legend('START / A',20,133,3)
    legend('SELECT',102,133,2)
    for dy in range(-3,4):
        out.rect(89-abs(dy),136+dy,2,1,SRC[2])
    return out

def cursor():
    im=Canvas(16,16)
    for y,s in enumerate(('     ++','     #+++','  **#######','+***##########',
                          '  **#######','     #+++','     ++')):
        for x,ch in enumerate(s):
            if ch!=' ':im.dot(x,y,SRC[{'+':0,'*':2,'#':3}[ch]])
    return im
