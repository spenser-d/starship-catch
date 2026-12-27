"""Build the reading and duplex editions from native ROM stills."""
from pathlib import Path
import subprocess
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth, registerFont
from reportlab.pdfbase.ttfonts import TTFont
import reportlab
fonts = Path(reportlab.__file__).parent / 'fonts'
registerFont(TTFont('Display',str(fonts/'VeraBI.ttf')))
registerFont(TTFont('Heavy',str(fonts/'VeraBd.ttf')))

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / 'artifacts/pilot'
W,H = 306,396
ink,navy,blue,red,gold,paper,pale = ['#081B33','#0C2643','#005F86','#B4320B','#FFCA28','#FFFBF2','#E1F1F4']
regular,bold,italic,mono = 'Helvetica','Heavy','Display','Courier-Bold'

def box(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)

def text(x,y,s,size=11,font=regular,color=ink,right=False):
    w = stringWidth(s,font,size)
    if right:x -= w
    assert 0<=x and x+w<=c._pagesize[0] and 0<y<=H,(x,y,s,w)
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    c.drawString(x,H-y,s)

def para(x,y,w,copy,size=11,lead=14,limit=354):
    line=''
    for word in copy.split():
        test=(line+' '+word).strip()
        if stringWidth(test,regular,size)>w:
            text(x,y,line,size)
            line=''
            y+=lead
        line=(line+' '+word).strip()
    assert y<=limit,(y,limit,copy)
    text(x,y,line,size)
    return y

def pic(name,x,y,w,rows=144):
    f=HERE/(name+'.png')
    if not f.exists():f=RUN/(name+'.png')
    h=w*rows/160
    box(x-1,y-1,w+2,h+2,ink)
    c.saveState()
    path=c.beginPath()
    path.rect(x,H-y-h,w,h)
    c.clipPath(path,stroke=0)
    c.drawImage(str(f),x,H-y-w*.9,w,w*.9)
    c.restoreState()

def stripes(x,y):
    for i in range(3):
        c.saveState()
        c.translate(x+i*9,H-y)
        p=c.beginPath()
        p.moveTo(0,0);p.lineTo(5,0);p.lineTo(9,8);p.lineTo(4,8);p.close()
        c.setFillColor(HexColor('#FF6225'))
        c.drawPath(p,stroke=0,fill=1)
        c.restoreState()

def heading(y,s,x=24):
    text(x,y,s,10.7,bold,red)

