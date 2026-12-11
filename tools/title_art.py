"""Pixel lettering and the orbital illustration above the native selector."""
from build_art import Canvas, SRC
from opening_design import poly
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

def title():
    out=Canvas(160,144,SRC[0])
    def shape(points,c):
        poly(out,points,SRC[c])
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
    # A larger steel ship clear of the type. Hard edges and reflected blue
    # on the heat-shield side read even with three opaque hues per cell.
    shape([(111,43),(121,49),(96,64),(102,55),(98,56)],1)
    shape([(111,44),(119,48),(99,61)],2)
    shape([(112,44),(117,47),(102,58)],3)
    shape([(134,17),(130,11),(123,7),(123,17),(128,24)],1)
    shape([(132,19),(125,11),(125,17),(128,22)],2)
    shape([(140,22),(151,24),(153,30),(142,29),(135,27)],1)
    shape([(142,24),(150,25),(151,27),(139,26)],2)
    shape([(119,27),(102,27),(98,33),(112,38)],1)
    shape([(117,28),(103,28),(100,32),(110,34)],2)
    shape([(116,29),(103,29),(101,31),(112,31)],3)
    shape([(128,37),(131,54),(124,58),(119,46)],1)
    shape([(126,39),(129,53),(126,55),(121,46)],2)
    shape([(107,40),(132,14),(142,9),(153,6),(149,15),(143,24),(119,50)],1)
    shape([(107,39),(132,14),(142,9),(153,6),(144,19),(117,48)],2)
    shape([(110,39),(133,14),(143,9),(151,7),(136,19),(114,43)],3)
    for x,y in [(112,35),(119,28),(133,14)]:
        out.line(x,y,x+11,y+10,SRC[1])
        out.line(x+1,y,x+7,y+5,SRC[3])
    out.line(107,40,118,50,SRC[0]);out.line(108,39,119,49,SRC[3])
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
