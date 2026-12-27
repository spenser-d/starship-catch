"""Native close-up at the catch tower. The camera settles at world Y 240."""
from build_art import Canvas, SRC, base, mirror_x, display_bg
from opening_design import poly
from catch_site import tower
from world import DETAIL_X, DETAIL_Y
from color_config import PALETTES

# Offsets at the skirt, in cel order. The pivot stays on the capture rail.
SWING = (0, 1, 3, 2, -1, -2)

def plate(site):
    # Project the same sky and tidal flats under the detailed tower.
    from build_art import crop
    im=crop(site,DETAIL_X,DETAIL_Y,80,72).scale(2)
    # Replace the small steelwork without duplicating it under the grille.
    im.rect(8,0,48,144,SRC[1])
    im.rect(56,24,64,56,SRC[1])
    im.blit(tower(close=True),0,0)
    out=Canvas(160,384,SRC[1]);out.blit(im,0,240)
    return out

def close_ship(offset, daylight=False):
    body=Canvas(32,96)
    r=body.rect
    for j in range(89):
        w=(1,2,3,3,4,4,5,5,6,6,6,7,7,7,7,8)[min(j,15)]
        r(16-w,j,w*2,1,SRC[0])
        if j>1:r(17-w,j,max(1,w+2),1,SRC[2])
        if j>5:
            r(21-w,j,1,1,SRC[3])
            r(16,j,1,1,SRC[3])
        if j in (22,37,41,70,78,86):r(9,j,9,1,SRC[2])
    for y in (10,12,47,53,75):r(13,y,1,2,SRC[2])
    r(17,13,2,2,SRC[0]);r(15,63,2,2,SRC[0]);r(9,88,14,2,SRC[0])
    for x in (10,15,20):r(x,89,3,1,SRC[2])
    for a in (-1,1):
        def wing(vs,c):poly(body,[(16+a*x,y) for x,y in vs],SRC[c])
        wing([(5,6),(13,15),(13,20),(7,17)],0)
        wing([(7,60),(13,69),(13,91),(7,88)],0)
        if a==-1:
            wing([(7,9),(12,15),(12,17),(7,15)],2)
            wing([(9,65),(12,69),(12,89),(9,87)],2)
            r(4,71,1,15,SRC[3])
        else:r(27,72,1,16,SRC[2])
    if daylight:
        # Leave the title projection alone. Here a sliver of sky reflects
        # down the steel beside the dark heat shield.
        for y in range(15,88):
            r(14,y,4,1,SRC[0])
            r(11,y,1,1,SRC[3 if y not in (22,37,41,70,78,86) else 2])
            if y%8==3:r(14,y,1,1,SRC[2])
            if y<60 and y%12!=0:r(23,y,1,1,SRC[2])
        for y in (17,20,32,33,56,64,82):r(17,y,1,1,SRC[2])
    out=Canvas(32,96)
    for y in range(96):
        dx=round(offset*(y-26)/65)
        for x in range(32):out.dot(x+dx,y,body.p[y*32+x])
    return out

def girder():
    im=Canvas(48,16)
    for x in (0,11,22,33):
        im.rect(x,2,2,13,SRC[0])
        im.line(x,3,x+10,13,SRC[0]);im.line(x+1,3,x+11,13,SRC[0])
    im.rect(0,1,48,4,SRC[0]);im.rect(0,1,45,1,SRC[2])
    im.rect(0,13,48,2,SRC[0]);im.rect(44,1,4,14,SRC[0])
    im.rect(45,2,1,7,SRC[2])
    for x in (1,22,44):im.dot(x,2,SRC[3])
    for x in range(3,44,11):
        im.line(x,12,x+6,6,SRC[2])
        im.rect(x,3,5,1,SRC[2])
        im.rect(x+1,14,2,1,SRC[2])
    return im

def vapor(age):
    im=Canvas(24,16)
    for j in range(3):
        for x in range(2+j*3, min(24,12+age*5-j*2)):
            if age>=3 and (x*7+j)%5<age-2:continue
            y=9+j-x//6+(x+j*2+age)//4%2
            im.dot(x,y,SRC[0 if j==2 or age>3 else 2 if j else 3])
    for x in (8,14,19):
        im.dot(x,6-x//6,SRC[2])
    return im

def build(site):
    bodies=[close_ship(d,daylight=True) for d in SWING]
    for name,cels in [('catch_ship',bodies),('girder',[girder()]),
                      ('girder_right',[mirror_x(girder())]),
                      ('vapor',[vapor(i) for i in range(5)])]:
        base.chromakey(base.horizontal(cels)).save('assets/sprites/'+name+'.png')
    bg=plate(site)
    bg.save('assets/backgrounds/secured.png')
    right=mirror_x(bg)
    right.save('assets/backgrounds/secured_right.png')
    rendered=display_bg(bg,'secured')
    full=Canvas(160,384);full.blit(rendered,0,0)
    for im,x,y in [(bodies[0],82,260),(girder(),68,283)]:
        for i,c in enumerate(im.p):
            if not c[3]:continue
            key='catch_shadow' if im.w==32 and i%32>=16 else 'catch_steel'
            full.dot(x+i%im.w,y+i//im.w,base.rgba(PALETTES[key][{SRC[0]:3,SRC[2]:1,SRC[3]:0}[c]]))
    return bg,rendered,full
