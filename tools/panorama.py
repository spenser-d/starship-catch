"""Lower the camera over the live site's last 104 visible rows."""
from build_art import Canvas, SRC, mirror_x, display_bg, crop, ship, display
from catch_visuals import arms, STAGES
from world import PAD_Y, WIDE_Y


def panorama(site):
    im=Canvas(160,144,SRC[1])
    im.blit(crop(site,0,WIDE_Y,160,PAD_Y-WIDE_Y),0,0)
    def r(x,y,w,h,c):im.rect(x,y,w,h,SRC[c])
    def l(x,y,u,v,c):im.line(x,y,u,v,SRC[c])
    # The pad lies just below the flight instruments. The tower continues
    # down the first few rows before it seats in the concrete footing.
    y0=PAD_Y-WIDE_Y
    r(0,y0,160,40,2)
    r(0,y0,160,2,1);r(0,y0+2,160,1,3)
    # Continue the lattice into the same column grid over concrete.
    im.blit(crop(site,24,PAD_Y-8,24,8),24,y0)
    r(22,y0+8,28,5,0);r(22,y0+8,27,1,3)
    for j in range(5):
        l(39,116+j,159,136+j,3 if j in (0,4) else 1)
        l(33,115+j,0,132+j,3 if j in (0,4) else 1)
    for y in (118,135):
        r(18,y,110,2,0);r(18,y,108,1,3)
    for x,y,w,h in [(1,109,16,7),(55,108,18,7),(78,112,24,5),
                    (19,123,16,6),(89,123,23,7),(73,120,9,4),(43,128,23,6),
                    (57,138,40,6),(128,113,26,7)]:
        r(x+4,y+2,w,h,0);r(x,y,w,h,0);r(x,y,w,2,3);r(x,y+2,w//3,h-2,2)
        for i in range(2,w-1,4):r(x+i,y+3,1,h-4,1)
    for x,y in [(103,106),(110,105),(117,107),(124,106),(41,113),(48,112)]:
        r(x,y,6,12,0);r(x,y,4,10,2);r(x+1,y,2,10,3);r(x+1,y-1,4,2,3)
        r(x,y+6,5,1,1)
    return im


def build_panorama(site):
    bg=panorama(site)
    bg.save('assets/backgrounds/panorama.png')
    mirror_x(bg).save('assets/backgrounds/panorama_right.png')
    preview=display_bg(bg,'panorama')
    preview.blit(display(crop(arms(STAGES-1,False),32,0,16,16),True),75,32-WIDE_Y)
    preview.blit(display(ship(),True),60,32-WIDE_Y)
    preview.blit(display(arms(STAGES-1),True),43,32-WIDE_Y)
    preview.scale(3).save('art-source/previews/panorama-3x.png')
    return bg,preview
