"""Rebuild native GB Studio resources from authored art and script modules.

Arbitrary sparse metasprite placements and generated nested scripts are not
expressible by the plugin's simple sprite profiles. Keep these native resources
editable and use the official project compiler.
"""
import json, copy
from itertools import groupby
from PIL import Image
from common import *
from color_config import PALETTES, BACKGROUND_SLOTS, SECURED_SLOTS, TITLE_SLOTS, SPRITE_SLOTS, tile_slots
from world import CATCH_PIXEL, WORLD_HEIGHT

PALETTE_IDS={key:uid('palette-'+key) for key in PALETTES}
PALETTE_IDS.update(sky_and_tower=IDS['coast_palette'],sprite_steel=IDS['steel_palette'],
    sprite_exhaust=IDS['exhaust_palette'],sprite_banana=IDS['banana_palette'],ui='default-ui')

def compress_bytes(values):
    output=[]
    for value,group in groupby(values):
        count=sum(1 for _ in group)
        output.append(format(value,'02x')+('!' if count==1 else format(count,'x')+'+'))
    return ''.join(output)

def save(path,obj):
    path=ROOT/path; path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2)+'\n')

def background(name,slots=None):
    filename=name+'.png';im=Image.open(ROOT/'assets/backgrounds'/filename)
    key=name+'_bg'
    if slots is None: slots=tile_slots(name,im.width//8,im.height//8)
    assert len(slots)==im.width//8*(im.height//8) and all(0<=slot<8 for slot in slots)
    save('assets/backgrounds/'+filename+'.gbsres',dict(_resourceType='background',id=IDS.get(key,uid(key)),name=name.replace('_',' ').title(),symbol='bg_'+name,tileColors=compress_bytes(slots),filename=filename,width=im.width//8,height=im.height//8,imageWidth=im.width,imageHeight=im.height,autoColor=False))

def sprite(name,fw,fh,palette=0):
    filename=('bananas' if name=='banana' else name)+'.png'
    im=Image.open(ROOT/'assets/sprites'/filename).convert('RGBA')
    frames=[]
    origin_x=0 if fw<16 else fw//2-8
    origin_y=max(16,fh)-16
    for f in range(im.width//fw):
        tiles=[]
        for y in (range(8,24,16) if name in ('arms','arms_right') else range(0,fh,16)):
            for x in range(0,fw,8):
                crop=im.crop((f*fw+x,y,f*fw+x+8,min(y+16,im.height)))
                if not any(p[3] and p[:3]!=(101,255,0) for p in crop.getdata()): continue
                tiles.append(dict(id=uid(f'{name}-{f}-{x}-{y}'),x=x-origin_x,y=origin_y-y,sliceX=f*fw+x,sliceY=y,flipX=False,flipY=False,palette=0,paletteIndex=(1 if name=='catch_ship' and x>=16 else palette),objPalette='OBP0',priority=False))
        frames.append(dict(id=uid(f'{name}-frame{f}'),tiles=tiles))
    anims=[dict(id=uid(name+'-anim'+str(i)),frames=frames if i==0 else [dict(id=uid(name+'empty'+str(i)),tiles=[])]) for i in range(8)]
    save('assets/sprites/'+filename+'.gbsres',dict(_resourceType='sprite',id=IDS[name+'_sprite'],name=name.title(),symbol='sprite_'+name,states=[dict(id=uid(name+'-state'),name='',animationType='fixed',flipLeft=False,animations=anims)],numTiles=0,canvasOriginX=-origin_x,canvasOriginY=-origin_y-8,canvasWidth=fw,canvasHeight=max(16,fh),boundsX=0,boundsY=0,boundsWidth=fw,boundsHeight=fh,animSpeed=255,filename=filename,width=im.width,height=im.height))

def actor(name,sprite_name,x,y,index,palette=0):
    # Authored actor positions are editor tiles. Scripts/native updates place
    # their exact pixel origins before gameplay; unknown coordinateType values
    # do not change GB Studio's native resource-coordinate convention.
    return dict(_resourceType='actor',id=IDS[name] if name in IDS else uid(name),_index=index,name=name,symbol='actor_'+name.replace('-','_'),x=x//8,y=y//8,coordinateType='tiles',spriteSheetId=IDS[sprite_name+'_sprite'],direction='down',frame=0,animate=False,animSpeed=255,moveSpeed=1,isPinned=False,persistent=False,collisionGroup='',paletteId=[IDS['steel_palette'],IDS['exhaust_palette'],IDS['banana_palette']][palette],script=[],startScript=[],updateScript=[],hit1Script=[],hit2Script=[],hit3Script=[])

def scene(name,height,script,index,background_slots=None):
    return dict(_resourceType='scene',id=IDS[name],_index=index,type='STARSHIP' if name in ['flight','flight_right','secured','secured_right'] else 'TOPDOWN',name=name.replace('_',' ').title(),symbol='scene_'+name,x=index*240,y=0,width=20,height=height,backgroundId=IDS[name+'_bg'],tilesetId='',colorModeOverride='none',paletteIds=[PALETTE_IDS[key] for key in (background_slots or BACKGROUND_SLOTS)],spritePaletteIds=[PALETTE_IDS[key] for key in SPRITE_SLOTS],autoFadeSpeed=None if name in ('flight','flight_right') else (1 if name=='intro_orbit' else 0),script=script,playerHit1Script=[],playerHit2Script=[],playerHit3Script=[],collisions='')

def main():
    from build_hud import build as build_hud
    from build_sound import build as build_sound
    import orbital_intro as orbit
    from catch_visuals import build as build_catch_visuals
    build_catch_visuals()
    build_hud()
    build_sound()
    orbit.build()
    for name in ['flight','flight_right','title','secured','secured_right']:background(name)
    background('intro_orbit',orbit.TILE_COLORS)
    background('intro_entry',orbit.ENTRY_TILE_COLORS)
    background('intro_entry_right',[s for y in range((orbit.FLIGHT_PLATE_Y+144)//8)
        for s in reversed(orbit.ENTRY_TILE_COLORS[y*20:(y+1)*20])])
    save('assets/tilesets/descent_sky.png.gbsres',dict(_resourceType='tileset',
        id=uid('tileset-descent-sky'),name='Descent Sky',symbol='tileset_descent_sky',
        filename='descent_sky.png',width=20,height=18,imageWidth=160,imageHeight=144))
    sprite('ship',16,48);sprite('exhaust',16,32,1);sprite('arms',48,24);sprite('banana',8,8,2)
    sprite('rear_tip',16,16);sprite('rear_tip_right',16,16);sprite('arms_right',48,24)
    sprite('catch_ship',32,96)
    sprite('girder',48,16);sprite('girder_right',48,16)
    sprite('vapor',24,16,3)
    sprite('cursor',16,16,2)
    sprite('mist',32,16,3)
    sprite('orbit_ship',48,48)
    sprite('entry_ship',48,48)
    sprite('tower_tag',32,16);sprite('tower_arrow',8,16,4)
    arrow_path=ROOT/'assets/sprites/tower_arrow.png.gbsres'
    arrow=json.loads(arrow_path.read_text())
    right=copy.deepcopy(arrow['states'][0]['animations'][0]['frames'][0])
    right['id']=uid('tower-arrow-right-frame')
    for tile in right['tiles']:
        tile['id']=uid('tower-arrow-right-tile');tile['flipX']=True
    arrow['states'][0]['animations'][0]['frames'].append(right)
    save('assets/sprites/tower_arrow.png.gbsres',arrow)
    sprite('orbit_plume',48,48,1)
    filenames={'sky_and_tower':'coast','sprite_steel':'steel','sprite_exhaust':'exhaust','sprite_banana':'banana','ui':'default_ui'}
    for name,colors in PALETTES.items():
        path='project/palettes/'+filenames.get(name,name)+'.gbsres'
        existing=json.loads((ROOT/path).read_text()) if (ROOT/path).exists() else {}
        existing.update(_resourceType='palette',id=PALETTE_IDS[name],name=name.replace('_',' ').title(),colors=colors)
        save(path,existing)
    for name,colors in orbit.PALETTES.items():
        assert len(colors)==4 and all(all(v==((v>>3)<<3|(v>>3)>>2) for v in bytes.fromhex(color)) for color in colors)
        PALETTE_IDS[name]=uid('palette-'+name)
        save('project/palettes/'+name+'.gbsres',dict(_resourceType='palette',id=PALETTE_IDS[name],name=name.replace('_',' ').title(),colors=colors))
    save('project/variables.gbsres',dict(_resourceType='variables',variables=[dict(id=i,name=n,symbol='var_'+n) for n,i in V.items()],constants=[]))
    import gameplay as g, presentation as p
    init=[hide('player'),E('EVENT_ACTOR_COLLISIONS_DISABLE',{'actorId':'player'})]
    init += [hide(uid('banana-'+str(i))) for i in range(12)]
    # Entry uses the actual flight actors/camera, then hands off in place.
    # Retries retain their immediate flight start and menu release gate.
    attempt=g.init_attempt()
    # A fresh entry already has its correct hull visible from state_init.
    # Showing it again activates its default animation before render().
    init += [iff('entry_pending','==',0,p.release_gate())]+attempt[:-3]+[
        iff('entry_pending','==',0,[show('ship')]),show('arms'),hide('exhaust'),
        iff('entry_pending','==',1,[setv('phase',8),setv('y',16*16),
            setv('prev_y',16*16),setv('timer',0),setv('input_latch',1)]),
        setv('layer_set',0)]+g.render()+[show('rear_tip')]+p.hud_init()
    # Fixed-rate physics and rendering run in STARSHIP's native update.
    # Unlock the initialization script so the engine can call state_update.
    body=[inp(['a','b','start'],[],[setv('input_latch',0)]),
          iff('phase','==',2,[iff('input_latch','==',0,[inp(['start'],p.pause())])]),
          iff('outcome','==',1,[p.sound('latch', 'touchdown'), transition('secured')]),iff('outcome','==',2,p.results()),wait(1)]
    # Clear the flight window before the automatic fade-in, so the first
    # close-up frame already has the caption and the starting camera height.
    secured=[hide('player'),{'id':uid('closeup-clear-hud'),'command':'EVENT_OVERLAY_HIDE','args':{}},
             E('EVENT_CAMERA_SET_POSITION',{'x':num(0),'y':num(232),'units':'pixels'}),
             mathv('px','{x}/16+20'),iff('tower_side','==',1,[mathv('px','128-{px}')]),pos('ship','px',258),frame('ship',2),show('ship'),
             iff('tower_side','==',1,[pos('arms',44,283)],[pos('arms',68,283)]),frame('arms',0),show('arms')]+[hide(uid('banana-'+str(i))) for i in range(12)]+[E('EVENT_SCRIPT_UNLOCK')]+p.results()
    # Allow the native renderer to install the instruments while still
    # faded out. The first visible frame already has the correct hull,
    # camera and HUD; no loading pose or temporary instruction card.
    scripts={'flight':init+[E('EVENT_SCRIPT_UNLOCK'),wait(2),
        iff('entry_pending','==',0,[E('EVENT_FADE_IN',{'speed':1})]),
        E('EVENT_LOOP',{},true=body)],'title':p.title_script(),'secured':secured}
    scripts['intro_orbit']=orbit.script()
    scripts['intro_entry']=orbit.script('entry')
    def mirrored_script(events,label):
        events=copy.deepcopy(events)
        def visit(value):
            if isinstance(value,dict):
                if 'command' in value and 'id' in value:value['id']=uid(label+'-'+value['id'])
                for child in value.values():visit(child)
            elif isinstance(value,list):
                for child in value:visit(child)
        visit(events)
        return events
    scripts['flight_right']=mirrored_script(scripts['flight'],'right-flight')
    scripts['intro_entry_right']=mirrored_script(scripts['intro_entry'],'right-entry')
    scripts['secured_right']=mirrored_script(scripts['secured'],'right-secured')
    for index,name in enumerate(['title','flight','secured','intro_orbit','flight_right','secured_right','intro_entry','intro_entry_right']):
        entry=name in ('intro_entry','intro_entry_right')
        resource=scene(name,WORLD_HEIGHT//8 if name in ('flight','flight_right') else ((orbit.FLIGHT_PLATE_Y+144)//8 if entry else (48 if name in ('secured','secured_right') else 18)),scripts[name],index,(orbit.ENTRY_BG_SLOTS if entry else orbit.BG_SLOTS) if name in ('intro_orbit','intro_entry','intro_entry_right') else (TITLE_SLOTS if name=='title' else None))
        if name.startswith('secured'):
            resource['paletteIds']=[PALETTE_IDS[key] for key in SECURED_SLOTS]
            resource['spritePaletteIds'][:4]=[PALETTE_IDS[key] for key in
                ('catch_steel','catch_shadow','sprite_banana','catch_vent')]
        elif name!='title':
            resource['spritePaletteIds'][0]=PALETTE_IDS['flight_steel']
        if entry or name in ('flight','flight_right'):
            resource['tilesetId']=uid('tileset-descent-sky')
        if name in ('flight','flight_right'):
            # Preserve the cinematic hull's OBJ tile prefix during the match
            # cut. The hidden player reserves it before loading flight actors.
            resource['playerSpriteSheetId']=IDS['entry_ship_sprite']
        if name in ('intro_orbit','intro_entry','intro_entry_right'):
            # Orbit animates a separate actor. Keep the hidden default
            # player small so the cinematic sheet is only loaded once.
            if entry:resource['playerSpriteSheetId']=IDS['entry_ship_sprite']
            resource['autoFadeSpeed']=1 if name=='intro_orbit' else 0
        save(f'project/scenes/{name}/scene.gbsres',resource)
    for opening_scene in ('intro_orbit','intro_entry','intro_entry_right'):
        if opening_scene!='intro_orbit':
            # The cinematic hull uses PLAYER's stable VRAM prefix. No
            # duplicate ship/plume allocation is needed in either entry view.
            for old_name in ('orbit_ship','orbit_plume'):
                old=ROOT/f'project/scenes/{opening_scene}/actors/{old_name}.gbsres'
                if old.exists():old.unlink()
            continue
        for name,sprite_name,index,palette in [('orbit_ship','orbit_ship',0,0),('orbit_plume','orbit_plume',1,1)]:
            if opening_scene!='intro_orbit':sprite_name='entry_ship'
            a=actor(name,sprite_name,100,10,index,palette)
            save(f'project/scenes/{opening_scene}/actors/{name}.gbsres',a)
    for i,a in enumerate([actor('rear_tip','rear_tip',75,CATCH_PIXEL,0),actor('ship','ship',112,40,1),actor('exhaust','exhaust',112,86,2,1),actor('arms','arms',43,CATCH_PIXEL,3)]+[actor('banana-'+str(i),'banana',0,0,i+4,2) for i in range(12)]):
        if a['name']=='ship':a['frame']=2
        save('project/scenes/flight/actors/'+a['name']+'.gbsres',a)
    for name,x,index in [('tower_tag',16,16),('tower_arrow',8,17)]:
        a=actor(name,name,x,8,index);a['isPinned']=True
        save(f'project/scenes/flight/actors/{name}.gbsres',a)
    save('project/scenes/title/actors/selector.gbsres',actor('selector','cursor',16,96,0,2))
    for i,y in enumerate((496,516)):
        a=actor('sea-mist-'+str(i),'mist',0,y,18+i)
        a['paletteId']=PALETTE_IDS['sprite_mist']
        save('project/scenes/flight/actors/'+a['name']+'.gbsres',a)
    for i in range(12):
        a=actor('banana-'+str(i),'banana',80,285,i,2)
        save('project/scenes/secured/actors/'+a['name']+'.gbsres',a)
    for a in [actor('ship','catch_ship',82,260,12),actor('arms','girder',68,283,13),
              actor('vent','vapor',0,0,14),actor('steam','vapor',0,0,15)]:
        a['paletteId']=PALETTE_IDS['catch_vent' if a['_index']>=14 else 'catch_steel']
        save('project/scenes/secured/actors/'+a['name']+'.gbsres',a)
    for left_scene,right_scene in [('flight','flight_right'),('secured','secured_right')]:
        for path in (ROOT/'project/scenes'/left_scene/'actors').glob('*.gbsres'):
            a=json.loads(path.read_text())
            sprite_name='arms' if a['name']=='arms' else ('rear_tip' if a['name']=='rear_tip' else None)
            if sprite_name:
                a['spriteSheetId']=IDS[sprite_name+'_right_sprite']
                a['x']=69//8
                if left_scene=='secured':
                    a['spriteSheetId']=IDS['girder_right_sprite']
                    a['x']=44//8
            save(f'project/scenes/{right_scene}/actors/{path.name}',a)
    settings=json.loads((ROOT/'project/settings.gbsres').read_text())
    settings['defaultPlayerSprites']['STARSHIP']=settings['defaultPlayerSprites']['TOPDOWN']
    settings.update(startSceneId=IDS['title'],startX=0,startY=0,colorCorrection='none',defaultBackgroundPaletteIds=[PALETTE_IDS[key] for key in BACKGROUND_SLOTS],defaultSpritePaletteIds=[PALETTE_IDS[key] for key in SPRITE_SLOTS],defaultSpritePaletteId=IDS['steel_palette'],compilerPreset=3000)
    save('project/settings.gbsres',settings)
    print('Assembled native project')

if __name__=='__main__':main()
