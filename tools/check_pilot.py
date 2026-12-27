"""Input-only emulator checks for Starship Catch. Run from project root."""
from check_recorder import Boot
from pathlib import Path
from io import BytesIO
ROM=Path('build/rom/starship-catch.gb')
out=Path('artifacts/pilot')
out.mkdir(parents=True,exist_ok=True)
def start(hard=False):
    b=Boot(ROM,bytes(32768),out)
    if hard:b.tap('down')
    else:b.capture('menu')
    b.tap('start',0)
    b.wait(lambda:b.read('phase')==2 and not b.read('entry_pending'))
    return b
def signed(n):
    return n-65536 if n>32767 else n

def check_scanlines(game):
    # An 8x16 object consumes a slot even when its X position is off screen.
    rows = [0] * 144
    for y in game.memory[0xfe00:0xfea0:4]:
        for row in range(max(0, y - 16), min(144, y)):
            rows[row] += 1
    peak = max(rows)
    assert peak <= 10, (game.frame_count, rows.index(peak), peak)


def fly(b,burn=31,grip=25,cap='',coast=False,presses=(0,),side_at=None):
    g=b.game
    v=b.read
    held=set()
    shots=set()
    trigger=None
    age=0
    for i in range(950):
        if v('outcome'):break
        x=v('x')-992
        vx=signed(v('vx'))
        alt=v('altitude')
        keys=set()
        stop=x+vx*(abs(vx)-1)*1.5
        if abs(stop)>8 or vx:
            cmd=-1 if stop>8 else 1 if stop< -8 else (1 if vx<0 else -1)
            if (vx*cmd<0 or abs(vx)<8) and (not coast or i<23):
                keys.add('left' if (cmd<0)^bool(v('tower_side')) else 'right')
        if side_at and alt<=side_at:
            keys={'left' if v('tower_side') else 'right'}
        if alt<=burn or 'a' in held:keys.add('a')
        if trigger is None and alt<=grip:trigger=i
        if trigger is not None and i-trigger in presses:keys.add('b')
        for k in keys-held:g.button_press(k)
        for k in held-keys:g.button_release(k)
        held=keys
        if cap and alt in [250,42,14,6] and alt not in shots:
            shots.add(alt)
            b.capture(cap+str(alt))
        before = v('tick')
        g.tick(1,True,False)
        check_scanlines(g)
        # A display frame can finish before the next physics update.
        if cap and trigger is not None and not v('outcome') and v('tick') != before:
            age += 1
            if age in (1,8,16,24,32,36,44,52,60,68,76,84):
                print('stroke',age,v('altitude'),v('arms'))
                b.capture(cap+'-stroke%d'%age)
            assert v('arms') == min(24, (3 * age + 1) // 4), (age, v('arms'))
    for k in held:g.button_release(k)
    return [v(k) for k in ('outcome','reason','x','vy','fuel','arms','score')]
def run(hard,n=14):
    b=start(hard)
    v=b.read
    for leg in range(n):
        initial=[v(k) for k in ('streak','x','y','vx','fuel','mode')]
        r=fly(b,31 if initial[4]>=85 else 29,48,'hud' if not leg and hard else '')
        print(hard,leg,initial,r,flush=True)
        assert r[0]==1
        b.wait(lambda:v('panel')==12,1000)
        if leg==0:
            b.game.tick(10,True,False)
            b.capture('report')
        b.wait(lambda:v('phase')==2 and not v('outcome'),500)
        assert v('streak')==leg+1
    b.game.stop(False)
def misses():
    b=start()
    g=b.game
    save=BytesIO()
    g.save_state(save)
    for args in [(31,0),(31,90),(15,25),(70,25),(31,25,'',True)]:
        save.seek(0)
        g.load_state(save)
        r=fly(b,*args)
        print(args,r,flush=True)
        assert r[0]==2
        g.tick(2,True,False)
    g.stop(False)
def retry():
    b=start(True)
    v=b.read
    try:
        assert fly(b)[0]==1
        b.wait(lambda:v('phase')==2 and not v('outcome'),1300)
        assert v('streak')==1 and v('fuel')==99
        assert fly(b,31,0)[1]==5
        b.wait(lambda:v('panel')==6)
        b.game.tick(12,True,False)
        b.capture('late')
        b.tap('a',0)
        b.wait(lambda:v('phase')==2 and not v('outcome'))
        assert v('streak')==0 and v('fuel')==102
        print('Hard retry resets streak and fuel')
    finally:b.game.stop(False)

def timing(hard):
    cue=48
    b=start(hard)
    g=b.game
    try:
        state=BytesIO()
        g.save_state(state)
        def attempt(alt,presses=(0,),burn=31,cap='',side_at=None):
            state.seek(0)
            g.load_state(state)
            result=fly(b,burn,alt,cap=cap,presses=presses,side_at=side_at)
            if result[1]==4:
                assert b.read('altitude')==32, b.read('altitude')
                b.wait(lambda:b.read('panel')==6)
                g.tick(12,True,False)
                b.capture('blocked')
            g.tick(2,True,False)
            return result
        good=attempt(cue)
        assert good[0]==1 and good[5]==24,good
        assert attempt(cue,range(200))==good
        assert attempt(cue,(0,4,8,17))==good
        assert attempt(25)==good
        assert attempt(24)==good
        assert attempt(50)==good
        assert attempt(62)==good
        assert attempt(90)[1]==4
        for burn in (31,36,38):
            r=attempt(31,burn=burn,cap='slow' if hard and burn==38 else '')
            print('screenshot',hard,burn,r)
            assert r[0]==1,r
        assert attempt(48,burn=15)[1]==2
        assert attempt(1)[1]==5
        assert attempt(48,burn=38,side_at=10)[1]==3
        if not hard:
            drift=attempt(48,burn=38,side_at=4)
            assert drift[1]==2 and drift[3]<=7 and abs(drift[2]-992)<=112,drift
        print('Tap, hold, repeated presses, early and late passed',hard)
    finally:g.stop(False)

if __name__=='__main__':
    timing(False)
    timing(True)
    run(False)
    run(True)
    misses()
    retry()
