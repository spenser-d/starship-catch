"""Native, editor-readable GB Studio flight events (no custom runtime engine)."""
from world import TOWER_OFFSET, CATCH_PIXEL, MAX_Y_PIXEL, CAMERA_MAX
from common import E, V, IDS, num, var, setv, mathv, iff, inp, pos, show, hide

FUEL_CAPACITY=1800
LANDING_RESERVE=180
CATCH_X=62*16
CATCH_Y=CATCH_PIXEL*16
REASONS={1:'TOWER STRIKE',2:'TOO FAST',3:'MISSED ALIGNMENT',4:'EARLY CLOSURE',5:'LATE CLOSURE',6:'MISSED TOWER',7:'OUT OF BOUNDS'}

def branch(expression,yes,no=None):
    for key in sorted(V,key=len,reverse=True):
        expression=expression.replace('{'+key+'}','$'+V[key]+'$')
    return E('EVENT_IF', {'condition': {'type': 'expression', 'value': expression}},
             true=yes, false=no or [])

def _frame(actor,value):
    return E('EVENT_ACTOR_SET_FRAME',{'actorId':IDS[actor],'frame':var(value)})

def fail(reason):
    return [setv('outcome',2),setv('reason',reason),setv('phase',4),setv('thrust',0),setv('side_thrust',0),setv('catch_lock',0),setv('side_clock',0),setv('side_command',0)]

def secure():
    return [
        mathv('align_score','400 - max(0, {dx} - 32) * 6'),
        mathv('align_score','max(0, {align_score})'),
        mathv('soft_score','max(0, 400 - max(0, {abs_vx} - 1) * 50 - max(0, {vy} - 2) * 40)'),
        iff('fuel','>=',36,[setv('fuel_score',200)],[mathv('fuel_score','{fuel} * 50 / 9')]),
        mathv('score','{align_score} + {soft_score} + {fuel_score}'),
        iff('score','==',1000,[setv('perfect',1)],[setv('perfect',0)]),
        iff('mode','==',0,
            [branch('{score} > {best_normal}',[mathv('best_normal','{score}')])],
            [branch('{score} > {best_hard}',[mathv('best_hard','{score}')])]),
        setv('outcome',1),setv('phase',3),setv('thrust',0),setv('side_thrust',0),setv('catch_lock',0),setv('side_clock',0),setv('side_command',0),setv('y',CATCH_Y),
    ]

def init_attempt(phase=2):
    """Preserves mode and both session records. All attempt state is reset."""
    values={
        'phase':phase,'x':112*16,'y':40*16,'vx':0,'vy':8,'prev_y':40*16,
        'tilt':0,'fuel':LANDING_RESERVE,'thrust':0,'arms':0,'tick':0,
        'px':112,'py':40,'cam_y':88,'outcome':0,'reason':0,'score':0,
        'perfect':0,'align_score':0,'soft_score':0,'fuel_score':0,
        'abs_vx':0,'abs_vy':8,'dx':40*16,'temp':0,'temp2':0,
        'timer':0,'input_latch':0,'fuel_percent':10,'speed':30,'drift':0,
        'altitude':CATCH_PIXEL-40,'arm_percent':0,'score_percent':0,'hud_tick':0,
        'side_thrust':0,
        'catch_lock':0,
        'side_clock':0,'side_command':0,
        'engine_stage':0,'engine_count':3,'vertical_fraction':0,
        'fuel_fraction':0,'side_fraction':0,'main_impulse':0,'main_paid':0,
    }
    return [setv(k,v) for k,v in values.items()]+[show('ship'),show('arms'),hide('exhaust')]

