"""Native, palette-safe art for Starship Catch; no external dependencies.

The original v2 drawing data is retained in art-source/native_base.py. This
generator makes only project-owned PNGs and source previews, never .gbsres files.
"""
from pathlib import Path
import importlib.util
import json
from color_config import PALETTES, BACKGROUND_SLOTS, FLIGHT_BACKGROUND_SLOTS, SPRITE_SLOTS, tile_slots, check_palettes
from world import TOWER_OFFSET, WORLD_HEIGHT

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
    for kind,names in [('backgrounds',('flight','secured')),('sprites',('arms','rear_tip'))]:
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
    out=hull(Canvas,SRC,game=True)
    # Small hull glints and more legible mounting lugs; no geometry changes.
    out.dot(7,19,SRC[3]); out.dot(7,20,SRC[3])
    out.dot(7,35,SRC[3]); out.dot(7,36,SRC[3])
    out.dot(3,13,SRC[3]); out.dot(12,13,SRC[3])
    if tilt==0: return out
    shifted=Canvas(16,48)
    for y in range(48):
        dx=round(tilt*(24-y)/24)
        for x in range(16):
            c=out.p[y*16+x]
            if c[3]: shifted.dot(x+dx,y,c)
    return shifted

SHIP_POSE_NAMES=['lean-left-2','lean-left-1','upright','lean-right-1','lean-right-2']
SHIP_JET_GROUPS=['base','emit-left-long','emit-right-long','emit-left-short','emit-right-short']
SHIP_PORT_ROWS=(20,30)

def ship_idle_ports(tilt=0):
    """Small flush ports in forward/aft hull regions, visible while coasting.

    This is the established Starship upper-stage silhouette, not the separate
    Super Heavy booster. Rows20/30 are coarse representations of reported
    forward/payload and aft/LOX RCS regions, not precise blueprint measurements.
    No protruding engine bells or new silhouette pixels are added.
    """
    out=ship(tilt)
    before=out.p[:]
    for y in SHIP_PORT_ROWS:
        occupied=[x for x in range(16) if out.p[y*16+x][3]]
        left,right=min(occupied),max(occupied)
        out.dot(left+1,y,SRC[0]); out.dot(right-2,y,SRC[0])
    assert all((a==T)==(b==T) for a,b in zip(before,out.p))
    return out

def ship_rcs(tilt=0,side=None,length=4):
    """Diffuse white gas issues from two separated flush port regions.

    Emit left pushes right; emit right pushes left. Both ports remain inside
    the two already allocated middle objects. All original silhouette pixels
    stay in place; only idle-port shade pixels and external gas are added.
    """
    out=ship_idle_ports(tilt)
    if side is None: return out
    before=out.p[:]
    coords=[]
    for y in SHIP_PORT_ROWS:
        # Gas connects directly to flush hull openings; there is no nozzle bell
        # floating outside the body. A broad pale outer edge suggests vapor.
        xs=range(4-length,4) if side=='left' else range(12,12+length)
        for x in xs: coords.append((x,y,SRC[3]))
        feather_xs=([0,1] if length==4 else [2]) if side=='left' else ([14,15] if length==4 else [13])
        for x in feather_xs: coords += [(x,y-1,SRC[2]),(x,y+1,SRC[2])]
    for x,y,c in coords:
        assert 0<=x<16 and 16<=y<32
        assert before[y*16+x]==T, ('RCS would overwrite hull',tilt,x,y)
        out.dot(x,y,c)
    assert all(a==b for a,b in zip(before,out.p) if a!=T)
    return out

def ship_frames():
    poses=(-2,-1,0,1,2)
    return ([ship_idle_ports(t) for t in poses] +
            [ship_rcs(t,'left',4) for t in poses] +
            [ship_rcs(t,'right',4) for t in poses] +
            [ship_rcs(t,'left',2) for t in poses] +
            [ship_rcs(t,'right',2) for t in poses])

