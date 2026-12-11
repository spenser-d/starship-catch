"""Compile the exact production C against small host adapters; compare all ticks.

No cartridge/build/emulator calls. This validates arithmetic and state-machine
parity; genuine GB Studio/GBDK build and emulator checks remain separate.
"""
import ctypes, json, random, subprocess, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from common import V
from world import TOWER_OFFSET, CATCH_PIXEL
from simulate_gameplay import Flight, controller, step, MAX_X, MAX_Y, FUEL

def main():
    plugin=Path(__file__).resolve().parents[1]
    names=list(V)
    with tempfile.TemporaryDirectory(prefix='starship-native-') as tmp:
        tmp=Path(tmp);(tmp/'data').mkdir()
        (tmp/'data/game_globals.h').write_text('\n'.join(f'#define VAR_{name.upper()} {i}' for i,name in enumerate(names))+'\n')
        host_cc = ['cc', '-O2', '-Wno-unknown-pragmas', '-DSTARSHIP_HOST_TEST',
                   '-I'+str(tmp), '-I'+str(plugin/'tests'), '-I'+str(plugin/'engine/include')]
        for test in ('hud', 'sound'):
            subprocess.run(host_cc + [str(plugin/f'tests/{test}_test.c'), '-o', str(tmp/test)], check=True)
            subprocess.run([str(tmp/test)], check=True)
        library=tmp/'starship.so'
        subprocess.run(host_cc + ['-shared', '-fPIC', str(plugin/'engine/src/states/starship.c'),
                                  '-o', str(library)], check=True)
        dll=ctypes.CDLL(str(library))
        memory=(ctypes.c_int16*128).in_dll(dll,'script_memory')
        buttons=ctypes.c_uint8.in_dll(dll,'host_input')
        index={name:i for i,name in enumerate(names)}
        evidence={'hud': 'mirrored alignment, speed bands, reserve and closure meters passed'}
        evidence['sound']='panning, stage changes, music gating, cutoff and restart passed'
        def reset(s):
            for i in range(128): memory[i]=0
            for name,value in vars(s).items(): memory[index[name]]=value
            dll.starship_init()
        class Point(ctypes.Structure):
            _fields_=[('x',ctypes.c_uint16),('y',ctypes.c_uint16)]
        class Actor(ctypes.Structure):
            _fields_=[('flags',ctypes.c_uint8),('pos',Point),('frame',ctypes.c_uint8),('frame_start',ctypes.c_uint8),('anim_tick',ctypes.c_uint8)]
        actors=(Actor*21).in_dll(dll,'actors')
        camera_y=ctypes.c_uint16.in_dll(dll,'camera_y')
        def native(s,pressed):
            reset(s)
            buttons.value=sum({'left':1,'right':2,'a':4,'b':8}[b] for b in pressed)
            step(s,pressed);dll.starship_update()
            for name,value in vars(s).items():
                assert memory[index[name]]==value,('control',name,memory[index[name]],value)
            return s
        # Steering responds on the first update, without engine thrust.
        for direction,sign in [('left',-1),('right',1)]:
            s=native(Flight(),[direction])
            assert s.vx==sign and s.tilt==sign and s.x==112*16+sign
            assert s.fuel==FUEL and s.fuel_fraction==64 and s.side_thrust==sign
            expected=(5 if sign>0 else 10)+(s.tilt+2)+(10 if s.tick&2 else 0)
            assert actors[2].frame==expected,'Jet must exit opposite acceleration'
        s=Flight()
        for _ in range(4):native(s,['left'])
        assert s.vx==-2,'The massive hull must not jump to full lateral speed'
        for _ in range(18):native(s,['left'])
        assert s.vx==-8,'Full side speed takes22updates'
        release_x=s.x
        for _ in range(15):native(s,[])
        assert s.vx==0 and s.tilt==0 and release_x-s.x==56
        assert s.fuel==FUEL-4 and s.fuel_fraction==0,'Sixteen delivered RCS impulses cost four reserve units'
        economical=Flight()
        for _ in range(32):native(economical,['right'])
        assert economical.fuel*256-economical.fuel_fraction==FUEL*256-11*64,'Small side jets pay only for delivered impulse'
        s=Flight(vx=8,tilt=2)
        native(s,['left']);assert s.vx==7,'Opposite thrust counters momentum before reversing it'
        for _ in range(24):native(s,['left'])
        assert s.vx<0 and s.tilt==-2
        s=native(Flight(vx=4,tilt=2),['left','right'])
        assert s.vx==3 and s.tilt==1 and s.side_thrust==-1 and s.fuel_fraction==64
        s=Flight(vx=-5)
        native(s,['right']);assert s.vx==-4 and s.side_command==1
        native(s,[]);assert s.vx==-3 and s.side_command==2,'A new brake command responds immediately, even with the same exhaust direction'
        # Main and side engines each pay, never overspend the final fuel unit.
        s=native(Flight(),['a','left'])
        assert s.fuel==FUEL-1 and s.fuel_fraction==96 and s.side_thrust==-1
        s=native(Flight(fuel=1),['a','left'])
        assert s.fuel==0 and s.side_thrust==0 and s.vx==0
        s=native(Flight(fuel=1),['left'])
        assert s.fuel==1 and s.fuel_fraction==64 and s.side_thrust==-1 and s.vx==-1
        s=native(Flight(fuel=0,vx=4),['left','a'])
        assert s.fuel==0 and s.vx==4 and s.side_thrust==0
        s=native(Flight(fuel=0,vx=-4),[])
        assert s.vx==-4 and s.side_thrust==0,'No free braking with an empty tank'
        s=native(Flight(),[])
        assert s.fuel==FUEL and s.side_thrust==0
        # Margins stop outward motion, preserve the attempt, and allow escape.
        edge_cases=[(Flight(x=1,vx=-8),['left'],'x',0,'vx'),
                    (Flight(x=MAX_X-1,vx=8),['right'],'x',MAX_X,'vx'),
                    (Flight(y=1,vy=-8),['a'],'y',0,'vy'),
                    (Flight(y=MAX_Y-1,vy=16),[],'y',MAX_Y,'vy')]
        for state,pressed,axis,bound,velocity in edge_cases:
            native(state,pressed)
            assert getattr(state,axis)==bound and getattr(state,velocity)==0
            assert state.phase==2 and state.outcome==0
            assert actors[2].pos.x==state.x*2 and actors[2].pos.y==state.y*2
            top=actors[2].pos.y//32-(camera_y.value//32-72)
            assert 0<=actors[2].pos.x//32<=144 and 0<=top<=72
            assert top+48<=120
        s=native(Flight(x=MAX_X,vx=0),['left'])
        assert s.x<MAX_X and s.vx<0
        s=native(Flight(x=0,vx=0),['right'])
        assert s.x>0 and s.vx>0
        s=native(Flight(x=0,vx=0),['left'])
        assert s.fuel==FUEL and s.side_thrust==0,'Blocked jets do not waste fuel'
        s=native(Flight(x=MAX_X,vx=0),['right'])
        assert s.fuel==FUEL and s.side_thrust==0
        native(Flight(y=MAX_Y,vy=0),['a'])
        assert actors[3].flags&2,'Exhaust must not spill over the HUD at bottom edge'
        evidence['controls']='fueled side jets/braking, correct exhaust direction, shared/final/empty fuel, steering, bounds and edge escape passed'
        # The old clock exploit gave identical braking for a quarter of the
        # fuel. Every lit update now pays for its delivered Q256 impulse.
        phase_results=[]
        for initial_clock in range(24):
            held=Flight(tick=initial_clock)
            tapped=Flight(tick=initial_clock)
            for update in range(12):
                native(held,['a'])
                native(tapped,['a'] if update%4==3 else [])
            assert held.vy<tapped.vy and held.y<tapped.y
            phase_results.append((held.vy,held.y,held.fuel,held.fuel_fraction,
                                  tapped.vy,tapped.y,tapped.fuel,tapped.fuel_fraction))
        assert len(set(phase_results))==1,'Global input-clock phase cannot change thrust economics'
        # Reduction and reacquisition preserve late-braking authority.
        assert native(Flight(y=(240+TOWER_OFFSET)*16,vy=6),['a']).engine_count==2
        assert native(Flight(y=(260+TOWER_OFFSET)*16,vy=3,engine_stage=1),['a']).engine_count==1
        assert native(Flight(y=(260+TOWER_OFFSET)*16,vy=9,engine_stage=2),['a']).engine_count==2
        assert native(Flight(y=(260+TOWER_OFFSET)*16,vy=12,engine_stage=2),['a']).engine_count==3
        heavy=native(Flight(y=(240+TOWER_OFFSET)*16,vy=0,fuel=180,engine_stage=2),['a'])
        light=native(Flight(y=(240+TOWER_OFFSET)*16,vy=0,fuel=40,engine_stage=2),['a'])
        assert light.main_impulse>heavy.main_impulse and light.main_paid==heavy.main_paid
        partial=native(Flight(fuel=1,fuel_fraction=250),['a','left'])
        assert partial.fuel==0 and partial.fuel_fraction==0 and partial.main_paid==6
        assert partial.main_impulse<heavy.main_impulse and partial.side_thrust==0
        # With an assumed20t remainder, an ordinary A-button duty cycle holds
        # position for roughly five seconds and spends the complete reserve.
        hover=Flight(x=62*16,y=(250+TOWER_OFFSET)*16,vy=0,fuel=80,engine_stage=2)
        hover_y=hover.y;previous=80*256
        for hover_tick in range(600):
            impulse=21000//(600+hover.fuel)
            pressed=['a'] if hover.vertical_fraction+21>=impulse else []
            native(hover,pressed)
            remaining=hover.fuel*256-hover.fuel_fraction
            assert remaining<=previous and hover.y==hover_y and hover.vy==0
            previous=remaining
            if not hover.fuel:break
        assert 240<=hover_tick+1<=480 and hover.fuel==0
        evidence['propulsion']={'clock_phase_invariance':24,'held_and_tapped':phase_results[0],
            'engine_reduction_and_recovery':'passed','mass_response':'passed',
            'final_partial_burn':'passed','hover_updates_from_20t':hover_tick+1}
        # Automatic closure must not generate manual-timing failures, nor
        # reopen when the pilot brakes/briefly hovers just above the supports.
        s=native(Flight(x=72*16,y=(266+TOWER_OFFSET)*16,vy=16,arms=19),[])
        assert s.arms==20 and s.outcome==0
        s=native(Flight(mode=1,x=72*16,y=(266+TOWER_OFFSET)*16,vy=16,arms=19),['b'])
        assert s.reason==4
        s=native(Flight(x=72*16,y=(272+TOWER_OFFSET)*16-12,vy=0,arms=23,catch_lock=1),[])
        assert s.arms==24 and s.outcome==0
        s=native(Flight(x=88*16,y=(176+TOWER_OFFSET)*16,vy=8,vx=-4),[])
        assert s.catch_lock==1 and s.arms==1,'Closing starts on projected incoming path before final alignment'
        s=native(Flight(x=88*16,y=(176+TOWER_OFFSET)*16,vy=8,vx=4),[])
        assert s.catch_lock==0 and s.arms==0,'Outgoing trajectory must not trigger closure'
        s=native(Flight(x=62*16,y=(224+TOWER_OFFSET)*16,vy=0,arms=13,catch_lock=1),[])
        assert s.arms==13 and s.catch_lock==1,'Hover holds partial closure rather than racing shut'
        s=native(Flight(x=40*16,y=(224+TOWER_OFFSET)*16,vy=2,arms=13,catch_lock=1),[])
        assert s.arms==12 and s.catch_lock==0,'Leaving the path safely reopens the arms'
        s=native(Flight(x=62*16,y=(224+TOWER_OFFSET)*16,vy=-3,arms=13,catch_lock=1),[])
        assert s.arms==12 and s.catch_lock==0,'A pull-up abort reopens the arms'
        s=native(Flight(x=72*16,y=(272+TOWER_OFFSET)*16-1,vy=16,arms=24),[])
        assert s.outcome==1 and s.score==600 and not s.perfect
        s=native(Flight(mode=1,x=72*16,y=(272+TOWER_OFFSET)*16-1,vy=16,arms=24),['b'])
        assert s.reason==2 and s.score==0
        s=native(Flight(x=72*16+97,y=(272+TOWER_OFFSET)*16-1,vy=2,arms=24),[])
        assert s.reason==3 and s.score==0
        for mode in (0,1):
            for catch_x in (52,57,62,67,72):
                s=native(Flight(mode=mode,x=catch_x*16,y=(272+TOWER_OFFSET)*16-1,vy=1,arms=24),['b'] if mode else [])
                assert s.outcome==1 and s.score==1000 and s.x==catch_x*16
        s=native(Flight(x=46*16,y=(272+TOWER_OFFSET)*16-1,vy=1,arms=24),[])
        assert s.reason==1,'Wider arm span must retain tower clearance'
        evidence['catch_span']='Five distinct catches52/57/62/67/72px in both modes, score1000 and x retained; tower strike still fails'
        evidence['catch_regressions']='auto early-closure and hover reset fixed; rough Normal600; same Hard impact fails; off-target still fails'
        # Mirror only presentation and input coordinates. Canonical catch
        # physics, fuel economics and bounds must be identical on both sides.
        for pressed,sign in [(['right'],1),(['left'],-1)]:
            s=native(Flight(tower_side=1),pressed)
            assert s.vx==-sign and actors[2].pos.x==(MAX_X-s.x)*2
            world_side=-s.side_thrust;world_tilt=-s.tilt
            expected=(world_tilt+2)+(5 if world_side>0 else 10)+(10 if s.tick&2 else 0)
            assert actors[2].frame==expected,'Right-world gas must oppose actual world acceleration'
            assert actors[4].pos.x==69*32 and actors[1].pos.x==69*32
        right_run=Flight(mode=1,tower_side=1);reset(right_run)
        for right_frame in range(1000):
            pressed=controller(right_run)
            buttons.value=sum({'left':1,'right':2,'a':4,'b':8}[b] for b in pressed)
            step(right_run,pressed);dll.starship_update()
            for name,value in vars(right_run).items():
                assert memory[index[name]]==value,('right',right_frame,name,memory[index[name]],value)
            assert actors[2].pos.x==(MAX_X-right_run.x)*2
            if right_run.outcome:break
        assert right_run.score==1000 and right_run.fuel==78 and right_frame+1==548
        for canonical_x in (52,57,62,67,72):
            s=native(Flight(mode=1,tower_side=1,x=canonical_x*16,y=CATCH_PIXEL*16-1,vy=1,arms=24),[])
            assert s.score==1000 and actors[2].pos.x==(144-canonical_x)*32
        assert native(Flight(mode=1,tower_side=1,x=46*16,y=CATCH_PIXEL*16-1,vy=1,arms=24),[]).reason==1
        evidence['mirrored_world']={'hard_updates':right_frame+1,'score':right_run.score,'fuel':right_run.fuel,
            'controls_and_jet_direction':'passed','five_catch_positions':'passed','tower_clearance':'passed'}
        for side in (0,1):
            native(Flight(tower_side=side,y=374*16),[])
            assert actors[4].flags&2 and actors[1].flags&2,'Partial arm tiles must not overpaint HUD glyphs'
            native(Flight(tower_side=side,y=392*16),[])
            assert not (actors[4].flags&2 or actors[1].flags&2)
        for mode in (0,1):
            s=Flight(mode=mode);reset(s)
            for frame in range(4000):
                pressed=controller(s)
                buttons.value=sum({'left':1,'right':2,'a':4,'b':8}[b] for b in pressed)
                step(s,pressed);dll.starship_update()
                for name,value in vars(s).items():
                    assert memory[index[name]]==value,(mode,frame,name,memory[index[name]],value)
                if s.outcome: break
            assert s.score==1000 and 400<=frame+1<=850 and 64<=s.fuel<=96
            evidence['normal' if mode==0 else 'hard']={'frames':frame+1,'score':s.score,'fuel':s.fuel}
        # Frozen phases cannot consume fuel, move the hull, or progress closure.
        frozen=Flight(phase=6);reset(frozen);before=list(memory)
        buttons.value=15;dll.starship_update();assert list(memory)==before
        # Contact stays fixed while the close-up pan, sway and vapor run.
        for side in (0,1):
            for px in (52,62,72):
                reset(Flight(phase=9,tower_side=side,x=px*16))
                memory[index['timer']]=0
                poses=set();puffs=set()
                for frame in range(120):
                    dll.starship_update()
                    assert memory[index['phase']]==(9 if frame<119 else 3)
                    assert memory[index['x']]==px*16 and memory[index['fuel']]==FUEL
                    assert actors[13].pos.x//32==(108-px if side else px+20)
                    assert 258<=actors[13].pos.y//32<=261
                    assert 304<=camera_y.value//32<=312
                    poses.add(actors[13].frame)
                    for j in (15,16):
                        if not actors[j].flags&2:
                            assert actors[j].pos.y//32>=300
                            puffs.add(actors[j].frame)
                assert camera_y.value==312*32 and actors[13].pos.y==260*32
                assert poses==set(range(6)) and puffs==set(range(5))
                assert actors[13].frame==0 and all(a.flags&2 for a in actors[15:17])
        evidence['settle']='Both towers, edge and center offsets, six poses, vapor fade, caption hold'
        # Native celebration lasts exactly 120 engine updates, then returns.
        memory[index['phase']]=7;memory[index['timer']]=0
        peak=0;visible_samples=0
        for frame in range(120):
            dll.starship_update()
            if frame<119: assert memory[index['phase']]==7
            scanlines=[(4 if 20<=row<116 else 0)+(6 if 43<=row<59 else 0) for row in range(144)]
            for banana in actors[1:13]:
                if banana.flags&2:continue
                visible_samples+=1
                top=banana.pos.y//32-240
                for row in range(max(0,top),min(144,top+16)):scanlines[row]+=1
            peak=max(peak,max(scanlines))
        assert peak<=10 and visible_samples>0
        assert memory[index['phase']]==3 and memory[index['timer']]==120
        evidence['banana']={'frames':120,'terminal_phase':3,'dynamic_catch_peak_objects':peak}
        # Catch crossings, score boundaries, clamp limits, and fuel exhaustion
        # are exercised from deterministic varied states as well as full runs.
        rng=random.Random(724)
        for case in range(2000):
            s=Flight(mode=rng.randrange(2),x=rng.randrange(80,2250),
                y=rng.choice([rng.randrange(0,MAX_Y),CATCH_PIXEL*16+rng.randrange(-18,18)]),
                vx=rng.randrange(-10,11),vy=rng.randrange(-10,19),
                tilt=rng.randrange(-2,3),fuel=rng.randrange(0,181),
                arms=rng.randrange(25),tick=rng.randrange(24),catch_lock=rng.randrange(2),
                side_clock=rng.randrange(12),side_command=rng.randrange(-2,3),
                engine_stage=rng.randrange(3),vertical_fraction=rng.randrange(-255,256),
                side_fraction=rng.randrange(-255,256),tower_side=rng.randrange(2))
            if s.fuel:s.fuel_fraction=rng.randrange(256)
            reset(s)
            pressed=[button for button in ('left','right','a','b') if rng.randrange(2)]
            buttons.value=sum({'left':1,'right':2,'a':4,'b':8}[b] for b in pressed)
            step(s,pressed);dll.starship_update()
            for name,value in vars(s).items():
                assert memory[index[name]]==value,('varied',case,name,memory[index[name]],value)
        evidence['varied_state_parity']=2000
        print(json.dumps(evidence,indent=2))

if __name__=='__main__':main()
