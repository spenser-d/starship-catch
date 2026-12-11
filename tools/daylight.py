"""Native close-up at the catch tower. The camera settles at world Y 240."""
from build_art import Canvas, SRC, base, mirror_x, crop, display_bg
from build_hud import FONT
from opening_design import poly
from coastal_art import cloud
from color_config import PALETTES

# Offsets at the skirt, in cel order. The pivot stays on the capture rail.
SWING = (0, 1, 3, 2, -1, -2)

def plate():
    im=Canvas(160,144,SRC[1])
    def rect(x,y,w,h,c):im.rect(x,y,w,h,SRC[c])
    def line(x,y,u,v,c):im.line(x,y,u,v,SRC[c])
    for args in [(-32,49,40,20),(68,3,74,16),(112,11,81,19),
                 (120,56,62,11),(66,78,86,11),(102,98,101,17)]:
        cloud(im,*args)
    # The lattice continues behind the carriage. Light steel faces catch
    # the sun while the interior braces stay dark against the open sky.
    for x in (13,35,48):
        rect(x,10,5,110,0);rect(x+1,11,2,109,3);rect(x+3,10,1,109,2)
    for y in range(16,120,17):
        for x,u in [(17,34),(40,48)]:
            for j in range(2):
                line(x,y+j+1,u,y+15+j,0);line(x,y+j+15,u,y+j+1,0)
            line(x,y+1,u,y+15,2)
        rect(13,y,40,3,0);rect(15,y,36,1,3)
        for x in [19,31,42]:rect(x,y+2,3,1,3)
        rect(16,y+13,18,1,2)
    rect(12,8,52,8,0);rect(13,9,48,1,3)
    for x in range(36,62,3):rect(x,10,1,5,2)
    for x in range(13,62,5):rect(x,5,1,4,0)
    rect(13,5,50,1,0)
    for x in (56,61):rect(x,16,1,29,2)
    # Lower platform and rear beam, both behind the live hull.
    rect(39,99,53,6,0);rect(40,99,50,1,3)
    line(50,115,77,104,0);line(49,117,77,105,0)
    for x in range(51,90,4):rect(x,96,1,4,2);rect(x,101,2,2,3)
    rect(50,96,40,1,2);rect(50,42,65,4,0);rect(56,42,58,1,3)
    rect(37,43,22,32,0);rect(40,44,6,29,2);rect(48,43,2,30,3)
    for y in (44,57,71):
        rect(36,y,22,3,0);rect(37,y,20,1,3)
    for i in range(3):
        line(57+i,73,72+i,47,0);line(58,72+i,88,56+i,0)
    rect(57,44,12,4,0);rect(57,44,12,1,3)
    line(57,46,67,56,0);rect(58,56,11,2,0)
    for x,y in [(43,46),(51,58),(44,69)]:
        rect(x-2,y,5,1,2);rect(x,y-1,1,3,3)
    rect(0,120,160,24,0);rect(0,120,160,1,2)
    for i,ch in enumerate('SHIP SECURED'):
        for y,row in enumerate(FONT[ch].split('/')):
            for x,bit in enumerate(row):
                if bit=='1':im.dot(34+8*i+x,129+y,SRC[3])
    for x in (15,132):
        rect(x,132,12,1,2);rect(x+2,131,8,1,2)
    out=Canvas(160,384,SRC[1]);out.blit(im,0,240)
    return out

def close_ship(offset):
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
    return im

def vapor(age):
    im=Canvas(24,16)
    for i,(x,y,r) in enumerate([(4,10,3),(8,8,4),(13,9,3),(17,6,3),(20,6,2)]):
        radius=max(1,r-abs(age-2))
        if (age==0 and i>2) or (age>3 and i%2):continue
        for dy in range(-radius,radius+1):
            half=radius-int(abs(dy)*0.7)
            im.rect(x-half,y+dy-i*age//5,half*2+1,1,
                    SRC[0 if age>=4 or dy>0 else 2 if age>2 or dy==0 else 3])
    for j in range(age+1):
        im.dot(3+4*j,13-age-j,SRC[2 if age<4 else 0])
    return im

def build():
    bodies=[close_ship(d) for d in SWING]
    for name,cels in [('catch_ship',bodies),('girder',[girder()]),
                      ('girder_right',[mirror_x(girder())]),
                      ('vapor',[vapor(i) for i in range(5)])]:
        base.chromakey(base.horizontal(cels)).save('assets/sprites/'+name+'.png')
    bg=plate()
    bg.save('assets/backgrounds/secured.png')
    right=mirror_x(bg)
    # The caption reads left to right from either camera.
    right.blit(crop(bg,0,360,160,24),0,360)
    right.save('assets/backgrounds/secured_right.png')
    rendered=display_bg(bg,'secured')
    full=Canvas(160,384);full.blit(rendered,0,0)
    for im,x,y in [(bodies[0],82,260),(girder(),68,283)]:
        for i,c in enumerate(im.p):
            if not c[3]:continue
            key='catch_shadow' if im.w==32 and i%32>=16 else 'catch_steel'
            full.dot(x+i%im.w,y+i//im.w,base.rgba(PALETTES[key][{SRC[0]:3,SRC[2]:1,SRC[3]:0}[c]]))
    return bg,rendered,full