def landing_plume(frame, engines=3):
    """Three/two/one sea-level plumes in the existing16x32 object canvas."""
    out=Canvas(16,32)
    roots={3:(4,7,10),2:(5,10),1:(7,)}[engines]
    length={3:28,2:23,1:18}[engines]+(0,3,1,4)[frame]
    for y in range(min(32,length)):
        # Separated roots merge into the hot exhaust below the bells.
        for root in roots:
            center=root if y<7 else 7+(1 if (y+frame)%7==0 else 0)
            half=1 if y<length-6 else 0
            for x in range(center-half,center+half+1):
                out.dot(x,y,SRC[3] if x==center and y<length-5 else SRC[2])
    return out

def exhaust_frames():
    return [landing_plume(f,n) for n in (3,2,1) for f in range(4)]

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

def clouds(out, positions):
    for x,y,w in positions:
        out.rect(x,y,w,3,SRC[3]); out.rect(x+5,y-3,max(1,w-12),3,SRC[3])
        out.rect(x+10,y-5,6,2,SRC[3])

def flight(stage=0,complete=False):
    out=Canvas(160,384 if complete else WORLD_HEIGHT,SRC[2])
    # Reuse cloud shapes and align vertical strata with 8px boundaries to keep
    # the scrolling scene's tile set small and repeatable.
    clouds(out,[(-8,48,28),(103,72,30),(59,112,27),(5,160,31),
                (103,208,30),(-8,232,28),(59,280,27),(5,328,31),
                (103,376,30),(-8,424,28)])
    coast=base.background()
    rear=arms(stage,False)
    if not complete:
        # Moving rear tip is a tiny actor. Avoid changing globally deduplicated
        # background tile patterns when the catch assembly closes.
        rear.rect(32,0,16,16,T)
    coast.blit(rear,43,32)
    out.blit(coast,0,240+(0 if complete else TOWER_OFFSET))
    # Reuse the approved flight-camera plate as native repeating upper sky.
    # The low coastal artwork and gameplay catch coordinates stay in place.
    from PIL import Image
    plate=Image.open(ROOT/'art-source/opening-keyframes/native/opening_flight-source.png').convert('RGBA')
    native=Canvas(160,144);native.p=list(plate.getdata())
    boundary=240+(0 if complete else TOWER_OFFSET)
    for y in range(0,boundary,144):out.blit(crop(native,0,0,160,min(144,boundary-y)),0,y)
    return out

def intro_ship():
    out=Canvas(160,144,SRC[2])
    clouds(out,[(-8,32,28),(103,48,30),(-8,80,28),(103,96,30)])
    # A cropped close shot, with the long ship filling most of the frame.
    out.blit(ship(-1).scale(2),64,16)
    out.rect(0,126,160,18,SRC[1]); out.rect(0,126,160,1,SRC[3])
    for x in range(0,160,19): out.rect(x,134,5,1,SRC[2])
    # Broadcast safe areas, camera framing brackets, and clean telemetry.
    out.rect(0,0,160,13,SRC[0]); label(out,'SHIP CAM / 01',6,4)
    out.rect(0,137,160,7,SRC[0]); label(out,'DESCENT / LIVE',6,138)
    for x,sign in [(48,1),(109,-1)]:
        out.line(x,25,x+sign*6,25,SRC[1]); out.line(x,25,x,32,SRC[1])
        out.line(x,115,x+sign*6,115,SRC[1]); out.line(x,108,x,115,SRC[1])
    return out

def intro_tower():
    out=base.background()
    out.blit(arms(0,False),43,32); out.blit(arms(0,True),43,32)
    out.rect(0,0,160,13,SRC[0]); label(out,'STARBASE / LIVE',6,4)
    # The usable chopstick span is intentionally free of a single-point marker.
    out.rect(0,135,160,9,SRC[0]); label(out,'CATCH ARMS READY',6,137)
    return out