def page(n):
    box(0,0,W,H,paper)
    if n==1:
        box(10,10,286,376,ink)
        stripes(26,32)
        text(64,31,'FLIGHT MANUAL',10,mono,'#86DCFF')
        text(280,31,'1 PLAYER',10,mono,paper,True)
        pic('menu',16,46,274,90)
        text(26,246,'INSTRUCTION',30,italic,paper)
        text(51,280,'BOOKLET',36,italic,gold)
        for i,name in enumerate(('steer','inside','secured')):pic(name,30+84*i,296,78,116)
        text(31,373,'GAME BOY COLOR   /   MODRETRO CHROMATIC',10.4,mono,'#86DCFF')
        return
    labels=['','', 'THE MISSION','CONTROLS','INSTRUMENTS','FIRST CATCH','REPORT','PILOT TIPS','PILOT LOG']
    titles=['','','Bring her home','Know your controls','Read the approach','Your first catch','Ship secured!','What went wrong?','Pilot’s log']
    text(24,29,'STARSHIP CATCH',10,italic,blue)
    text(282,29,labels[n],9,mono,blue,True)
    box(24,35,258,1,ink)
    text(24,63,titles[n],21,italic)
    box(24,364,258,1,ink)
    text(24,378,f'{n:02}',10,mono)
    stripes(47,378)
    text(282,378,'STARSHIP CATCH',9,mono,blue,True)
    if n==2:
        pic('secured',24,81,113)
        text(151,96,'One ship. Two arms.',11.5,italic,blue)
        para(151,117,131,'Guide the hull between the arms. Keep slowing the ship until the supports near its nose rest on the rails.',10.7,13,183)
        heading(208,'Choose a flight')
        para(24,226,258,'Use Up or Down, then press A or START. Start with NORMAL. Press START again to skip the opening.',11,14,257)
        box(24,267,258,62,pale)
        for i,row in enumerate([('MODE','DOWN','SIDE','GATE'),('Normal','26','15','±7 px'),('Hard','15','7','±4 px')]):
            for x,s in zip((32,111,168,224),row):text(x,282+i*18,s,10.5,mono,blue if not i else ink)
        para(24,346,258,'DOWN and SIDE are maximum speeds in pixels per second. Hard also requires a level ship.',10,12,359)
    if n==3:
        pic('menu',24,80,108)
        text(147,94,'On the keyboard',10.8,italic,blue)
        for i,(lab,k) in enumerate([('Steer','Arrows'),('Burn / A','Z'),('Arms / B','X'),('START','Enter'),('SELECT','P or Shift')]):
            text(147,111+i*15,lab,10,bold)
            text(282,111+i*15,k,10,regular,ink,True)
        for i,(key,s) in enumerate([('D-PAD','Steer left or right. Release to coast. Press the opposite direction to stop drifting.'),('A','Hold to slow your fall. Release to coast. Each new ignition costs fuel.'),('B','Tap once to close both arms. Releasing or tapping again leaves them moving.'),('START','Pause for Resume, Retry or Main Menu. Retry starts the run over.')]):
            y=202+i*38
            box(24,y-12,52,18,ink)
            text(31,y+1,key,10,mono,paper)
            para(86,y,196,s,10.2,12,y+24)
        para(24,345,258,'SELECT opens Flight Deck at the title. Use P in the ModRetro player or Shift in the browser export.',9.6,11,362)
    if n==4:
        pic('approach',24,80,139)
        heading(94,'AIM',175)
        para(175,110,108,'Center the marker in the cyan gate. Check that DRIFT reads zero.',10.5,12.5,163)
        heading(175,'ALT',175)
        para(175,191,108,'Height left until the shoulders land.',10.5,12.5,215)
        for i,(name,s) in enumerate([('FUEL','Steering, ignition and thrust all use the same reserve. Later flights start with less.'),('BURN  /  ENG  /  EASE','BURN warns you to prepare. ENG counts lit engines. At EASE, release A to avoid climbing.'),('DOWN ARROW','Gold warns of excess speed near the tower. Cyan means a gentle descent. Check sideways speed too.')]):
            y=228+i*46
            heading(y,name)
            para(24,y+15,258,s,10.5,12.2,y+28)
    if n==5:
        for i,(name,title,s) in enumerate([('steer','1   Cancel drift','Follow the tower arrow. Steer back against your motion until DRIFT reads zero inside the gate.'),('approach','2   Tap B once','When TAP B appears, start the arms. They take about half a second to close. Keep flying.'),('inside','3   Burn and settle','At speed 60, try holding A near ALT 36 on your first Normal run. At HULL INSIDE, keep slowing until the shoulders settle.')]):
            y=81+i*89
            pic(name,24,y,88)
            text(124,y+12,title,11.5,italic,red)
            para(124,y+30,157,s,10.5,12.2,y+81)
        text(24,353,'The closed arms let the hull slide between them.',9.5,bold,blue)
    if n==6:
        pic('contact',24,80,123)
        pic('results',159,80,123)
        para(24,209,258,'Normal and Hard advance automatically. Press A to move ahead or B on the report for Options.',10.7,13,237)
        for i,(key,val,s) in enumerate([('AIM','400','Center the hull over the rails.'),('SOFT','400','DOWN up to 7 and SIDE up to 3.'),('FUEL','200','Keep at least 16 fuel units.')]):
            y=253+i*23
            text(24,y,key,10.5,mono,blue);text(63,y,val,10.5,mono)
            para(92,y,190,s,9.5,10.8,y+11)
        box(24,313,258,41,pale)
        text(33,329,'1,000 POINTS   /   PERFECT',10.5,mono,blue)
        text(33,345,'Your first perfect catch brings out the bananas.',10)
    if n==7:
        for i,(title,s) in enumerate([('ARM STRIKE','The engine bells hit closed arms. Let the hull get closer before you tap B.'),('LATE CLOSURE','The shoulders passed before the arms finished. Tap B sooner.'),('MISSED GATE  /  SIDE DRIFT','Steer against drift earlier. Stay centered even after the arms close.'),('TOO FAST  /  OVERBURN','Start the burn sooner if you hit too fast. If you climb, ease off A earlier and save fuel.')]):
            y=92+i*49
            heading(y,title);para(24,y+16,258,s,10.5,12,y+29)
        pic('deck',24,281,80)
        text(117,294,'Practice in Flight School',10.8,italic,blue)
        para(117,310,164,'Press SELECT at the title. In lesson one the game fires the main engines. You steer and tap B.',10.2,12,351)
    if n==8:
        para(24,88,258,'Pilot Log tracks records and catches. Use Last Replay to study a landing. SELECT freezes or resumes it. Right advances one update while frozen.',10.8,13.2,131)
        text(24,151,'PILOT',10.5,mono,blue);box(65,152,217,.7,ink)
        box(24,168,258,21,ink)
        for x,t in zip([30,93,164,224],['DATE','MODE','RUN','SCORE']):text(x,182,t,10,mono,paper)
        for i in range(1,7):
            box(24,189+i*24,258,.6,blue);text(267,181+i*24,'%',10,mono,blue)
        for x in [86,157,216]:box(x,189,.5,144,blue)
        for i,col in enumerate((gold,'#FF6328',ink)):box(24,345+i*3,258,2,col)

def build(name,layouts):
    global c
    c=Canvas(str(HERE/name),pagesize=(W,H) if name=='booklet.pdf' else (2*W,2*H),invariant=1)
    c.setTitle('Starship Catch | '+('Reading edition' if name=='booklet.pdf' else 'Duplex edition'))
    c.setAuthor('Starship Catch')
    for sheet in layouts:
        for i,n in enumerate(sheet):
            c.saveState()
            if len(sheet)>1:c.translate(i%2*W,(1-i//2)*H)
            page(n)
            c.restoreState()
        c.showPage()
    c.save()

if __name__=='__main__':
    build('booklet.pdf',[[n] for n in range(1,9)])
    build('print.pdf',[[8,1,6,3],[2,7,4,5]])
    # Separate landscape banner for the repository homepage.
    c=Canvas(str(HERE/'banner.pdf'),pagesize=(408,118),invariant=1)
    box(0,278,408,118,ink)
    pic('menu',10,287,178,89)
    stripes(205,305)
    text(242,304,'1 PLAYER',10,mono,'#86DCFF')
    text(204,333,'PILOT’S GUIDE',22,italic,paper)
    text(205,354,'One tap. Two arms.',14,italic,gold)
    text(205,379,'GAME BOY COLOR  /  CHROMATIC',9.5,mono,paper)
    c.showPage()
    c.save()
    subprocess.run(['pdftoppm' ,'-f','1','-l','1','-singlefile','-r','144','-png',str(HERE/'banner.pdf'),str(HERE/'cover')],check=True)
    (HERE/'banner.pdf').unlink()
