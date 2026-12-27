"""Native keyframe opening: orbit -> entry -> live flight camera.

Background plates are rebuilt into whole native cells and explicit RGB555
families by opening_assets. Hull and exhaust remain independent animated
metasprites, sharing the flight ship's canonical geometry and source shades.
"""
from pathlib import Path
import json,math
from PIL import Image
from common import E,uid,num,setv,wait,pos,show,hide,transition,iff,mathv
from build_art import Canvas,SRC,T,base
from opening_design import hull,plume,engine_offset,ANGLES,ORBIT_END,ENTRY_STEPS
import opening_assets as assets

ROOT=Path(__file__).resolve().parents[1]
SCENE_ID=uid('intro_orbit');BACKGROUND_ID=uid('intro_orbit_bg')
SHIP_ACTOR_ID=uid('orbit_ship');SHIP_SPRITE_ID=uid('orbit_ship_sprite')
PLUME_ACTOR_ID=uid('orbit_plume')
PALETTES=assets.PALETTES
BG_SLOTS=assets.ORBIT_KEYS+['ui']
N_STEPS=64;HOLD_FRAMES=3;POSES=len(ANGLES)
# Budget the extra VBlanks for the entry and flight sprite uploads
# to preserve the original launch-to-controls timing.
ENTRY_PAN_FRAMES=190
FLIGHT_PLATE_Y=256
ENTRY_BG_SLOTS=['opening_space','opening_water','opening_cloud','opening_flight',
                'opening_cloud_water','opening_coast','opening_cloud_coast','ui']
# Slot seven belongs to native UI. The two near-identical space/rim families
# share slot zero here, freeing slot three for the exact live-camera palette.

