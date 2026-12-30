"""Render a complete silent film. Requires C++17, Pillow, numpy and FFmpeg/x264."""
from pathlib import Path
from ctypes import CDLL,c_void_p,c_double,c_int
from subprocess import run,Popen,PIPE
from tempfile import TemporaryDirectory
from math import pi,cos,sin
import sys
import random
import json
import numpy as np
from PIL import Image
from painting import Brush,enamel,woodcut

W,H=1440,1008
FPS=20
# 6 service motions separated by dwells. 4 portraits per page over 6 pages.
L,SPAN=66,74
N=6*SPAN+8
BOOK=28

def background(w,h):
    r=random.Random(29443)
    mm=w/178
    im=Image.new('RGB',(2*w,2*h))
    d=Brush(im,w,h,mm)
    for y in range(-112,112):
        t=max(0,min(1,(y+75)/96))
        c=tuple(int((1-t)*a+t*b) for a,b in zip([47,100,112],[255,208,145]))
        d.line([(-180,y),(180,y)],c,1.3)
    d.oval(-39,-17,33,33,'#f1bc78')
    d.oval(-39,-17,31,31,'#ffd391')
    for i in range(65):
        x=r.uniform(-135,120)
        y=r.uniform(-55,27)
        d.line([(x,y),(x+r.uniform(2,39),y)],'#f0b975',r.uniform(.09,.45))
    for j,c in enumerate(['#d9956c','#b87f54','#606c60','#23515a']):
        y=11+9*j
        x=-145
        pts=[(x,90)]
        while x<140:
            pts.append((x,r.uniform(y-11,y+9)))
            x+=r.uniform(6,23)
        d.poly(pts+[(153,90)],c,0)
    for side in [-1,1]:
        for j in range(14):
            x=r.uniform(53,125)*side
            y=r.uniform(14,33)
            k=r.uniform(2,6)
            d.line([(x,46),(x,y)],'#344e4a',k*.18)
            for i in range(4):
                yd=y+i*1.44
                d.poly([(x,yd-k),(x-k,yd+1),(x+k,yd+1)],'#314c48',0)
    for x in range(-140,146,6):
        y=r.uniform(34,43)
        for i in range(2):
            d.line([(x,y+i*1.7),(x+8,y+i*1.7)],'#a69767',.23)
    return np.asarray(im)

def setup(path,record,aa):
    lib=CDLL(str(path.resolve()))
    lib.setup.argtypes=[c_int,c_int,c_void_p,c_void_p,c_int,c_void_p]
    lib.shoot.argtypes=[c_void_p,c_void_p,c_double,c_double]
    lib.setup.restype=lib.shoot.restype=None
    w,h=W*aa,H*aa
    r=random.Random(record['seed']+55)
    linen=[('#efd2a5','#ebb161','#437977'),('#eed89d','#dc955d','#38646b'),
           ('#c6d7b9','#e9b07d','#337877'),('#f3cb90','#eda869','#337581')]
    st=np.array([q['stations'] for q in record['carriers']],np.uint8)
    tx=np.array([np.asarray(enamel(x,r,r.choice(linen))) for x in st[2:].flat])
    bg=background(w,h)
    lib.setup(w,h,tx.ctypes.data,bg.ctypes.data,record['seed'],st.ctypes.data)
    strokes=np.array([q['strokes'] for q in record['carriers']])
    orientation=np.array([q["first_half"] for q in record["carriers"]])
    def shoot(k,bg=bg,tx=tx):
        block=max(0,k-8)//SPAN
        t=max(0,min(1,(k-8-block*SPAN)/L))
        f=.5-.5*cos(pi*t)
        f+=.5*orientation*(-1)**block*(2.4-(2.4**2-sin(pi*t)**2)**.5)
        travel=strokes[:,:block].sum(1)+strokes[:,block]*f
        pan=88*sin(k*pi/68)
        im=np.empty((h,w,3),np.uint8)
        lib.shoot(im.ctypes.data,travel.ctypes.data,k/FPS,pan)
        im=Image.fromarray(im)
        return im.resize((W,H),Image.Resampling.LANCZOS) if aa>1 else im
    return shoot

def sheet(book,j):
    im=Image.new('RGB',(W,H),'#192c31')
    for i in range(4):
        k=j*4+i
        p=woodcut(book['suite'][k],book['seed']*100+k)
        x=(i%2)*622+109
        y=(i//2)*496+16
        im.paste(p.resize((600,480),Image.Resampling.LANCZOS),(x,y))
    return im

def film(book,shoot,out,quality):
    args=['ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
          '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-map_metadata','-1','-c:v','libx264',
          '-threads','1','-filter_threads','1','-crf',str(quality),'-preset','veryfast',
          '-pix_fmt','yuv420p','-movflags','+faststart','-fflags','+bitexact',
          '-flags:v','+bitexact','-bsf:v','filter_units=remove_types=6',out]
    # Keep the encoder idle during rendering on a shared CPU.
    with TemporaryDirectory(dir='.') as cache:
        for k in range(N):
            if k%40==0:print('service',k,flush=True)
            shoot(k).save(Path(cache)/f'{k}.png',compress_level=1)
        for k in range(6):sheet(book,k).save(Path(cache)/f'p{k}.png')
        encode(args,cache)

def encode(args,cache):
    with Popen(args,stdin=PIPE) as proc:
        for i in range(N):
            proc.stdin.write(Image.open(Path(cache)/f'{i}.png').tobytes())
        for j in range(6):
            b=Image.open(Path(cache)/f'p{j}.png').tobytes()
            for k in range(BOOK):proc.stdin.write(b)
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('film encoding')

if __name__=='__main__':
    record=json.loads(Path(sys.argv[1]).read_text())
    with TemporaryDirectory(dir='.') as folder:
        lib=Path(folder)/'scene.so'
        run(['c++','-O3','-std=c++17','-fPIC','-shared',str(Path(__file__).with_name('cabinet.cpp')),'-o',str(lib)],check=True)
        shoot=setup(lib,record,int(sys.argv[2]))
        if sys.argv[3]=='inspect':
            for k in sys.argv[4:]:shoot(int(k)).save(f'frame{k}.png')
            sheet(record,0).save('page.png')
        else:film(record,shoot,sys.argv[3],int(sys.argv[4]))
