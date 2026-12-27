"""Deterministic reference model and checks for the native event implementation."""
from dataclasses import dataclass
import json
from pathlib import Path
from world import TOWER_OFFSET, CATCH_PIXEL, MAX_Y_PIXEL
from propulsion import main_burn, integrate_vertical, charge, trunc_div

START_X, START_Y, TARGET_X, CATCH_Y = 112*16, 40*16, 62*16, CATCH_PIXEL*16
SPAN_LEFT, SPAN_RIGHT = 52*16, 72*16
TANK_CAPACITY, FUEL = 1800, 180
MAX_X, MAX_Y = 144*16, MAX_Y_PIXEL*16

@dataclass
class Flight:
    mode:int=0
    x:int=START_X
    y:int=START_Y
    vx:int=0
    vy:int=8
    tilt:int=0
    fuel:int=FUEL
    arms:int=0
    tick:int=0
    outcome:int=0
    reason:int=0
    score:int=0
    perfect:int=0
    phase:int=2
    side_thrust:int=0
    catch_lock:int=0
    side_clock:int=0
    side_command:int=0
    engine_stage:int=0
    engine_count:int=3
    vertical_fraction:int=0
    fuel_fraction:int=0
    side_fraction:int=0
    main_impulse:int=0
    main_paid:int=0
    tower_side:int=0

def component_scores(s):
    dx=max(SPAN_LEFT-s.x,s.x-SPAN_RIGHT,0)
    align=400 if dx<=32 else max(0,400-(dx-32)*6)
    soft=max(0,400-max(0,abs(s.vx)-1)*50-max(0,s.vy-2)*40)
    fuel=200 if s.fuel>=36 else s.fuel*50//9
    return align,soft,fuel