def entry_bridge():
    """Scroll through the approved entry plate into the exact live sky.

    A native cloud bank covers the change of viewpoint. Its cells use the
    flight palette; the final 160x144 viewport is byte-for-byte the live plate.
    The catch world and its geometry are untouched.
    """
    entry=Image.open(assets.ART/'native/intro_entry-source.png').convert('RGBA')
    from coastal_art import flight_plate, cloud, fit_patterns
    sky=Image.new('RGBA',(160,144))
    sky.putdata(flight_plate().p)
    out=Image.new('RGBA',(160,FLIGHT_PLATE_Y+144),SRC[0])
    out.paste(entry,(0,0));out.paste(sky,(0,FLIGHT_PLATE_Y))
    remap=(0,0,1,2,4,5,6)
    slots=[remap[slot] for slot in assets.get_manifest()['backgrounds']['intro_entry']['tile_colors']]
    slots += [3]*(20*((out.height-144)//8))
    # Vary the cloud height continuously. A single pale band hides the
    # perspective change, with rippled blue folds on the exit side.
    peaks=(98,95,91,94,100,101,109,111,109,105,104,97,91,90,87,92,94,100,101,99,95)
    for tx in range(20):
        edge=min(peaks[tx:tx+2])//8*8
        for ty in range(edge//8,FLIGHT_PLATE_Y//8):slots[ty*20+tx]=3
        for x in range(tx*8,tx*8+8):
            crest=peaks[tx]+round((peaks[tx+1]-peaks[tx])*(x%8)/8)
            crest+=(0,0,0,1,1,0,0,0)[x%8]
            bottom=144+round(9*math.cos(x/18))+(0,0,1,1,1,2,1,0)[x%8]
            for y in range(edge,bottom):
                color=SRC[3]
                if y<crest:color=SRC[0]
                elif y<crest+2:color=SRC[2]
                elif y>=bottom-3:color=SRC[1]
                elif y>=bottom-8:color=SRC[2]
                out.putpixel((x,y),color)
    edge_layer=Canvas(160,144)
    for x,y,w,h in [(-24,13,64,10),(87,7,81,11),(35,24,74,11),
                      (-29,39,94,17),(67,32,113,20),(90,65,84,12),(-18,86,96,17),(9,108,29,6)]:
        cloud(edge_layer,x,y,w,h)
    for i,c in enumerate(edge_layer.p):
        if c!=T:out.putpixel((i%160,120+i//160),c)
    # Give the live viewport an exact match at the scene boundary.
    native=Canvas(160,out.height)
    native.p=list(out.getdata())
    sky_rows=range(FLIGHT_PLATE_Y//8*20,out.height//8*20)
    out.putdata(fit_patterns(native,340,important=sky_rows).p)
    assert out.crop((0,FLIGHT_PLATE_Y,160,out.height)).tobytes()==sky.tobytes()
    out.save(ROOT/'assets/backgrounds/intro_entry.png')
    out.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(ROOT/'assets/backgrounds/intro_entry_right.png')
    # Common tilesets are loaded verbatim before compiler auto-flipping.
    # Include each orientation group once to keep both banks clear of OBJs.
    prefix=Image.new('RGBA',sky.size,SRC[0])
    seen=set()
    for y in range(0,144,8):
        for x in range(0,160,8):
            tile=sky.crop((x,y,x+8,y+8))
            key=min([tile.tobytes()]+[tile.transpose(f).tobytes()
                    for f in (Image.Transpose.FLIP_LEFT_RIGHT,
                              Image.Transpose.FLIP_TOP_BOTTOM,Image.Transpose.ROTATE_180)])
            if key not in seen:
                prefix.paste(tile,(x,y))
                seen.add(key)
    prefix.save(ROOT/'assets/tilesets/descent_sky.png')
    return out,slots

def track_center(step):
    if step<32:
        t=step/31;return round(124-28*t),round(34+9*t)
    t=(step-32)/31
    return round(96+24*t),round(43-3*t)

def pose_index(step):
    if step<32:return round(ORBIT_END*step/31)
    return ORBIT_END+round(ENTRY_STEPS*min(1,(step-32)/22))
def burning(step):return 8<=step<20 and step%4<2

# Only the six lit orbital frames need independent flame patterns.
BURNS=[step for step in range(32) if burning(step)]

def ship_pose(pose=0,burn=False):
    # burn is retained for old review callers; exhaust has its own palette/actor.
    if pose==POSES-1:
        # Exact upright flight cel, including the small ports and catch lugs.
        im=Image.open(ROOT/'assets/sprites/ship.png').convert('RGBA').crop((0,0,16,48))
        out=Canvas(48,48)
        cel=Canvas(16,48);cel.p=[T if p[:3]==(101,255,0) else p for p in im.getdata()]
        out.blit(cel,16,0)
        return out
    return hull(Canvas,SRC,pose)

def sparse_counts(im,fw,fh):
    result=[]
    for f in range(im.width//fw):
        count=0
        for y in range(0,fh,16):
            for x in range(0,fw,8):
                crop=im.crop((f*fw+x,y,f*fw+x+8,min(y+16,fh)))
                if any(p[3] and p[:3]!=(101,255,0) for p in crop.getdata()):count+=1
        result.append(count)
    return result

def unique_tiles(im):
    return len({im.crop((x,y,x+8,y+8)).tobytes() for y in range(0,im.height,8) for x in range(0,im.width,8)})

def render_sprite(im,plume_palette=False,orbit=False):
    from color_config import PALETTES as main
    colors=main['sprite_exhaust' if plume_palette else 'orbit_steel' if orbit else 'flight_steel']
    table={SRC[3]:base.rgba(colors[0]),SRC[2]:base.rgba(colors[1]),SRC[0]:base.rgba(colors[3])}
    out=Canvas(im.w,im.h);out.p=[table.get(p,p) for p in im.p];return out

def background(stage='orbit'):
    image=Image.open(ROOT/f'assets/backgrounds/intro_{stage}.png').convert('RGBA')
    out=Canvas(160,144);out.p=list(image.getdata());return out

def tile_colors(stage='orbit'):
    return assets.get_manifest()['backgrounds']['intro_'+stage]['tile_colors']

# These are prepared from the preserved native-cell manifest before assembly.
TILE_COLORS=tile_colors('orbit')
ENTRY_TILE_COLORS=entry_bridge()[1]

def preview_frame(step):
    stage='orbit' if step<32 else 'entry'
    image=Image.open(assets.ART/'native'/('intro_'+stage+'-colored.png')).convert('RGBA')
    out=Canvas(160,144);out.p=list(image.getdata())
    x,y=track_center(step);p=pose_index(step)
    if burning(step):
        dx,dy=engine_offset(p);out.blit(render_sprite(plume(Canvas,SRC,p,step%2),True),x+dx-24,y+dy-24)
    out.blit(render_sprite(ship_pose(p),orbit=stage=="orbit"),x-24,y-24)
    return out

def build():
    manifest=assets.get_manifest()
    ship_frames=[ship_pose(i) for i in range(POSES)]
    plume_frames=[plume(Canvas,SRC,pose_index(step),step%2) for step in BURNS]
    ships=base.horizontal(ship_frames[:ORBIT_END+1]);plumes=base.horizontal(plume_frames)
    base.chromakey(ships).save('assets/sprites/orbit_ship.png')
    # GB Studio splits each sheet across two VRAM banks. The extra pose
    # keeps all six upright objects in bank zero on both sides of the cut.
    base.chromakey(base.horizontal([ship_frames[-1], ship_frames[ORBIT_END]])).save('assets/sprites/handoff_ship.png')
    base.chromakey(base.horizontal([ship_frames[-1]]+ship_frames[ORBIT_END:-1])).save('assets/sprites/entry_ship.png')
    base.chromakey(plumes).save('assets/sprites/orbit_plume.png')
    render_sprite(ships,orbit=True).scale(3).save('art-source/opening-keyframes/ship-poses-3x.png')
    render_sprite(plumes,True).scale(3).save('art-source/opening-keyframes/plume-poses-3x.png')
    frames=[]
    for step in (0,15,31,32,47,63):frames.append(preview_frame(step))
    board=Canvas(480,288)
    for i,im in enumerate(frames):board.blit(im,(i%3)*160,(i//3)*144)
    board.save('art-source/orbital-storyboard-native.png')
    board.scale(2).save('art-source/orbital-storyboard-2x.png')
    # Three source keyframes for art review, explicitly separate from runtime evidence.
    flight_image=Image.open(assets.ART/'native/opening_flight-colored.png').convert('RGBA')
    flight_view=Canvas(160,144);flight_view.p=list(flight_image.getdata())
    from build_art import ship
    flight_view.blit(render_sprite(ship()),112,16)
    keyframes=Canvas(480,144)
    for i,view in enumerate([preview_frame(0),preview_frame(47),flight_view]):
        keyframes.blit(view,i*160,0)
    keyframes.save('art-source/opening-keyframes/native-three-keyframes.png')
    keyframes.scale(3).save('art-source/opening-keyframes/native-three-keyframes-3x.png')
    anim=[]
    for step in range(N_STEPS):
        view=preview_frame(step);im=Image.new('RGBA',(160,144));im.putdata(view.p);anim.append(im.convert('RGB'))
    anim[0].save(ROOT/'art-source/orbital-source-preview.gif',save_all=True,append_images=anim[1:],duration=50,loop=0,disposal=2)
    sp=Image.open(ROOT/'assets/sprites/orbit_ship.png').convert('RGBA')
    ex=Image.open(ROOT/'assets/sprites/orbit_plume.png').convert('RGBA')
    report={'kind':'Authored native source study; not emulator evidence.','poses':list(ANGLES),
       'duration_nominal_frames':N_STEPS*HOLD_FRAMES,'backgrounds':manifest['backgrounds'],
       'ship_frame_size':[48,48],'ship_frame_count':POSES,'orbit_frame_count':ORBIT_END+1,
       'plume_frame_count':len(BURNS),'plume_steps':BURNS,
       'ship_sparse_objects':sparse_counts(sp,48,48),'plume_sparse_objects':sparse_counts(ex,48,48),
       'flight_handoff':{'center':[120,40],'source_origin':[112,16],'pivot':[8,24]},
       'palettes':PALETTES,'source':'Shared hull and swept flaps rendered at native resolution against the three opening keyframes.'}
    (ROOT/'art-source/orbital-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def script(stage='orbit', right=False):
    import presentation as p
    from common import inp
    # A fresh Start skips to a fully initialized flight on the selected side.
    def skip():
        return inp(['start'],[iff('input_latch','==',0,[setv('entry_pending',0),transition('flight')])],[setv('input_latch',0)])
    events=[setv('input_latch',1),setv('phase',1),hide('player'),p.overlay_hide(),hide(PLUME_ACTOR_ID),show(SHIP_ACTOR_ID)]
    if stage=='entry':
        events=[setv('phase',1),p.overlay_hide(),
            E('EVENT_ACTOR_SET_ANIMATION_SPEED',{'actorId':'player','speed':255}),
            E('EVENT_ACTOR_SET_MOVEMENT_SPEED',{'actorId':'player','speed':0}),
            E('EVENT_ACTOR_COLLISIONS_DISABLE',{'actorId':'player'}),show('player')]
        events.insert(0,E('EVENT_PALETTE_SET_BACKGROUND',{
            'palette'+str(i):uid('palette-'+key) if key!='ui' else 'default-ui'
            for i,key in enumerate(ENTRY_BG_SLOTS)}))
        # Camera follows a single descent through cloud into the live view.
        # Mirror the film's framing too, so Hard never teleports at the cut.
        for step in range(ENTRY_PAN_FRAMES):
            t=step/(ENTRY_PAN_FRAMES-1)
            # Finish at the256px hardware tilemap wrap. The visible sky then
            # already occupies exactly the live camera's VRAM map rows.
            scroll=round(240*step/159) if step<=159 else 240+round((step-159)/(ENTRY_PAN_FRAMES-160)*16)
            x=round(96+24*t);y=round(43-3*t)
            pose=ORBIT_END+round(ENTRY_STEPS*min(1,t/0.7))
            if step%7==0:events.append(skip())
            events += [pos('player',(160-x if right else x)-24,scroll+y-24),
                E('EVENT_ACTOR_SET_FRAME',{'actorId':'player','frame':num(0 if pose==POSES-1 else pose-ORBIT_END+1)}),
                E('EVENT_CAMERA_SET_POSITION',{'x':num(0),'y':num(scroll),'units':'pixels'}),wait(1)]
        # No black fade, hidden-ship frame, or position reset at the match cut.
        def match_cut(name):
            # A standard switch resets the visible cinematic PLAYER's pose
            # and position before loading. Raise the same native scene change
            # directly, preserving its last rendered cel until Flight owns it.
            return E('EVENT_GBVM_SCRIPT',{'script':
                '.globl ___bank_scene_'+name+', _scene_'+name+'\n'
                'VM_RAISE EXCEPTION_CHANGE_SCENE, 3\n.db ___bank_scene_'+name+'\n.dw _scene_'+name,
                'references':[{'type':'scene','id':uid(name)}]})
        return events+[iff('tower_side','==',1,[match_cut('flight_right')],[match_cut('flight')])]
    steps=range(32)
    for step in steps:
        events.append(skip())
        x,y=track_center(step);frame=pose_index(step)
        events += [setv('px',x-24),iff('tower_side','==',1,[setv('px',160-x-24)]),
                   pos(SHIP_ACTOR_ID,'px',y-24),E('EVENT_ACTOR_SET_FRAME',{'actorId':SHIP_ACTOR_ID,'frame':num(frame)})]
        dx,dy=engine_offset(frame)
        events += [mathv('px','{px}+'+str(dx)),pos(PLUME_ACTOR_ID,'px',y+dy-24),
                   E('EVENT_ACTOR_SET_FRAME',{'actorId':PLUME_ACTOR_ID,'frame':num(BURNS.index(step) if burning(step) else 0)}),
                   show(PLUME_ACTOR_ID) if burning(step) else hide(PLUME_ACTOR_ID),wait(HOLD_FRAMES)]
    return events+[hide(PLUME_ACTOR_ID),transition('intro_entry',1)]

if __name__=='__main__':print(json.dumps(build(),indent=2))