def title():
    out=base.background()
    out.blit(arms(0,False),43,32)
    out.blit(ship(0),96,45)
    out.blit(base.flame(0),96,91)
    out.blit(arms(0,True),43,32)
    # Keep the typography above the illustration; menus cover the lower strip.
    out.rect(0,0,160,32,SRC[0])
    label(out,'STARSHIP',8,6,3,2); label(out,'CATCH',84,6,3,2)
    label(out,'ONE SHIP. ONE PERFECT CATCH.',8,23,2)
    out.rect(0,130,160,14,SRC[0]); label(out,'A THRUST / B CATCH ON HARD',8,134,3)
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

def opaque_mask(width,height,objects):
    mask=set()
    for obj,ox,oy in objects:
        for y in range(obj.h):
            for x in range(obj.w):
                if obj.p[y*obj.w+x][3] and 0<=ox+x<width and 0<=oy+y<height:
                    mask.add((ox+x,oy+y))
    return mask

def reindex_baked_background(im,name,objects):
    """Separate blue sky from silver/plume midtones without moving any pixel."""
    out=copy(im)
    mask=opaque_mask(im.w,im.h,objects)
    slots=tile_slots(name,im.w//8,im.h//8)
    changes=0
    for y in range(im.h):
        for x in range(im.w):
            if slots[(y//8)*(im.w//8)+x//8] in (3,4,5) and (x,y) not in mask:
                i=y*im.w+x
                if out.p[i]==SRC[2]: out.p[i]=SRC[1]; changes+=1
    # The only permitted change is source index1->index2 outside exact objects.
    assert all(a==b or (a==SRC[2] and b==SRC[1] and (i%im.w,i//im.w) not in mask)
               for i,(a,b) in enumerate(zip(im.p,out.p)))
    return out,changes

def display_bg(im,name):
    """Render the same source indices+tile attributes used by the real compiler."""
    out=Canvas(im.w,im.h)
    slots=tile_slots(name,im.w//8,im.h//8)
    palettes=[[base.rgba(c) for c in PALETTES[n]] for n in
              (FLIGHT_BACKGROUND_SLOTS if name in ('flight','flight_right') else BACKGROUND_SLOTS)]
    indices={SRC[3]:0,SRC[2]:1,SRC[1]:2,SRC[0]:3}
    out.p=[palettes[slots[(i//im.w//8)*(im.w//8)+(i%im.w//8)]][indices[c]]
           for i,c in enumerate(im.p)]
    return out

def display(im,sprite=False,banana=False):
    name='sprite_banana' if banana else ('sprite_exhaust' if sprite=='exhaust' else 'sprite_steel')
    colors=PALETTES[name]
    table={SRC[0]:base.rgba(colors[3]),SRC[2]:base.rgba(colors[1]),SRC[3]:base.rgba(colors[0])}
    out=Canvas(im.w,im.h); out.p=[table.get(c,c) for c in im.p]; return out

def build():
    check_palettes()
    previous=ROOT/'art-source/previews/art-board.png'
    before=ROOT/'art-source/previews/before-gray-art-board.png'
    if previous.exists() and not before.exists(): before.write_bytes(previous.read_bytes())
    backgrounds={'flight':flight(),'title':title(),'intro_ship':intro_ship(),'intro_tower':intro_tower()}
    reindex_changes={}
    backgrounds['title'],reindex_changes['title']=reindex_baked_background(
        backgrounds['title'],'title',[(ship(),96,45),(base.flame(0),96,91)])
    backgrounds['intro_ship'],reindex_changes['intro_ship']=reindex_baked_background(
        backgrounds['intro_ship'],'intro_ship',[(ship(-1).scale(2),64,16)])
    sprites={'ship':(base.horizontal(ship_frames()),16,48),
             'exhaust':(base.horizontal(exhaust_frames()),16,32),
             'arms':(base.horizontal([arms(t,True) for t in range(4)]),48,24),
             'rear_tip':(base.horizontal([crop(arms(t,False),32,0,16,16) for t in range(4)]),16,16),
             'bananas':(base.horizontal(bananas()),8,8)}
    report={'provenance':'Native authored source art; not a gameplay capture.',
            'palette_resource_colors':PALETTES,'background_slots':BACKGROUND_SLOTS,
            'sprite_slots':SPRITE_SLOTS,'masked_source_reindex_counts':reindex_changes,
            'backgrounds':{},'sprites':{},
            'anchors':{'ship_pivot':[8,24],'ship_catch_lugs':[[3,13],[12,13]],
                       'exhaust_origin':[0,46],'world_ship_target':[72,272],
                       'world_arms_origin':[43,272],'world_rear_tip_origin':[75,272],
                       'rear_patch_origin':[40,272],
                       'intro_ship_origin':[64,16],'intro_ship_scale':2,
                       'intro_exhaust_actor_origin':[72,108]}}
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
            report['sprites'][name].update(frame_count=25,
                frame_names=[group+'/'+pose for group in SHIP_JET_GROUPS for pose in SHIP_POSE_NAMES],
                frame_groups={'base':[0,4],'emit_left_long_push_right':[5,9],
                    'emit_right_long_push_left':[10,14],'emit_left_short_push_right':[15,19],
                    'emit_right_short_push_left':[20,24]},
                rcs_note='Flush dark ports visible while coasting; diffuse white/pale-blue puffs at fore/aft source rows20/30. Six objects per frame; no protruding engine bells; original silhouette and anchors unchanged.',
                rcs_port_rows=list(SHIP_PORT_ROWS),
                rcs_design_basis={
                    'vehicle':'Existing Starship upper-stage silhouette; not Super Heavy.',
                    'interpretation':'Game-scale fore/aft RCS regions inspired by published secondary descriptions. The16x48 pixel coordinates, bilateral ports and same-side paired firing are simplified readability/control art, not verified nozzle locations or flight-control operation for a specific Starship block.',
                    'distinction':'Super Heavy interstage/common-dome vents belong to the booster and were deliberately not copied onto this pointed-nose/flapped upper stage.',
                    'sources':[
                        {'title':'Starship/SpaceX spacecraft stage identity','url':'https://en.wikipedia.org/wiki/SpaceX_Starship_(spacecraft)'},
                        {'title':'Starship dimensions compilation, Vents/RCS section; secondary and explicitly uncertain for V3','url':'https://github.com/spacecraft-models/starship/blob/main/dimensions.md#vents-rcs-thrusters-cameras-and-antennas'},
                        {'title':'Super Heavy propulsion; interstage/common-dome vent distinction','url':'https://en.wikipedia.org/wiki/SpaceX_Super_Heavy#Propulsion'}]})
            assert report['sprites'][name]['sparse_8x16_objects']==[6]*25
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
    # Native-resolution contact sheet makes both emission and push direction
    # explicit. This is authored animation art, never emulator evidence.
    contact=Canvas(192,280,base.DARK)
    frames=ship_frames()
    captions=['BASE / COAST','LEFT LONG / PUSH RIGHT','RIGHT LONG / PUSH LEFT',
              'LEFT SHORT / PUSH RIGHT','RIGHT SHORT / PUSH LEFT']
    for group,caption in enumerate(captions):
        glyph=Canvas(192,5);base.text(glyph,caption,0,0,base.CREAM)
        contact.blit(glyph,0,group*56)
        for pose in range(5):
            contact.blit(display(frames[group*5+pose],True),10+pose*36,group*56+7)
    contact.save('art-source/previews/ship-rcs-contact-native.png')
    contact.scale(3).save('art-source/previews/ship-rcs-contact-3x.png')
    arms_contact=Canvas(328,312,base.DARK)
    for stage,caption in enumerate(['OPEN','CLOSING 1','CLOSING 2','CLOSED']):
        x=(stage%2)*168;y=(stage//2)*156
        glyph=Canvas(160,5);base.text(glyph,caption,0,0,base.CREAM)
        arms_contact.blit(glyph,x,y+2)
        scene=display_bg(base.background(),'intro_tower')
        scene.blit(display(arms(stage,False),True),43,32)
        scene.blit(display(ship_idle_ports(),True),72,32)
        scene.blit(display(arms(stage,True),True),43,32)
        arms_contact.blit(scene,x,y+12)
    arms_contact.save('art-source/previews/arms-sweep-contact-native.png')
    arms_contact.scale(3).save('art-source/previews/arms-sweep-contact-3x.png')
    # Four tile-aligned opaque patches, including underlying scene pixels.
    patches=[crop(flight(stage,complete=True),40,272,56,24) for stage in range(4)]
    patchsheet=base.horizontal(patches)
    patchsheet.save('assets/backgrounds/arms_rear_patches.png')
    patchsheet.save('assets/tilesets/arms_rear_patches.png')
    for stage,patch in enumerate(patches): patch.save('art-source/rear-patch-'+str(stage)+'.png')
    report['rear_patches']={'file':'assets/backgrounds/arms_rear_patches.png',
          'sheet':[224,24],'stage':[56,24],'world_origin':[40,272],
          'tile_origin':[5,34],'unique_tiles':tile_count(patchsheet)}
    # Retain the old authored composition as a source reference. The runtime
    # secured scene now keeps the caught ship at its actual horizontal position.
    old_secured=ROOT/'assets/backgrounds/secured.png'
    old_reference=ROOT/'art-source/secured-full-catch-before-dynamic.png'
    if old_secured.exists() and not old_reference.exists():
        old_reference.write_bytes(old_secured.read_bytes())
    secured=flight(3,complete=True)
    secured.save('assets/backgrounds/secured.png')
    # The matching runtime palette layout is the same sky/ocean/land layout as
    # flight. Main owns color_config's scene assignment; no baked-steel rectangle
    # or source-index remapping belongs in this background-only resource.
    secured_display=display_bg(secured,'secured')
    secured_display.scale(3).save('art-source/previews/secured-3x.png')
    secured_slots=tile_slots('secured',20,48)
    assert set(secured.p)<=set(SRC)
    report['backgrounds']['secured']={'size':[160,384],'unique_tiles':tile_count(secured),
        'palette_tile_counts':{str(s):secured_slots.count(s) for s in sorted(set(secured_slots))},
        'palette_layout':'secured',
        'layers':['coast and tower','closed rear arm'],
        'runtime_layers_required':['ship actor at actual catch x','foreground closed arm actor'],
        'note':'No baked ship or foreground arm; legacy world_ship_target is an art reference, not a required landing point.'}
    secured_patch=crop(secured,40,272,56,64)
    secured_patch.save('assets/tilesets/secured_patch.png')
    crop(secured_display,40,272,56,64).scale(4).save('art-source/previews/secured-patch-4x.png')
    report['secured_patch']={'file':'assets/tilesets/secured_patch.png',
          'size':[56,64],'world_origin':[40,272],'tile_origin':[5,34],
          'tile_region':[7,8],'unique_tiles':tile_count(secured_patch),
          'note':'Background-only: closed rear arm and underlying coast; no ship or foreground arm.'}
    board=Canvas(496,352,base.DARK)
    for i,name in enumerate(['title','intro_ship','intro_tower']):
        board.blit(display_bg(backgrounds[name],name),i*168,8)
    final=copy(secured_display)
    final.blit(display(ship_idle_ports(),True),60,272)
    final.blit(display(arms(3),True),43,272)
    final.scale(3).save('art-source/previews/secured-composite-example-3x.png')
    board.blit(crop(final,0,240,160,144),0,168)
    board.blit(display(crop(sprites['ship'][0],0,0,80,48),True).scale(2),176,168)
    board.blit(display(sprites['arms'][0],True),176,280)
    board.blit(display(sprites['bananas'][0],True,True).scale(3),176,316)
    board.save('art-source/previews/art-board.png')
    (ROOT/'art-source/manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    mirrored_tower_assets()
    print(json.dumps(report,indent=2))

if __name__=='__main__': build()
