"""Render the simulated front panel. macOS command line tools, Pillow and Arial."""
from PIL import Image,ImageDraw,ImageFont
import random,json,subprocess
from functools import cache
from build import NAMES
from pathlib import Path
import argparse
HERE=Path(__file__).resolve().parent
W,H=1600,900
NAVY='#102739';INK='#1D3649'; WHITE='#FFFFFF'; GRAY='#C0D0D9'; TEAL='#08736B'; ORANGE='#B53916'; GREEN='#77E3C7'; AMBER='#FFCD6B'; BLUE='#284359'; MUTE='#9CB7C6'
@cache
def font(sz):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',sz)
def t(x,y,s,sz=28,c=WHITE,a='mm'):d.text((x,y),s,font=font(sz),fill=c,anchor=a)
def box(x,y,w,h,c,r=0,edge=None,b=2):d.rounded_rectangle((x,y,x+w,y+h),r,fill=c,outline=edge,width=b)
def line(x,y,a,b,c=INK,w=4):d.line((x,y,a,b),c,width=w)
def disk(x,y,r,c,edge=None,b=3):d.ellipse((x-r,y-r,x+r,y+r),c,edge,width=b)
def screen(name,kind):
    global im,d
    im=Image.new('RGB',(W,H),NAVY)
    d=ImageDraw.Draw(im)
    box(32,22,94,60,GREEN,10)
    t(79,51,name,39,NAVY)
    t(152,52,'RELAY BENCH',31,WHITE,'lm')
    t(426,53,'/    '+kind,26,MUTE,'lm')
def contact(x,y,k,v):
    if k in '.-':return
    c=ORANGE if '!' in k else TEAL
    def seg(a,b,e,f):
        if v:line(x+b,y+a,x+f,y+e,c,4)
        else:line(x+a,y+b,x+e,y+f,c,4)
    box(x-8,y-8,16,16,WHITE)
    for a in (-9,9):seg(a,-13,a,13)
    if c==ORANGE:seg(-18,17,18,-17)
    t(x+35 if v else x,y if v else y-32,k[-1],28,c)
