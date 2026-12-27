"""Shared native GB Studio resource builders. Source, not generated game data."""
import uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
NS = uuid.UUID('79f3bb9a-225f-401c-9917-12a421d72245')
def uid(name): return str(uuid.uuid5(NS, name))
NAMES = 'mode phase x y vx vy prev_y tilt fuel thrust arms tick px py cam_y outcome reason score perfect best_normal best_hard align_score soft_score fuel_score abs_vx abs_vy dx temp temp2 timer choice intro_skip input_latch fuel_percent speed drift altitude arm_percent score_percent hud_tick best_percent pause_choice'.split()
NAMES += ['hud_thread','layer_set']
NAMES += ['side_thrust']
NAMES += ['catch_lock']
NAMES += ['side_clock','side_command']
NAMES += ['entry_pending']
NAMES += ['engine_stage','engine_count','vertical_fraction','fuel_fraction','side_fraction','main_impulse','main_paid']
NAMES += ['tower_side', 'streak', 'panel', 'panel_new', 'cursor_cue']
V = {name: str(i+1) for i,name in enumerate(NAMES)}
IDS = {name:uid(name) for name in ['flight','title','ship','exhaust','arms','banana','ship_sprite','exhaust_sprite','arms_sprite','banana_sprite','flight_bg','title_bg','steel_palette','exhaust_palette','banana_palette','coast_palette']}
IDS.update({name:uid(name) for name in ['secured','secured_bg','rear_tip','rear_tip_sprite']})
IDS.update({name:uid(name) for name in ['intro_orbit','intro_orbit_bg','orbit_ship','orbit_ship_sprite']})
IDS.update({name:uid(name) for name in ['intro_entry','intro_entry_bg','orbit_plume','orbit_plume_sprite']})
IDS.update({name:uid(name) for name in ['intro_entry_right','intro_entry_right_bg']})
for name in ('panorama','panorama_right'):
    IDS[name]=uid(name)
    IDS[name+'_bg']=uid(name+'_bg')
IDS['cursor_sprite']=uid('cursor_sprite')
IDS['mist_sprite']=uid('mist_sprite')
IDS['entry_ship_sprite']=uid('entry_ship_sprite')
IDS['handoff_ship_sprite']=uid('handoff_ship_sprite')
IDS.update({name:uid(name) for name in ['tower_tag','tower_arrow','tower_tag_sprite','tower_arrow_sprite']})
IDS.update({name:uid(name) for name in ['flight_right','flight_right_bg','secured_right','secured_right_bg','arms_right_sprite','rear_tip_right_sprite']})
for key in ('catch_ship','girder','girder_right','vapor'):
    IDS[key+'_sprite']=uid(key+'_sprite')
_counter=0
def reserve_event_ids(end):
    global _counter
    if _counter>end:raise ValueError('Overlapping event ID ranges')
    _counter=end

def replay_events(build):
    """Allocate new replay events outside the original editor ID range."""
    global _counter
    previous = _counter
    try:
        _counter = 10000 + previous * 100
        return build()
    finally:
        _counter = previous

def E(command,args=None,**children):
    global _counter
    _counter+=1
    out={'id':uid('event-'+str(_counter)), 'command':command,'args':args or {}}
    if children: out['children']=children
    return out
def num(x): return {'type':'number','value':x}
def var(name): return {'type':'variable','value':V[name]}
def setv(name,value): return E('EVENT_SET_VALUE',{'variable':V[name],'value':num(value)})
def mathv(name,expression):
    for key in sorted(V,key=len,reverse=True): expression=expression.replace('{'+key+'}','$'+V[key]+'$')
    return E('EVENT_VARIABLE_MATH_EVALUATE',{'variable':V[name],'expression':expression})
def iff(name, op, value, yes, no=None):
    kinds = {'==': 'eq', '!=': 'ne', '<': 'lt', '<=': 'lte', '>': 'gt', '>=': 'gte'}
    other = var(value) if isinstance(value, str) else num(value)
    return E('EVENT_IF', {'condition': {'type': kinds[op], 'valueA': var(name), 'valueB': other}},
             true=yes, false=no or [])


def inp(buttons,yes,no=None): return E('EVENT_IF_INPUT',{'input':buttons},true=yes,false=no or [])
def wait(frames=1): return E('EVENT_WAIT',{'units':'frames','frames':num(frames)})
def pos(actor,x,y): return E('EVENT_ACTOR_SET_POSITION',{'actorId':IDS.get(actor,actor),'x':var(x) if isinstance(x,str) else num(x),'y':var(y) if isinstance(y,str) else num(y),'units':'pixels'})
def show(actor): return E('EVENT_ACTOR_SHOW',{'actorId':IDS.get(actor,actor)})
def hide(actor): return E('EVENT_ACTOR_HIDE',{'actorId':IDS.get(actor,actor)})
def frame(actor,index): return E('EVENT_ACTOR_SET_FRAME',{'actorId':IDS.get(actor,actor),'frame':num(index)})
def text(s): return E('EVENT_TEXT',{'text':s})
# Hide VRAM replacement on ordinary scene switches. The matched entry
# handoff uses its own continuous scene change in orbital_intro.py.
def transition(scene,fade_speed=1):
    def switch(name):
        return E('EVENT_SWITCH_SCENE',{'sceneId':IDS[name],'x':num(0),'y':num(0),'direction':'down','fadeSpeed':str(fade_speed)})
    if scene in ('flight','secured','panorama','intro_entry'):
        return iff('tower_side','==',1,[switch(scene+'_right')],[switch(scene)])
    return switch(scene)