def tick():
    """Exactly one simulation frame; caller supplies wait and pause handling."""
    flight=[
        mathv('tick','({tick} + 1) % 24'),
        mathv('prev_y','{y}'),
        setv('side_thrust',0),
        setv('thrust',0),
        *main_burn_events(),
        *steering_events(),
        mathv('vertical_fraction','{vertical_fraction}+21-{main_impulse}'),
        mathv('temp','{vertical_fraction}/256'),mathv('vy','{vy}+{temp}'),
        mathv('vertical_fraction','{vertical_fraction}-{temp}*256'),
        mathv('vx','max(-8, min(8, {vx}))'),
        mathv('vy','max(-8, min(16, {vy}))'),
        iff('vy','==',16,[mathv('vertical_fraction','min(0,{vertical_fraction})')]),
        iff('vy','==',-8,[mathv('vertical_fraction','max(0,{vertical_fraction})')]),
        mathv('x','{x} + {vx}'),mathv('y','{y} + {vy}'),
        iff('x','<',0,[setv('x',0),mathv('vx','max(0,{vx})')]),
        iff('x','>',2304,[setv('x',2304),mathv('vx','min(0,{vx})')]),
        iff('y','<',0,[setv('y',0),mathv('vy','max(0,{vy})')]),
        iff('y','>',8064,[setv('y',8064),mathv('vy','min(0,{vy})')]),
        mathv('dx','max(0,max(832-{x},{x}-1152))'),
        mathv('abs_vx','abs({vx})'),mathv('abs_vy','abs({vy})'),
        branch('{mode}==0',auto_arms(),[
            inp(['b'],[mathv('arms','min(24, {arms} + 1)')],auto_arms())
        ]),
        branch('{x} < 752 && {y} > 6912',fail(1),[
                inp(['b'],[branch('{mode} != 0 && {arms} >= 20 && {y} >= 6912 && {y} < 7360 && {dx} <= 128',fail(4))]),
                branch('{phase} == 2',[
                    branch(f'{{prev_y}} < {CATCH_Y} && {{y}} >= {CATCH_Y} && {{vy}} > 0',[
                        branch('{dx} > 96 || ({mode} != 0 && abs({tilt}) > 1)',fail(3),[
                            branch('{vy} > 12 || ({mode} != 0 && ({vy} > 8 || {abs_vx} > 6))',fail(2),[
                                iff('arms','<',24,fail(5),secure())
                            ])
                        ])
                    ])
                ])
        ]),
    ]
    return [iff('phase','==',2,flight)]

def auto_arms():
    return [
        mathv('temp','max(1,min(96,(7424-{y})/max(4,{vy})))'),
        mathv('temp2','{x}+{vx}*{temp}'),
        mathv('temp2','max(0,max(832-{temp2},{temp2}-1152))'),
        branch('{vy}>0 && {y}>=5888 && {temp2}<=96',[setv('catch_lock',1)]),
        branch('{y}<5632 || {temp2}>160 || {vy} < -2',[setv('catch_lock',0)]),
        iff('catch_lock','==',1,[mathv('temp','max(1,min(24,({y}-5888)/64+1))')],[setv('temp',0)]),
        branch('{arms}<{temp}',[mathv('arms','{arms}+1')],[branch('{arms}>{temp}',[mathv('arms','{arms}-1')])])
    ]

def steering_events():
    def upright():
        return [iff('tilt','<',0,[mathv('tilt','{tilt}+1')],[iff('tilt','>',0,[mathv('tilt','{tilt}-1')])])]
    def neutral_command():
        return [iff('vx','<',0,[setv('temp',2)],[iff('vx','>',0,[setv('temp',-2)])])]
    left=[branch('{x}>0 || {vx}>0',[setv('temp',-1)])]
    right=[branch('{x}<2304 || {vx}<0',[setv('temp',1)])]
    burn=[
        branch('{side_command}!={temp}',[setv('side_clock',0)]),
        mathv('side_command','{temp}'),
        iff('temp','<',0,[setv('side_thrust',-1)],[setv('side_thrust',1)]),
        branch('({side_clock}%2==0 && abs({temp})==2) || (abs({temp})==1 && '
               '({side_clock}%6==0 || (({thrust}==0 || {y}<6912) && {side_clock}%3==0)))',
            charge_events('temp2','64') + [
                mathv('side_fraction','{side_fraction}+{side_thrust}*{temp2}*4'),
                mathv('temp2','{side_fraction}/256'),mathv('vx','{vx}+{temp2}'),
                mathv('side_fraction','{side_fraction}-{temp2}*256')]),
        mathv('side_clock','({side_clock}+1)%12'),
        iff('temp','==',-1,[mathv('tilt','max(-2,{tilt}-1)')],[
            iff('temp','==',1,[mathv('tilt','min(2,{tilt}+1)')],upright())])
    ]
    return [setv('temp',0),
        branch('{tower_side}==1',[
            inp(['right'],[inp(['left'],neutral_command(),left)],[inp(['left'],right,neutral_command())])],[
            inp(['left'],[inp(['right'],neutral_command(),left)],[inp(['right'],right,neutral_command())])]),
        branch('{temp}!=0 && {fuel}>0',burn,[setv('side_clock',0),setv('side_command',0)]+upright())]