def wiring(n,b):
    screen(n,'CONTACT MAP')
    t(914,51,'NO    | |     closes at 1',24,GREEN)
    t(1330,51,'NC    |/|    closes at 0',24,AMBER)
    box(28,98,1544,50,INK,9)
    t(54,123,'COILS',19,MUTE,'lm')
    for j,k in enumerate(NAMES):t(172+60*j,123,k)
    t(1026,123,'INDEX',19,MUTE,'lm')
    for j in range(10):t(1130+44*j,123,str(j))
    for q,((h,w),links) in enumerate(b['wires']):
        x=28+(q%2)*782;y=164+(q//2)*363
        box(x,y,762,346,WHITE,16)
        box(x+13,y+13,78,39,INK,6)
        t(x+52,y+32,'L'+str(q+1),24)
        X=[x+57+round(637*j/w) for j in range(w+1)]
        Y=[y+81+round(230*j/(h-1)) for j in range(h)]
        cursor=iter(links)
        for a in Y:
            line(X[0],a,X[-1],a)
            for u,v in zip(X,X[1:]):contact((u+v)//2,a,next(cursor),False)
        mid=y+196
        for u in [X[0],X[-1]]:
            line(u,Y[0],u,Y[-1])
            disk(u,mid,6,INK)
        line(x+24,mid,X[0],mid)
        disk(x+24,mid,16,INK);t(x+24,mid,'+',25)
        line(X[-1],mid,x+733,mid)
        disk(x+733,mid,19,WHITE,INK,4)
        for s in (-1,1):line(x+721,mid+s*12,x+745,mid-s*12)
        for u,v in zip(Y,Y[1:]):
            for a in X[1:-1]:
                k=next(cursor)
                if k=='.':continue
                line(a,u,a,v)
                for f in (u,v):disk(a,f,6,INK)
                contact(a,(u+v)//2,k,True)
    return im
def console(n,b,index,layout):
    keys,lamps,flip=layout
    hist=index<5
    screen(n,'HISTORY' if hist else 'PROBE PREVIEW')
    col=AMBER if hist else GREEN
    t(1278,52,'STEP' if hist else 'PROBE',23,MUTE)
    box(1379,22,193,60,col,11)
    for j,k in enumerate(('H%02d'%(index+1)) if hist else 'T%02d'%(index-4)):t(1434+42*j,52,k,28,NAVY)
    box(28,110,1096,670,INK,18)
    box(1145,110,427,670,INK,18)
    t(66,158,'MOMENTARY COMMANDS',24,MUTE,'lm')
    t(1087,158,'UP   1      /      REST   HOLD      /      DOWN   0',21,MUTE,'rm')
    t(1358,158,'METER   /   2 CHANNELS',24,MUTE)
    pos=[]
    for j,k in enumerate(keys):
        x=110+146*(j%7)+56*((j//7+flip)%2)
        y=345+264*(j//7)
        pos.append((x,y,b['patches'][index][NAMES.index(k)]))
        box(x-63,y-137,126,246,BLUE,14)
        t(x,y-109,k)
        box(x-27,y-82,54,168,'#091925',27)
        for z,s in [(-54,'1'),(0,'-'),(54,'0')]:t(x+45,y+z,s,22,MUTE)
        for z in (-54,0,54):line(x-48,y+z,x-36,y+z,MUTE,3)
    for j,k in enumerate(lamps):
        y=266+j*134
        t(1221,y,'L',28,MUTE);t(1243,y,str(k+1))
        disk(1355,y,52,'#081927','#577083')
        disk(1355,y,39,BLUE)
        t(1484,y,'--',25,MUTE)
    base=im.copy()
    for count,amount,read in [(1,0,False),(1,.55,False),(8,1,False),(1,.5,False),(1,0,False),(8,0,True)]:
        im.paste(base)
        for x,y,k in pos:
            yy=y+round((0 if k=='.' else -54 if k=='1' else 54)*amount)
            disk(x,yy+3,24,'#091925')
            disk(x,yy,23,WHITE if yy!=y else GRAY,'#6F8898')
            line(x-13,yy,x+13,yy,NAVY,5)
        if read:
            for j,k in enumerate(lamps):
                symbol=b['meter'][index][k]
                if symbol=='.':continue
                y=266+j*134
                disk(1355,y,40,{'1':AMBER,'0':WHITE,'?':GREEN}[symbol])
                t(1355,y,symbol,42,NAVY)
                box(1427,y-26,120,52,INK)
                t(1484,y,{'1':'ON','0':'OFF','?':'ARM'}[symbol],23)
        box(28,795,1544,79,BLUE,12)
        disk(68,835,10,col if read else WHITE)
        t(96,834,('READ' if hist else 'ARM') if read else ('PATCH' if amount==1 else 'SHIFT'),26,col if read else WHITE,'lm')
        t(1538,834,('Sample recorded' if hist else 'Selected channels only') if read else 'Return to centre preserves the command',23,GRAY,'rm')
        yield count,im
def strip_dates(path):
    data=bytearray(path.read_bytes())
    for field in (b'mvhd',b'mdhd',b'tkhd'):
        assert data.count(field)==1
        index=data.index(field)+4
        assert data[index]==0
        data[index+4:index+12]=bytes(8)
    path.write_bytes(data)

def render(output):
    exe=output.resolve()/'encode'
    subprocess.run(['swiftc',HERE/'encode.swift','-o',exe],check=True)
    p=subprocess.Popen([exe,output/'bench.mp4'],stdin=subprocess.PIPE)
    def push(n,img):
        p.stdin.write(bytes([n])+img.convert('RGBA').tobytes('raw','BGRA'))
    for q,(n,b) in enumerate(json.loads((output/'boards.json').read_text()).items()):
        rng=random.Random(744+q)
        layout=(rng.sample(NAMES,14),rng.sample(range(4),4),q%2)
        push(48,wiring(n,b))
        for index in list(range(5))+rng.sample(range(5,17),12):
            for repeat,img in console(n,b,index,layout):push(repeat,img)
    p.stdin.close()
    assert p.wait()==0
    strip_dates(output/'bench.mp4')
    exe.unlink()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='directory prepared by build.py')
    render(parser.parse_args().output)
