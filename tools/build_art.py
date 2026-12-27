"""Native, palette-safe art for Starship Catch.

The original v2 drawing data is retained in art-source/native_base.py. This
generator makes only project-owned PNGs and source previews, never .gbsres files.
"""
from pathlib import Path
import importlib.util
import json
from color_config import PALETTES, BACKGROUND_SLOTS, PANORAMA_SLOTS, SECURED_SLOTS, TITLE_SLOTS, SPRITE_SLOTS, tile_slots, check_palettes
from world import TOWER_OFFSET, WIDE_Y, PAD_Y

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('catch_native_base', ROOT/'art-source/native_base.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.ROOT = ROOT
Canvas, SRC, T = base.Canvas, base.SRC, base.T
KEY = base.rgba('65ff00')

def copy(im):
    out = Canvas(im.w, im.h); out.p = im.p[:]; return out

def mirror_x(im):
    """Exact native-cell reflection, preserving all authored colors/alpha."""
    out=Canvas(im.w,im.h)
    out.p=[im.p[y*im.w+im.w-1-x] for y in range(im.h) for x in range(im.w)]
    return out

def mirrored_tower_assets():
    # Read the existing approved source PNGs; never resample/repaint the scene.
    from PIL import Image
    for kind,names in [('backgrounds',('flight',)),('sprites',('arms','rear_tip'))]:
        for name in names:
            im=Image.open(ROOT/f'assets/{kind}/{name}.png').convert('RGBA')
            source=Canvas(im.width,im.height);source.p=list(im.getdata())
            if kind=='sprites':
                width=48 if name=='arms' else 16
                result=Canvas(source.w,source.h)
                for frame_x in range(0,source.w,width):
                    result.blit(mirror_x(crop(source,frame_x,0,width,source.h)),frame_x,0)
            else:result=mirror_x(source)
            result.save(f'assets/{kind}/{name}_right.png')

def crop(im, x, y, w, h):
    out = Canvas(w,h)
    for yy in range(h):
        for xx in range(w):
            if 0 <= x+xx < im.w and 0 <= y+yy < im.h:
                out.dot(xx,yy,im.p[(y+yy)*im.w+x+xx])
    return out

def label(im, s, x, y, color=3, scale=1):
    glyphs=Canvas(len(s)*4,5)
    base.text(glyphs,s,0,0,SRC[color])
    im.blit(glyphs.scale(scale),x,y)

def ship(tilt=0):
    """Preserve the established 16x48 silhouette and its catch anchors."""
    from opening_design import hull
    return hull(Canvas,SRC,game=True,tilt=tilt)

# Scene activation resets actors to frame zero. Index signed flap positions modulo five.
SHIP_TILTS=(0,1,2,-2,-1)
SHIP_POSE_NAMES=['upright','steer-right-1','steer-right-2','steer-left-2','steer-left-1']

def ship_frames():
    frames=[ship(t) for t in SHIP_TILTS]
    # Every steering and braking cel keeps the same eight-pixel core.
    for frame in frames:
        for y in range(48):
            core=slice(y*16+4,y*16+12)
            assert frame.p[core]==frames[0].p[core], ('steering hull moved',y)
    return frames

def landing_plume(frame, engines=3):
    """Separate nozzles, incandescent core, lavender shock cells and sparks."""
    out=Canvas(16,32)
    # Single burner fits one 8px column. Its metasprite places that
    # column four pixels to the right, directly under the center bell.
    beat=frame%2
    if engines==1:
        for y in range(25+beat*3):
            beat=0 if y<16 else frame%2
            radius=int(y<5 or (y+beat*2)%8 in (1,2,3))
            out.rect(3-radius,y,1+radius*2,1,SRC[2])
            if y<6 or (radius and y<20):out.dot(3,y,SRC[3])
        return out
    roots={3:(4,7,10),2:(5,10)}[engines]
    length={3:29,2:27}[engines]+beat*2
    for root in roots:
        for y in range(6):
            out.rect(root-1,y,3,1,SRC[0] if y<2 else SRC[2])
            out.dot(root,y,SRC[3])
    for y in range(4,length):
        beat=0 if y<16 else frame%2
        center=7+int(y>=13 and (y+beat*5)%11<5)
        flare=(y+beat*3)%9 in (4,5,6)
        radius=min(engines-1+int(flare), (length-y+1)//5)
        out.rect(center-radius,y,radius*2+1,1,SRC[2])
        if y<length-6 and (radius or y<9 or flare):
            core=max(0,radius-2+int(flare))
            out.rect(center-core,y,core*2+1,1,SRC[3])
        if y==9:
            out.dot(center-radius-2,y,SRC[0])
            out.dot(center+radius+2,y+3,SRC[3])
    out.dot(7,length,SRC[3])
    return out

def shutdown():
    """Cels 12..19. Two independent, ragged blooms peel off the tail."""
    frames=[]
    for length,age,drift in [(16,0,0),(14,1,0),(9,2,0),(4,3,1),
                             (0,4,2),(0,1,-1),(0,2,-2),(0,3,-3)]:
        im=Canvas(16,32)
        for y in range(length):
            im.dot(7,y,SRC[3 if y<length//2 else 2])
            if y%6==2:im.dot(6,y,SRC[2])
        if age:
            cy=3+2*age
            for x in range(-age-1,age+2):
                h=max(1,age+2-abs(x)+(x*7+age)%3-1)
                for dy in range(-h,min(h+1,16-cy)):
                    if age>=3 and (x*5+dy*3)%7<age-2:continue
                    hot=age<4 and abs(x)+abs(dy)<age+1
                    im.dot(7+drift+x,cy+dy,SRC[3 if hot else 0])
            im.dot(5+drift,cy+4,SRC[0])
        frames.append(im)
    return frames

def gimbal(frame,engines,travel):
    """Keep the ignition point fixed and deflect the plume below the bells."""
    out=Canvas(16,32)
    if engines:
        source=landing_plume(frame,engines)
        # The straight one-engine cel normally has a +4 object offset.
        center=4 if engines==1 else 0
        for y in range(32):
            shift=(travel*y+14)//29
            for x in range(16):
                pixel=source.p[y*16+x]
                if pixel!=T:
                    assert 0<=x+center+shift<16
                    out.dot(x+center+shift,y,pixel)
    else:
        # The D-pad alone commands a short steering burn at the center bell.
        for y in range(13+frame*2):
            x=7+(y+1)//3
            if y<4 or y in (7,8):
                out.rect(x-1,y,3,1,SRC[0 if y<2 else 2])
            out.dot(x,y,SRC[3 if y<10 else 2])
    return out

def exhaust_offset(cel):
    # The three- and one-engine roots are centered at x=7, so reflect them
    # through that pixel. The twin bells are centered halfway between 7 and 8.
    if 8<=cel<12:return 4
    if cel in (26,27,30,31,38,39,42,43,46,47):return -1
    return 0

def exhaust_frames():
    # 0..11 axial, 12..19 shutdown. Paired groups point right then left
    # so mirrored approaches can reuse horizontally flipped 8x16 tiles.
    frames=[landing_plume(f,n) for n in (3,2,1) for f in range(4)] + shutdown()
    for travel in (5,2,0):
        group=[gimbal(f,n,travel) for n in ((3,2,1) if travel else (0,)) for f in range(2)]
        frames+=group+[mirror_x(im) for im in group]
    assert len(frames)==48
    def roots(i):
        return {x+exhaust_offset(i) for x in range(16) if frames[i].p[x]!=T}
    for i in range(20,44):
        assert roots(i)==roots(((i-20)%6)//2*4), ('gimbal moved bells',i)

    return frames

ARM_FRONT_ENDS=(26,30,35,39)
ARM_REAR_ENDS=(44,42,40,39)

def arms(stage=0, front=True):
    """Readable perspective sweep; final capture geometry remains unchanged.

    The front tip sweeps13 pixels toward the ship while the rear tip sweeps5
    pixels toward it. Both retain their original48x24 canvas and source origin.
    """
    end=(ARM_FRONT_ENDS if front else ARM_REAR_ENDS)[stage]
    out=Canvas(48,24)
    if front:
        out.rect(0,13,end,4,SRC[0]); out.rect(2,14,end-4,1,SRC[2])
        out.rect(2,13,end-4,1,SRC[3]); out.rect(end-2,11,4,6,SRC[0])
        out.rect(end-1,11,3,1,SRC[3])
        # Sparse, repeated pin details and a bright end pad.
        for x in range(4,end-3,7): out.rect(x,14,1,2,SRC[0])
        out.dot(end,12,SRC[2])
        if stage<3:
            # Bright inset pads make motion read at160x144. These recolor only
            # existing tip pixels; the closed pose is left byte-for-byte intact.
            out.rect(end-1,12,2,3,SRC[3])
    else:
        out.rect(0,6,end,3,SRC[0]); out.rect(1,6,end-3,1,SRC[3])
        out.rect(end-1,5,3,4,SRC[0]); out.rect(end,5,2,1,SRC[2])
        out.line(1,22,20,9,SRC[0])
        if stage<3: out.rect(end,5,2,3,SRC[3])
    return out

def bananas():
    # Deliberately readable 8x8 silhouette: hooked crescent, dark stem, bright
    # inner flesh. Rotations are exact integer-cell transformations.
    rows=['.....00.','.....23.','.....23.','....233.','...2330.','.02330..','.2330...','..00....']
    upright=Canvas(8,8)
    cmap={'0':SRC[0],'2':SRC[2],'3':SRC[3]}
    for y,row in enumerate(rows):
        for x,ch in enumerate(row):
            if ch!='.': upright.dot(x,y,cmap[ch])
    frames=[upright]
    for _ in range(3):
        previous=frames[-1]; nxt=Canvas(8,8)
        for y in range(8):
            for x in range(8): nxt.dot(7-y,x,previous.p[y*8+x])
        frames.append(nxt)
    return frames

def tile_count(im):
    return len({tuple(im.p[(ty+y)*im.w+tx+x] for y in range(8) for x in range(8))
                for ty in range(0,im.h,8) for tx in range(0,im.w,8)})

def sparse_objects(im,fw,fh,source_y=0):
    counts=[]
    for fx in range(im.w//fw):
        n=0
        for y in range(source_y,fh,16):
            for x in range(0,fw,8):
                if any(im.p[(y+yy)*im.w+fx*fw+x+xx][3]
                       for yy in range(min(16,fh-y)) for xx in range(8)):
                    n+=1
        counts.append(n)
    return counts

def display_bg(im,name):
    """Render the same source indices+tile attributes used by the real compiler."""
    out=Canvas(im.w,im.h)
    slots=tile_slots(name,im.w//8,im.h//8)
    palettes=[[base.rgba(c) for c in PALETTES[n]] for n in
              (TITLE_SLOTS if name=='title' else PANORAMA_SLOTS if name.startswith('panorama') else SECURED_SLOTS if name.startswith('secured') else BACKGROUND_SLOTS)]
    indices={SRC[3]:0,SRC[2]:1,SRC[1]:2,SRC[0]:3}
    out.p=[palettes[slots[(i//im.w//8)*(im.w//8)+(i%im.w//8)]][indices[c]]
           for i,c in enumerate(im.p)]
    return out

def display(im,sprite=False,banana=False):
    name='sprite_banana' if banana else ('flight_jet' if sprite=='exhaust' else 'flight_steel')
    colors=PALETTES[name]
    table={SRC[0]:base.rgba(colors[3]),SRC[2]:base.rgba(colors[1]),SRC[3]:base.rgba(colors[0])}
    out=Canvas(im.w,im.h); out.p=[table.get(c,c) for c in im.p]; return out

def build():
    check_palettes()
    previous=ROOT/'art-source/previews/art-board.png'
    before=ROOT/'art-source/previews/before-gray-art-board.png'
    if previous.exists() and not before.exists(): before.write_bytes(previous.read_bytes())
    from coastal_art import flight
    from title_art import title, cursor
    base.chromakey(cursor()).save('assets/sprites/cursor.png')
    backgrounds={'flight':flight(),'title':title()}
    reindex_changes={}
    sprites={'ship':(base.horizontal(ship_frames()),16,48),
             'exhaust':(base.horizontal(exhaust_frames()),16,32),
             'arms':(base.horizontal([arms(t,True) for t in range(4)]),48,24),
             'rear_tip':(base.horizontal([crop(arms(t,False),32,0,16,16) for t in range(4)]),16,16),
             'bananas':(base.horizontal(bananas()),8,8)}
    report={'provenance':'Native authored source art; not a gameplay capture.',
            'palette_resource_colors':PALETTES,'background_slots':BACKGROUND_SLOTS,'title_slots':TITLE_SLOTS,
            'sprite_slots':SPRITE_SLOTS,'masked_source_reindex_counts':reindex_changes,
            'backgrounds':{},'sprites':{},
            'anchors':{'ship_pivot':[8,24],'ship_catch_lugs':[[3,13],[12,13]],
                       'exhaust_origin':[0,46],'world_ship_target':[72,272],
                       'world_arms_origin':[43,272],'world_rear_tip_origin':[75,272],
                       'world_ship_target_note':'Base art reference; live catches use the full receiving span'}}
    for name,im in backgrounds.items():
        assert set(im.p)<=set(SRC),name
        im.save('assets/backgrounds/'+name+'.png')
        slots=tile_slots(name,im.w//8,im.h//8)
        assert len(slots)==im.w*im.h//64 and all(0<=s<=7 for s in slots)
        report['backgrounds'][name]={'size':[im.w,im.h],'unique_tiles':tile_count(im),
              'palette_tile_counts':{str(s):slots.count(s) for s in sorted(set(slots))}}
        display_bg(im,name).scale(3).save('art-source/previews/'+name+'-3x.png')
    for name,(im,fw,fh) in sprites.items():
        assert set(im.p)<=set([T,SRC[0],SRC[2],SRC[3]]),name
        base.chromakey(im).save('assets/sprites/'+name+'.png')
        im.save('art-source/'+name+'-alpha.png')
        report['sprites'][name]={'size':[im.w,im.h],'frame':[fw,fh],
             'unique_tiles':tile_count(im),'sparse_8x16_objects':sparse_objects(im,fw,fh,8 if name=='arms' else 0),
             'object_source_y':8 if name=='arms' else 0}
        if name=='ship':
            report['sprites'][name].update(frame_count=5,frame_names=SHIP_POSE_NAMES)
            assert report['sprites'][name]['sparse_8x16_objects']==[6]*5
        if name=='exhaust':
            report['sprites'][name].update(frame_count=48,frame_groups={
                'axial':[0,11],'shutdown':[12,19],'steer_right':[20,25],
                'steer_left':[26,31],'trim_right':[32,37],'trim_left':[38,43],
                'short_right':[44,45],'short_left':[46,47]})
        if name=='arms':
            report['sprites'][name].update(frame_names=['open','closing-1','closing-2','closed'],
                reach_end_pixels=list(ARM_FRONT_ENDS),source_origin=[43,272],
                animation_note='Front tip sweeps13pixels; bright end pads show intermediate stages. Final closed pose unchanged.')
            assert report['sprites'][name]['sparse_8x16_objects']==[4,4,5,6]
        if name=='rear_tip':
            report['sprites'][name].update(frame_names=['open','closing-1','closing-2','closed'],
                full_arm_reach_end_pixels=list(ARM_REAR_ENDS),source_crop=[32,0,16,16],
                world_origin=[75,272],animation_note='Rear tip sweeps inward5pixels; all fourframes now use two objects.')
            assert report['sprites'][name]['sparse_8x16_objects']==[2]*4
        display(im,'exhaust' if name=='exhaust' else True,name=='bananas').scale(4).save('art-source/previews/'+name+'-4x.png')
    # Show the full hull and the actual engine pivot for each gimbal angle.
    contact=Canvas(160,268,base.DARK)
    plumes=exhaust_frames()
    for row,caption in enumerate(('THREE ENGINES','TWO ENGINES','ONE ENGINE')):
        y=row*90
        base.text(contact,caption,0,y,base.CREAM)
        for col,cel in enumerate((26+2*row,38+2*row,4*row,32+2*row,20+2*row)):
            x=8+col*32
            contact.blit(display(ship(),True),x,y+7)
            contact.blit(display(plumes[cel],'exhaust'),x+exhaust_offset(cel),y+53)
    contact.save('art-source/previews/gimbal-native.png')
    contact.scale(3).save('art-source/previews/gimbal-3x.png')
    from daylight import build as build_daylight
    site=crop(backgrounds['flight'],0,240+TOWER_OFFSET,160,144)
    secured,secured_display,final=build_daylight(site)
    secured_display.scale(3).save('art-source/previews/secured-3x.png')
    secured_slots=tile_slots('secured',20,48)
    assert set(secured.p)<=set(SRC)
    report['backgrounds']['secured']={'size':[160,384],'unique_tiles':tile_count(secured),
        'palette_tile_counts':{str(s):secured_slots.count(s) for s in sorted(set(secured_slots))},
        'palette_layout':'secured',
        'slots':SECURED_SLOTS,'layers':['daylight tower','rear girder','upper machinery'],
        'runtime_layers_required':['suspended 32x96 ship at catch offset','48x16 girder','two vapor actors'],
        'note':'No baked ship or foreground arm; legacy world_ship_target is an art reference, not a required landing point.'}
    from panorama import build_panorama
    wide,wide_display=build_panorama(site)
    report['backgrounds']['panorama']={'size':[wide.w,wide.h],'unique_tiles':tile_count(wide),
        'palette_layout':'panorama','slots':PANORAMA_SLOTS,
        'layers':['bay','tidal flats','tank farm','tower'],
        'runtime_layers_required':['rear arm tip','suspended flight ship','closed front arm']}
    # Compare actual RGB555 tile attributes as well as the 2bpp patterns.
    # The wide camera exposes the same site, 16px lower, on either side.
    for suffix in ('','_right'):
        flight_view=display_bg(mirror_x(backgrounds['flight']) if suffix else backgrounds['flight'],'flight'+suffix)
        wide_view=display_bg(mirror_x(wide) if suffix else wide,'panorama'+suffix)
        shared=PAD_Y-WIDE_Y
        assert crop(flight_view,0,240+TOWER_OFFSET+WIDE_Y,160,shared).p == wide_view.p[:160*shared]
    board=Canvas(496,352,base.DARK)
    board.blit(wide_display,336,168)
    board.blit(display_bg(backgrounds['title'],'title'),0,8)
    board.blit(crop(display_bg(backgrounds['flight'],'flight'),0,240+TOWER_OFFSET,160,144),168,8)
    board.blit(crop(secured_display,0,240,160,144),336,8)
    crop(final,0,240,160,144).scale(3).save('art-source/previews/secured-composite-example-3x.png')
    board.blit(crop(final,0,240,160,144),0,168)
    board.blit(display(crop(sprites['ship'][0],0,0,80,48),True).scale(2),176,168)
    board.blit(display(sprites['arms'][0],True),176,280)
    board.blit(display(sprites['bananas'][0],True,True).scale(3),176,316)
    board.save('art-source/previews/art-board.png')
    (ROOT/'art-source/manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    mirrored_tower_assets()
    print(json.dumps(report,indent=2))

if __name__=='__main__': build()
