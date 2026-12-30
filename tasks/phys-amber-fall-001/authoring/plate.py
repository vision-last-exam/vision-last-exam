"""Render the assembly photographs, in portrait order from the driver down."""
from pathlib import Path
import sys
from math import pi,cos,sin
import numpy as np
from PIL import Image
from drop import *
from radiator import Scene
from harness import xs

GOLD=0xd59b53
BRASS=0xb27239
CREAM=0xffecc3
IVORY=0xfff8da
SEA=0x17858a
DEEP=0x103e48
IRON=0x385366
RED=0xb2472b
WARM=0xf8af4a
AZ=.42


def circle(s,x,y,z,r,w,c,steps=32):
    s.line([(x+r*cos(t),y+r*sin(t),z)
            for t in np.linspace(0,2*pi,steps+1)],w,c)


def ornament(s,x,y,z,r,seed):
    for a in np.linspace(0,2*pi,7,endpoint=False):
        t=a+seed
        def vertex(dx,dy,h=0):
            return (x+dx*cos(t)-dy*sin(t),y+dx*sin(t)+dy*cos(t),z+h)
        A=vertex(.18*r,0)
        B=vertex(.59*r,.19*r)
        C=vertex(.96*r,.09*r)
        D=vertex(.63*r,-.135*r)
        F=vertex(.55*r,0,3)
        for i,(a,b) in enumerate(((A,B),(B,C),(C,D),(D,A))):
            s.tri(a,b,F,[GOLD,WARM,RED,BRASS][i])
    s.ball((x,y,z+2),r*.19,CREAM)


def assembly(obj,curves,r,save,name='bay',m=2,quality=88):
    s=Scene()
    az=AZ*(-1)**r
    # Restrained walnut and brass frame, always in front of the rear sheet.
    for side in (-1,1):
        x=WIDTH/2+side*(WIDTH/2-28)
        s.rod((x,0,0),(x,HEIGHT,0),17,DEEP)
        for d in (-1,1):
            s.rod((x+d*14,0,1),(x+d*14,HEIGHT,1),2,BRASS)
        for i in range(D+1):
            ornament(s,x-az*18,144+i*H,18,22,.35*i)
    for k in range(D+1):
        y=144+k*H
        s.rod((45,y,-11),(WIDTH-45,y,-11),10,IRON)
        for d in (-1,1):
            s.rod((45,y+9*d,-11),(WIDTH-45,y+9*d,-11),1.4,BRASS)
        for i in range(Q):
            x=xs(i)
            s.rod((x,y-13,0),(x,y+13,0),5,BRASS)
            for d in (-1,1):
                s.rod((x-4,y+d*11,0),(x+4,y+d*11,0),1.5,CREAM)
            s.ball((x,y,0),7,GOLD)
            if i%3==2:
                s.ball((x+16,y,-1),4,SEA)
    for i in range(N):
        x=xs(3*i+1)
        s.rect(x-47,12,-15,94,110,DEEP)
        s.rect(x-46,HEIGHT-145,-15,92,133,DEEP)
        for h in [12,122,HEIGHT-145,HEIGHT-12]:
            s.rod((x-46,h,-4),(x+46,h,-4),2.4,BRASS)
        for d in (-1,1):
            s.rod((x+d*46,13,-4),(x+d*46,122,-4),1.4,GOLD)
            s.rod((x+d*46,HEIGHT-145,-4),(x+d*46,HEIGHT-12,-4),1.4,GOLD)
        circle(s,x,56,-3,30,3,GOLD)
        circle(s,x,56,-2,24,1,SEA)
        ornament(s,x,56,0,24,i*pi/12)
        for k in range(-1,2):
            s.rod((x+26*k,91,0),(x+32*k,144,0),2.2,CREAM)
            s.rod((x+32*k,HEIGHT-176,0),(x+32*k,HEIGHT-99,0),2.2,GOLD)
            s.rod((x+32*k-10,HEIGHT-126,-3),(x+32*k+10,HEIGHT-126,-3),4,IRON)
            circle(s,x+32*k,HEIGHT-100,-2,12,1.6,BRASS)
            small=(k==1 if obj['hand'][r,i]==0 else k==-1)
            s.ball((x+32*k,HEIGHT-100,0),6.8 if small else 9.8,WARM)
            s.rod((x+32*k,HEIGHT-84,-4),(x+32*k,HEIGHT-63,-4),1.4,SEA)
        s.rod((x-34,91,0),(x+34,91,0),4,GOLD)
        s.rod((x-39,HEIGHT-62,0),(x+39,HEIGHT-62,0),3,GOLD)
        px=x-16+32*int(obj['hand'][r,i])
        s.tri((px-17,HEIGHT-24,-1),(px+17,HEIGHT-24,-1),(px,HEIGHT-62,-1),BRASS)
        s.rod((px-18,HEIGHT-24,0),(px+18,HEIGHT-24,0),2,CREAM)
        s.ball((px,HEIGHT-62,0),10,BRASS)
        s.ball((px-3,HEIGHT-62,7),7,IVORY)
    for j in range(D):
        for i in range(Q):
            q=curves[r,j,i]
            pts=[(x,144+j*H+n,z) for n,(x,z) in enumerate(q) if n%4==0]
            s.line(pts,2.25,[0xd79b58,0xdb9e5d,0xd69e61][i%3])
    frame=s.frame(WIDTH,HEIGHT,az=az,m=m)
    path=Path(save)/f'{name}{r+1}.jpg'
    Image.fromarray(frame).save(path,quality=quality,optimize=True,subsampling=2)
    print(path.name,path.stat().st_size,flush=True)

if __name__=='__main__':
    obj=dict(np.load(sys.argv[1]))
    curves=np.load(sys.argv[2])
    for r in range(int(sys.argv[4]) if len(sys.argv)>4 else R):
        for k in range(2):
            AZ=.42*(-1)**k
            assembly(obj,curves,r,sys.argv[3],name=["reed","leaf"][k],quality=69)
