"""Replay the native menus on a debug cartridge and compare web export frames.

Run after building both targets. Optional argument writes a folder of captures.
All input is via buttons. No save file or RAM writes are needed.
"""
from pathlib import Path
import hashlib
import io
import json
import re
import sys
from pyboy import PyBoy
from build_panels import PANEL

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT/'build/rom/starship-catch.gb'
WEB = ROOT/'build/web/rom/starship-catch.gbc'
DEBUG = Path(str(ROM)+'.debug')
DEST = Path(sys.argv[1]) if len(sys.argv)>1 else None
if DEST:
    DEST.mkdir(exist_ok=True, parents=True)
memory = int(re.search(r'DEF _script_memory 0x(\w+)',(DEBUG/'symbols.noi').read_text())[1],16)
addresses = {k.lower(): memory+int(v)*2 for k,v in re.findall(
    r'VAR_(\w+) = (\d+)', (DEBUG/'globals.i').read_text())}
reference = json.loads((ROOT/'artifacts/flight25/cadence.json').read_text())
captures = {}
runs = {}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class Replay:
    def __init__(self, name):
        self.game = PyBoy(str(ROM),window='null',ram_file=io.BytesIO(bytes(32768)))
        self.web = PyBoy(str(WEB),window='null',ram_file=io.BytesIO(bytes(32768)))
        for game in (self.game,self.web):
            game.set_emulation_speed(0)
        self.inputs = runs[name] = []
        self.name = name

    def advance(self, frames, button=''):
        self.inputs.append([frames,button])
        for game in (self.game,self.web):
            if button:game.button_press(button)
            game.tick(frames,True,False)
            if button:game.button_release(button)

    def value(self, name):
        a=addresses[name]
        return self.game.memory[a]+256*self.game.memory[a+1]

    def check(self, name='', **expected):
        if 'panel' in expected:expected['panel']=PANEL.get(expected['panel'],expected['panel'])
        for key,target in expected.items():
            assert self.value(key)==target,(self.name,self.game.frame_count,key,self.value(key),target)
        image=self.game.screen.image
        assert image.tobytes()==self.web.screen.image.tobytes(),(self.name,self.game.frame_count,'web mismatch')
        if name:
            captures[name]=dict(run=self.name,frame=self.game.frame_count,**expected)
            if DEST:image.save(DEST/(name+'.png'))

    def tap(self, key, delay=18):
        self.advance(7,key)
        self.advance(delay)

    def close(self):
        self.game.stop(False)
        self.web.stop(False)

def test_help():
    r=Replay('help')
    r.advance(120)
    r.check('title',phase=0)
    r.tap('b',40)
    r.check('steer',panel='help1')
    r.advance(10)
    r.tap('a')
    r.check('burn-help',panel='help2')
    r.tap('left')
    r.check(panel='help1')
    r.tap('right')
    r.tap('a')
    r.check('catch-help',panel='help3')
    r.tap('b',80)
    r.check(phase=0,panel=0)
    r.close()

def test_miss():
    r=Replay('miss')
    r.advance(120)
    r.tap('start',620)
    r.tap('start',40)
    r.check('paused',panel='pause')
    y=r.value('y')
    r.advance(40,'down')
    r.check('pause-retry',panel='pause',y=y)
    r.advance(8)
    r.tap('up')
    r.tap('b',60)
    r.check(phase=2,panel=0)
    assert r.value('y')>y
    r.advance(520)
    r.check('miss',panel='miss',streak=0)
    side=r.value('tower_side')
    r.tap('a',80)
    r.check(phase=2,tower_side=side)
    r.advance(530)
    r.tap('b',85)
    r.check(phase=0)
    r.close()

def test_replay():
    r=Replay('hard')
    for frames,key in reference['hard']['inputs'][:6]:
        r.advance(frames,key)
    r.advance(291)
    r.check('approach',altitude=54)
    r.advance(10)
    # Hold the landing burn through the celebration. A must be released
    # before the score can open, then released again before Next Tower.
    contact=reference['hard']['flights'][0]['contact']
    for frame,name in [(contact+12,'contact'),(contact+104,'secured'),(contact+245,'perfect'),(contact+360,'perfect-ready')]:
        r.advance(frame-r.game.frame_count,'a')
        r.check(name,score=1000)
    r.check(panel='perfect_ready')
    r.advance(8)
    r.advance(47,'a')
    r.check('results',panel='report',streak=1,tower_side=1)
    r.advance(10)
    r.advance(14,'a')
    r.advance(73)
    r.check(phase=2,tower_side=0,streak=1)
    # The second tower is live after its fade. Start from its current
    # position and light the engines later for a graded, ordinary catch.
    r.advance(107,'left')
    r.advance(r.value('altitude')-34)  # coast until second burn
    r.advance(120,'a')
    r.advance(260)
    r.check('catch',panel='ready',score=880)
    r.tap('a',32)
    r.check('streak',panel='report',streak=2,best_hard=1000)
    r.advance(45,'b')
    r.check('options',panel='options',streak=2)
    r.advance(8)
    r.tap('b')
    r.check(panel='report',streak=2)
    r.tap('b')
    r.tap('down')
    r.check('retry',panel='options')
    r.tap('a',90)
    r.check(phase=2,tower_side=0,streak=0,best_hard=1000)
    r.close()

def test_normal():
    r=Replay('normal')
    for frames,b in reference['normal']['inputs'][:5]:
        r.advance(frames,b)
    r.advance(45,'a')
    r.check('burn')
    r.advance(66,'a')
    for frames,b in reference['normal']['inputs'][6:10]:
        if frames: r.advance(frames,b)
    r.advance(30)
    r.check(panel='report',score=1000,mode=0)
    r.tap('b')
    r.tap('up')
    r.tap('a',90)
    r.check(phase=0,streak=0,best_normal=1000)
    r.close()

def test_guidance():
    for mode in ('normal','hard'):
        r=Replay(mode+'-guidance')
        for frames,b in reference[mode]['inputs'][:(6 if mode=='hard' else 4)]:
            r.advance(frames,b)
        if mode=='normal':
            r.advance(440)
            r.check('tower-save',panel='miss',reason=2,score=0,streak=0,arms=24)
        else:
            r.advance(291)
            r.advance(110,'a')
            r.check('ease',phase=2)
            r.advance(680,'a')
            r.check('overburn',panel='miss',reason=2,fuel=0,temp2=1)
        r.close()

if __name__=='__main__':
    for test in (test_help,test_miss,test_guidance,test_replay,test_normal):
        test()
        print(test.__name__,'passed')
    if DEST:
        (DEST/'verification.json').write_text(json.dumps(dict(romSha256=digest(ROM),
            webSha256=digest(WEB),hardwareTested=False,method='PyBoy. Frames and button held from boot. Named screens matched both exports.',
            captures=captures,inputs=runs),indent=2)+'\n')