def charge_events(paid,cost):
    # Avoid signed16-bit overflow from180*256 in the native event reference.
    return [mathv(paid,cost),iff('fuel','<',3,[
        mathv(paid,'min({'+paid+'},max(0,{fuel}*256-{fuel_fraction}))')]),
        mathv('fuel_fraction','{fuel_fraction}+{'+paid+'}'),
        mathv('fuel','{fuel}-{fuel_fraction}/256'),
        mathv('fuel_fraction','{fuel_fraction}%256')]

def main_burn_events():
    stages=branch('{vy}>=12',[setv('engine_stage',0)],[
        branch('{engine_stage}==2 && {vy}>=8',[setv('engine_stage',1)],[
            branch('{engine_stage}==1 && {vy}>=10',[setv('engine_stage',0)],[
                branch('{engine_stage}==0 && {y}>=6144 && {vy}<=6',[setv('engine_stage',1)],[
                    branch('{engine_stage}==1 && {vy}<=3',[setv('engine_stage',2)])])])])])
    burning=[setv('thrust',1),
        mathv('main_impulse','(21000/(600+{fuel}))*{engine_count}+(21000%(600+{fuel}))*{engine_count}/(600+{fuel})')]+\
        charge_events('main_paid','96*{engine_count}')+[
        mathv('main_impulse','{main_impulse}*{main_paid}/(96*{engine_count})')]
    return [stages,mathv('engine_count','3-{engine_stage}'),setv('main_impulse',0),setv('main_paid',0),
        iff('input_latch','==',0,[inp(['a'],[iff('fuel','>',0,burning)])])]

def render():
    """Position actors, advance frame poses, move camera instantly, update HUD data."""
    return [
        mathv('px','{x} / 16'),mathv('py','{y} / 16'),
        iff('tower_side','==',1,[mathv('px','(2304-{x})/16')]),
        pos('ship','px','py'),
        mathv('temp','({vx}*(1-2*{tower_side})/3+5)%5'),_frame('ship','temp'),
        mathv('temp2','{py} + 46'),pos('exhaust','px','temp2'),
        mathv('temp','(3-{engine_count})*4+{tick}/6'),_frame('exhaust','temp'),
        iff('thrust','==',1,[show('exhaust')],[hide('exhaust')]),
        mathv('temp','{arms} / 3'),_frame('arms','temp'),
        iff('tower_side','==',1,[pos('arms',69,CATCH_PIXEL)],[pos('arms',43,CATCH_PIXEL)]),
        mathv('cam_y','max(72, min(504, {py} + 48))'),
        E('EVENT_CAMERA_SET_POSITION',{'x':num(0),'y':{'type':'sub','valueA':var('cam_y'),'valueB':num(72)},'units':'pixels'}),
        mathv('fuel_percent','({fuel}+9) / 18'),
        mathv('speed','abs({vy}) * 60 / 16'),
        mathv('drift','{vx} * 60 / 16'),
        mathv('altitude','max(0, 464 - {py})'),
        mathv('arm_percent','{arms} * 100 / 24'),
        mathv('score_percent','{score} / 10'),
        iff('mode','==',0,[mathv('best_percent','{best_normal} / 10')],[mathv('best_percent','{best_hard} / 10')]),
    ]
