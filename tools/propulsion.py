"""Assumed landing model. Integer Q256 impulse and propellant accounting.

180 units represent 45 t, with 150 t dry mass and 250 tf per lit engine.
The HUD intentionally retains its game-scale 10% start. Full engine flow is
0.375 units/update, approximating 330 s Isp at7.5physical seconds/game second.
"""
GRAVITY_Q = 21
from world import TOWER_OFFSET
ENGINE_FLOW_Q = 96
SIDE_PULSE_COST_Q = 64

def trunc_div(a,b):
    return a//b if a>=0 else -((-a)//b)

def charge(s,requested):
    available=max(0,s.fuel*256-s.fuel_fraction)
    paid=min(available,requested)
    available-=paid
    s.fuel=(available+255)//256
    s.fuel_fraction=s.fuel*256-available
    return paid

def main_burn(s,request):
    # Reduction follows both height and velocity. Reacquire braking authority
    # when descent increases, rather than blindly shedding engines by height.
    if s.vy>=12:s.engine_stage=0
    elif s.engine_stage==2 and s.vy>=8:s.engine_stage=1
    elif s.engine_stage==1 and s.vy>=10:s.engine_stage=0
    elif s.engine_stage==0 and s.y>=(192+TOWER_OFFSET)*16 and s.vy<=6:s.engine_stage=1
    elif s.engine_stage==1 and s.vy<=3:s.engine_stage=2
    s.engine_count=3-s.engine_stage
    s.main_impulse=0;s.main_paid=0
    if request and s.fuel:
        impulse=21000*s.engine_count//(600+s.fuel)
        cost=ENGINE_FLOW_Q*s.engine_count
        s.main_paid=charge(s,cost)
        s.main_impulse=impulse*s.main_paid//cost
    return bool(s.main_paid)

def integrate_vertical(s):
    total=s.vertical_fraction+GRAVITY_Q-s.main_impulse
    delta=trunc_div(total,256)
    s.vy+=delta
    s.vertical_fraction=total-delta*256
    # Saturate outward fractional momentum at each speed limit.
    if s.vy>=16:
        s.vy=16
        s.vertical_fraction=min(0,s.vertical_fraction)
    elif s.vy<=-8:
        s.vy=-8
        s.vertical_fraction=max(0,s.vertical_fraction)