def step(s,buttons):
    if s.phase!=2: return
    s.tick=(s.tick+1)%24
    prev_y=s.y
    thrust=main_burn(s,'a' in buttons)
    s.side_thrust=0
    left='left' in buttons and 'right' not in buttons
    right='right' in buttons and 'left' not in buttons
    if s.tower_side:left,right=right,left
    command=-1 if left and (s.x>0 or s.vx>0) else (1 if right and (s.x<MAX_X or s.vx<0) else 0)
    if not left and not right and s.vx:command=2 if s.vx<0 else -2
    if command and s.fuel>0:
        if s.side_command!=command:s.side_clock=0
        age=s.side_clock
        s.side_command=command;s.side_thrust=-1 if command<0 else 1
        period=2 if abs(command)==2 else (6 if thrust and s.y>=CATCH_Y-32*16 else 3)
        if age%period==0:
            paid=charge(s,64)
            total=s.side_fraction+s.side_thrust*paid*4
            delta=trunc_div(total,256)
            s.vx+=delta;s.side_fraction=total-delta*256
        s.side_clock=(age+1)%12
        if command==-1:s.tilt=max(-2,s.tilt-1)
        elif command==1:s.tilt=min(2,s.tilt+1)
        elif s.tilt<0:s.tilt+=1
        elif s.tilt>0:s.tilt-=1
    else:
        s.side_command=0;s.side_clock=0
        if s.tilt<0:s.tilt+=1
        elif s.tilt>0:s.tilt-=1
    integrate_vertical(s)
    s.vx=max(-8,min(8,s.vx)); s.vy=max(-8,min(16,s.vy))
    s.x+=s.vx; s.y+=s.vy
    if s.x<0:s.x=0;s.vx=max(0,s.vx)
    elif s.x>MAX_X:s.x=MAX_X;s.vx=min(0,s.vx)
    if s.y<0:s.y=0;s.vy=max(0,s.vy)
    elif s.y>MAX_Y:s.y=MAX_Y;s.vy=min(0,s.vy)
    dx=max(SPAN_LEFT-s.x,s.x-SPAN_RIGHT,0)
    if s.mode==0 or 'b' not in buttons:
        lookahead=max(1,min(96,(CATCH_Y-s.y)//max(s.vy,4)))
        projected=s.x+s.vx*lookahead
        path_error=max(SPAN_LEFT-projected,projected-SPAN_RIGHT,0)
        if s.vy>0 and s.y>=(176+TOWER_OFFSET)*16 and path_error<=96:s.catch_lock=1
        if s.y<(160+TOWER_OFFSET)*16 or path_error>160 or s.vy < -2:s.catch_lock=0
        target=max(1,min(24,(s.y-(176+TOWER_OFFSET)*16)//64+1)) if s.catch_lock else 0
        if s.arms<target:s.arms+=1
        elif s.arms>target:s.arms-=1
    elif 'b' in buttons: s.arms=min(24,s.arms+1)
    else: s.arms=max(0,s.arms-1)
    def fail(reason):
        s.outcome=2;s.reason=reason;s.phase=4;s.side_thrust=0;s.catch_lock=0;s.side_clock=0;s.side_command=0
    if s.x<47*16 and s.y>(240+TOWER_OFFSET)*16: fail(1)
    elif s.mode!=0 and 'b' in buttons and s.arms>=20 and (240+TOWER_OFFSET)*16<=s.y<(268+TOWER_OFFSET)*16 and dx<=8*16: fail(4)
    elif prev_y<CATCH_Y<=s.y and s.vy>0:
        if dx>96 or (s.mode!=0 and abs(s.tilt)>1): fail(3)
        elif s.vy>12 or (s.mode!=0 and (s.vy>8 or abs(s.vx)>6)): fail(2)
        elif s.arms<24: fail(5)
        else:
            s.score=sum(component_scores(s)); s.perfect=int(s.score==1000)
            s.outcome=1;s.phase=3;s.y=CATCH_Y;s.side_thrust=0;s.catch_lock=0;s.side_clock=0;s.side_command=0

def controller(s):
    """Reference pilot; ordinary button inputs, never edits state."""
    buttons=[]
    # Coast until the landing burn is useful; no high-altitude hovering.
    stopping=stopping_distance(s)
    if s.vy>1 and CATCH_Y-s.y<=stopping+48:buttons.append('a')
    error=TARGET_X-s.x
    if error < -32:buttons.append('left')
    elif error > 32:buttons.append('right')
    # Neutral input brakes within the two-pixel alignment band.
    if s.tower_side:buttons=[{'left':'right','right':'left'}.get(b,b) for b in buttons]
    return buttons

def stopping_distance(s):
    """Reference pilot's prediction uses the same staged stopping authority."""
    from dataclasses import replace
    probe=replace(s)
    for _ in range(320):
        if probe.vy<=1 or not probe.fuel:break
        main_burn(probe,True);integrate_vertical(probe)
        probe.y+=max(0,probe.vy)
    return max(0,probe.y-s.y)

def run(mode=0, policy=controller, limit=4000, tower_side=0):
    s=Flight(mode=mode,tower_side=tower_side); trace=[]
    for f in range(limit):
        buttons=policy(s)
        trace.append(buttons)
        step(s,buttons)
        if s.outcome: break
    return s,trace

def compress(trace):
    chunks=[]
    for buttons in trace:
        if chunks and chunks[-1]['buttons']==buttons: chunks[-1]['frames']+=1
        else: chunks.append({'buttons':buttons,'frames':1})
    return chunks

def checks():
    result={}
    for mode in (0,1):
        s,trace=run(mode)
        assert s.outcome==1,(mode,s)
        assert s.score==1000,(mode,s,component_scores(s))
        assert 400<=len(trace)<=850,(mode,len(trace))
        result['normal' if mode==0 else 'hard']={'frames':len(trace),'seconds':round(len(trace)/60,2),'final':vars(s),'inputs':compress(trace)}
    right,trace=run(1,tower_side=1)
    assert right.outcome==1 and right.score==1000
    assert right.fuel==result['hard']['final']['fuel']
    result['hard_right']={'frames':len(trace),'seconds':round(len(trace)/60,2),'final':vars(right),'inputs':compress(trace)}
    s,_=run(policy=lambda s:[])
    assert s.outcome==2
    early,_=run(1,lambda s:['b']+controller(s))
    assert early.reason==4,early
    late,_=run(1,lambda s:[b for b in controller(s) if b!='b'])
    assert late.outcome==1 and late.score==1000,late
    manual,_=run(1,lambda s:controller(s)+(['b'] if s.y>=(268+TOWER_OFFSET)*16 else []))
    assert manual.outcome==1 and manual.score==1000,manual
    frozen=Flight(phase=6); before=vars(frozen).copy(); step(frozen,['a','left','b']); assert vars(frozen)==before
    empty=Flight(fuel=0); step(empty,['a']); assert empty.fuel==0
    coast=Flight(y=CATCH_Y-1,x=TARGET_X,fuel=0,arms=24,tick=0); step(coast,['b']); assert coast.outcome==1
    fast=Flight(mode=1,y=CATCH_Y-1,x=TARGET_X,vy=12,arms=24); step(fast,['b']); assert fast.reason==2
    rough=Flight(y=CATCH_Y-1,x=TARGET_X,vy=12,arms=24);step(rough,[])
    assert rough.outcome==1 and rough.score==600 and not rough.perfect
    hovering=Flight(x=TARGET_X,y=CATCH_Y-12,vy=0,arms=23,catch_lock=1)
    step(hovering,[]);assert hovering.arms==24 and hovering.outcome==0
    unpowered,_=run(policy=lambda s:['left'] if s.x>TARGET_X+32 else [])
    assert unpowered.reason==2 and unpowered.score==0,unpowered
    recovered,_=run(policy=controller)
    assert recovered.outcome==1 and recovered.score>0,recovered
    miss=Flight(y=CATCH_Y-1,x=SPAN_RIGHT+128,arms=24); step(miss,[]); assert miss.reason==3
    # Full score means all three components are in their perfect bands.
    imperfect=Flight(x=SPAN_RIGHT+33,vy=2,fuel=1000)
    assert sum(component_scores(imperfect))<1000
    # Releasing B reverses closure, preserving physics progression.
    reversing=Flight(mode=1,arms=12); step(reversing,[]); assert reversing.arms==11
    native_parity(result)
    return result

def native_parity(evidence):
    """Interpret generated native events and compare every frame to the model.

    This catches event-branch divergence and reset errors; it does not replace a
    genuine ROM/emulator check, which is the integrator's responsibility.
    """
    import ast, re
    from common import V
    import gameplay
    ids_to_names={value:name for name,value in V.items()}
    def evaluate(expression,env):
        expression=re.sub(r'\$(\d+)\$',lambda m:ids_to_names[m[1]],expression)
        expression=expression.replace('&&',' and ').replace('||',' or ')
        return int(eval_node(ast.parse(expression,mode='eval').body,env))
    def eval_node(node,env):
        if isinstance(node,ast.Constant): return node.value
        if isinstance(node,ast.Name): return env[node.id]
        if isinstance(node,ast.UnaryOp):
            val=eval_node(node.operand,env)
            return -val if isinstance(node.op,ast.USub) else +val
        if isinstance(node,ast.Call):
            return {'min':min,'max':max,'abs':abs}[node.func.id](*[eval_node(a,env) for a in node.args])
        if isinstance(node,ast.BinOp):
            a,b=eval_node(node.left,env),eval_node(node.right,env)
            if isinstance(node.op,ast.Add): return a+b
            if isinstance(node.op,ast.Sub): return a-b
            if isinstance(node.op,ast.Mult): return a*b
            if isinstance(node.op,ast.Div): return int(a/b)
            if isinstance(node.op,ast.Mod): return a%b
        if isinstance(node,ast.BoolOp):
            values=[bool(eval_node(v,env)) for v in node.values]
            return all(values) if isinstance(node.op,ast.And) else any(values)
        if isinstance(node,ast.Compare):
            a,b=eval_node(node.left,env),eval_node(node.comparators[0],env)
            op=node.ops[0]
            return {ast.Eq:a==b,ast.NotEq:a!=b,ast.Lt:a<b,ast.LtE:a<=b,ast.Gt:a>b,ast.GtE:a>=b}[type(op)]
        raise ValueError(ast.dump(node))
    def execute(events,env,buttons):
        for event in events:
            command,args=event['command'],event['args']
            if command=='EVENT_SET_VALUE': env[ids_to_names[args['variable']]]=args['value']['value']
            elif command=='EVENT_VARIABLE_MATH_EVALUATE': env[ids_to_names[args['variable']]]=evaluate(args['expression'],env)
            elif command=='EVENT_IF':
                condition = args['condition']
                kind = condition['type']
                if kind == 'expression':
                    val = evaluate(condition['value'], env)
                else:
                    a = env[ids_to_names[condition['valueA']['value']]]
                    b = condition['valueB']['value']
                    val = {'eq':a==b,'ne':a!=b,'lt':a<b,'gt':a>b,'lte':a<=b,'gte':a>=b}[kind]
                execute(event['children']['true' if val else 'false'],env,buttons)
            elif command=='EVENT_IF_INPUT': execute(event['children']['true' if any(b in buttons for b in args['input']) else 'false'],env,buttons)
            elif command in ('EVENT_ACTOR_SET_ANIMATE','EVENT_ACTOR_SHOW','EVENT_ACTOR_HIDE'): pass
            else: raise ValueError('Unexpected native command '+command)
    init,native_tick=gameplay.init_attempt(),gameplay.tick()
    for mode,name,side in [(0,'normal',0),(1,'hard',0),(1,'hard_right',1)]:
        env={name:0 for name in V};env['mode']=mode;env['tower_side']=side
        execute(init,env,[]); reference=Flight(mode=mode,tower_side=side)
        frame=0
        for segment in evidence[name]['inputs']:
            for _ in range(segment['frames']):
                buttons=segment['buttons'];step(reference,buttons);execute(native_tick,env,buttons)
                frame+=1
                for key,value in vars(reference).items():
                    assert env[key]==value,(name,frame,key,env[key],value)
        # Repeat after a completed run: attempts reset, mode and records survive.
        best=env['best_normal' if mode==0 else 'best_hard']
        assert best==1000
        execute(init,env,[])
        assert env['outcome']==0 and env['arms']==0 and env['fuel']==FUEL
        assert env['mode']==mode and env['best_normal' if mode==0 else 'best_hard']==1000
        assert env['tower_side']==side

if __name__=='__main__':
    evidence=checks()
    out=Path(__file__).with_name('reference_inputs.json')
    out.write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps({mode:{k:v for k,v in data.items() if k!='inputs'} for mode,data in evidence.items()},indent=2))
