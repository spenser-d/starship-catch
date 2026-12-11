"""Native closing-arm cels, preserving the catch anchors."""
from pathlib import Path
from PIL import Image
from build_art import Canvas, SRC, T, base, crop, display, arms as legacy_arms
from build_hud import FONT

ROOT=Path(__file__).resolve().parents[1]
FRONT_ENDS=(21,23,25,28,30,33,35,37,39)
FRONT_Y=(20,19,18,17,16,15,14,13,13)
REAR_ENDS=(47,46,45,44,43,42,41,40,39)
REAR_Y=(0,1,2,2,3,3,4,4,5)
STAGES=9

def arms(stage,front=True):
    if stage==STAGES-1 and not front:return legacy_arms(3,False)
    out=Canvas(48,24)
    end=(FRONT_ENDS if front else REAR_ENDS)[stage]
    tip=(FRONT_Y if front else REAR_Y)[stage]
    if front:
        for x in range(end+1):
            y=13+round((tip-13)*x/end)
            out.rect(x,y,1,4,SRC[0])
            if x>1:out.dot(x,y,SRC[3]);out.dot(x,y+1,SRC[2])
            if x%7==4:out.dot(x,y+1,SRC[0])
        # Repeated open truss bays share patterns across closure stages.
        # Stay inside the same single 8x16 scanline band as the old rail.
        for x in range(4,end-3,6):
            y=13+round((tip-13)*x/end)
            depth=min(6,22-y)
            if depth>=4:
                out.rect(x,y+2,6,depth-2,T)
                out.rect(x,y+1,1,depth,SRC[0])
                out.line(x,y+1,x+5,y+depth,SRC[0])
                out.rect(x,y+depth,6,1,SRC[0])
        out.rect(end-2,tip-2,4,min(24-tip+2,9),SRC[0])
        out.rect(end-1,tip-2,3,1,SRC[3])
        out.rect(end-1,tip-1,2,3,SRC[3])
    else:
        # The rear root is baked behind the ship; animate its distal segment.
        out=legacy_arms(0,False)
        out.rect(32,0,16,16,T)
        for x in range(32,end+1):
            y=6+round((tip-6)*(x-32)/max(1,end-32))
            out.rect(x,y,1,3,SRC[0]);out.dot(x,y,SRC[3])
        out.rect(end-1,tip,3,4,SRC[0])
        out.rect(end,tip,2,3,SRC[3])
    return out

def build():
    mist=Canvas(32,16)
    for x,y,w,c in [(1,4,29,2),(5,3,18,3),(10,2,6,3),(20,5,12,3),
                    (4,6,12,2),(8,6,5,3),(12,7,12,0),(0,5,5,3),(22,2,6,2)]:
        mist.rect(x,y,w,1,SRC[c])
    base.chromakey(mist).save('assets/sprites/mist.png')
    # Separate pinned text and arrow share one compact, stationary card.
    # The arrow's right-facing frame uses metadata flipX, with no extra pixels.
    tag=Canvas(32,16);tag.rect(0,0,32,10,SRC[0]);tag.rect(0,9,32,1,SRC[2])
    for i,ch in enumerate('TOWER'):
        for y,row in enumerate(FONT[ch].split('/')):
            for x,bit in enumerate(row):
                if bit=='1':tag.dot(1+i*6+x,1+y,SRC[3])
    arrow=Canvas(8,16);arrow.rect(0,0,8,10,SRC[0]);arrow.rect(0,9,8,1,SRC[2])
    for y,row in enumerate(FONT['<'].split('/')):
        for x,bit in enumerate(row):
            if bit=='1':arrow.dot(1+x,1+y,SRC[3])
    base.chromakey(tag).save('assets/sprites/tower_tag.png')
    base.chromakey(arrow).save('assets/sprites/tower_arrow.png')
    # Two distinct flicker cels per engine stage keep the same12-frame timing
    # and nozzle roots, with enough OBJ space for the nine arm poses.
    exhaust_path=ROOT/'assets/sprites/exhaust.png'
    exhaust=Image.open(exhaust_path).convert('RGBA')
    reduced=Image.new('RGBA',exhaust.size)
    for engine in range(3):
        for f in range(4):
            src=(engine*4+f%2)*16
            reduced.paste(exhaust.crop((src,0,src+16,32)),((engine*4+f)*16,0))
    reduced.save(exhaust_path)
    for name,width,frames in [
        ('arms',48,[arms(s) for s in range(STAGES)]),
        ('rear_tip',16,[crop(arms(s,False),32,0,16,16) for s in range(STAGES)])]:
        sheet=base.horizontal(frames)
        base.chromakey(sheet).save('assets/sprites/'+name+'.png')
        reflected=Canvas(sheet.w,sheet.h)
        for f in range(STAGES):
            cel=crop(sheet,f*width,0,width,sheet.h)
            for y in range(cel.h):
                for x in range(width):reflected.dot(f*width+x,y,cel.p[y*width+width-1-x])
        base.chromakey(reflected).save('assets/sprites/'+name+'_right.png')
    board=Canvas(9*64,56,base.DARK)
    for s in range(STAGES):
        board.blit(display(arms(s,False),True),s*64+8,8)
        board.blit(display(arms(s),True),s*64+8,8)
    board.scale(3).save('art-source/previews/closing-arms-nine-poses.png')

if __name__=='__main__':build()
