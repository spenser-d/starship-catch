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
from opening_design import hull,plume,engine_offset,ANGLES
import opening_assets as assets

ROOT=Path(__file__).resolve().parents[1]
SCENE_ID=uid('intro_orbit');BACKGROUND_ID=uid('intro_orbit_bg')
SHIP_ACTOR_ID=uid('orbit_ship');SHIP_SPRITE_ID=uid('orbit_ship_sprite')
PLUME_ACTOR_ID=uid('orbit_plume')
PALETTES=assets.PALETTES
BG_SLOTS=assets.ORBIT_KEYS+['ui']
N_STEPS=64;HOLD_FRAMES=3;POSES=len(ANGLES)
ENTRY_PAN_FRAMES=192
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
    sky=Image.open(assets.ART/'native/opening_flight-source.png').convert('RGBA')
    out=Image.new('RGBA',(160,FLIGHT_PLATE_Y+144),SRC[0])
    out.paste(entry,(0,0));out.paste(sky,(0,FLIGHT_PLATE_Y))
    remap=(0,0,1,2,4,5,6)
    slots=[remap[slot] for slot in assets.get_manifest()['backgrounds']['intro_entry']['tile_colors']]
    slots += [3]*(20*((out.height-144)//8))
    edges=(96,104,96,88,96,104,112,104,96,88)*2
    for tx,edge in enumerate(edges):
        for ty in range(edge//8,FLIGHT_PLATE_Y//8):slots[ty*20+tx]=3
        for x in range(tx*8,tx*8+8):
            bottom=144+(tx%3-1)*4
            for y in range(edge,FLIGHT_PLATE_Y):
                color=SRC[3] if y<bottom-4 else (SRC[2] if y<bottom else SRC[0])
                out.putpixel((x,y),color)
    # Keep the exact live plate, while sharing a few similar Earth-texture
    # cells. Reserve64 background patterns for the engine's font/window tiles.
    # Greedy weighted error chooses the least visible whole-cell substitutions.
    from collections import Counter
    source_to_index={color:i for i,color in enumerate(SRC)}
    cells=[tuple(source_to_index[c] for c in out.crop((x,y,x+8,y+8)).getdata())
           for y in range(0,out.height,8) for x in range(0,160,8)]
    counts=Counter(cells);protected=set(cells[FLIGHT_PLATE_Y//8*20:])
    neighbors={cell:sorted((sum((a-b)**2 for a,b in zip(cell,p)),p)
                          for p in counts if p!=cell)
               for cell in counts if cell not in protected}
    while len(counts)>310:
        best=None
        for cell,count in counts.items():
            if cell in protected:continue
            distance,other=next((d,p) for d,p in neighbors[cell] if p in counts)
            error=count*distance
            if best is None or error<best[0]:best=(error,cell,other)
        _,cell,other=best
        cells=[other if p==cell else p for p in cells]
        counts[other]+=counts.pop(cell)
    for i,cell in enumerate(cells):
        x,y=(i%20)*8,(i//20)*8
        tile=Image.new('RGBA',(8,8));tile.putdata([SRC[c] for c in cell]);out.paste(tile,(x,y))
    assert out.crop((0,FLIGHT_PLATE_Y,160,out.height)).tobytes()==sky.tobytes()
    out.save(ROOT/'assets/backgrounds/intro_entry.png')
    out.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(ROOT/'assets/backgrounds/intro_entry_right.png')
    sky.save(ROOT/'assets/tilesets/descent_sky.png')
    return out,slots

def track_center(step):
    if step<32:
        t=step/31;return round(124-28*t),round(34+9*t)
    t=(step-32)/31
    return round(96+24*t),round(43-3*t)

def pose_index(step):return min(POSES-1,round(step*(POSES-1)/(N_STEPS-1)))
def burning(step):return (8<=step<20 or 42<=step<60) and step%4<2

def ship_pose(pose=0,burn=False):
    # burn is retained for old review callers; exhaust has its own palette/actor.
    if pose==POSES-1:
        # Exact upright flight cel, including the small ports and catch lugs.
        im=Image.open(ROOT/'assets/sprites/ship.png').convert('RGBA').crop((32,0,48,48))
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

def render_sprite(im,plume_palette=False):
    from color_config import PALETTES as main
    colors=main['sprite_exhaust' if plume_palette else 'sprite_steel']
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
    out.blit(render_sprite(ship_pose(p)),x-24,y-24)
    return out

def build():
    manifest=assets.get_manifest()
    ship_frames=[ship_pose(i) for i in range(POSES)]
    plume_frames=[plume(Canvas,SRC,i,f) for f in range(2) for i in range(POSES)]
    ships=base.horizontal(ship_frames);plumes=base.horizontal(plume_frames)
    base.chromakey(ships).save('assets/sprites/orbit_ship.png')
    base.chromakey(base.horizontal([ship_frames[-1]]+ship_frames[4:-1])).save('assets/sprites/entry_ship.png')
    base.chromakey(plumes).save('assets/sprites/orbit_plume.png')
    render_sprite(ships).scale(3).save('art-source/opening-keyframes/ship-poses-3x.png')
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
       'ship_frame_size':[48,48],'ship_frame_count':POSES,'plume_frame_count':POSES*2,
       'ship_sparse_objects':sparse_counts(sp,48,48),'plume_sparse_objects':sparse_counts(ex,48,48),
       'flight_handoff':{'center':[120,40],'source_origin':[112,16],'pivot':[8,24]},
       'palettes':PALETTES,'source':'Three approved opening keyframes, rebuilt into source-shade PNGs and native animation polygons.'}
    (ROOT/'art-source/orbital-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def script(stage='orbit'):
    import presentation as p
    events=[setv('phase',1),hide('player'),p.overlay_hide(),hide(PLUME_ACTOR_ID),show(SHIP_ACTOR_ID)]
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
            scroll=round(240*step/159) if step<=159 else 240+round((step-159)/32*16)
            x=round(96+24*t);y=round(43-3*t)
            pose=min(POSES-1,4+round(min(1,t/0.7)*4))
            events += [setv('px',x-24),iff('tower_side','==',1,[setv('px',160-x-24)]),
                pos('player','px',scroll+y-24),
                E('EVENT_ACTOR_SET_FRAME',{'actorId':'player','frame':num(0 if pose==POSES-1 else pose-3)}),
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
        x,y=track_center(step);frame=pose_index(step)
        events += [setv('px',x-24),iff('tower_side','==',1,[setv('px',160-x-24)]),
                   pos(SHIP_ACTOR_ID,'px',y-24),E('EVENT_ACTOR_SET_FRAME',{'actorId':SHIP_ACTOR_ID,'frame':num(frame)})]
        dx,dy=engine_offset(frame)
        events += [mathv('px','{px}+'+str(dx)),pos(PLUME_ACTOR_ID,'px',y+dy-24),
                   E('EVENT_ACTOR_SET_FRAME',{'actorId':PLUME_ACTOR_ID,'frame':num(frame+(POSES if step%2 else 0))}),
                   show(PLUME_ACTOR_ID) if burning(step) else hide(PLUME_ACTOR_ID),wait(HOLD_FRAMES)]
    return events+[hide(PLUME_ACTOR_ID),transition('intro_entry',1)]

if __name__=='__main__':print(json.dumps(build(),indent=2))
