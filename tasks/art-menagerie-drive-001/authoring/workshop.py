"""Independent profiles, mask sculptures and accessories. Dimensions in mm."""
import math, numpy as np, random
from math import cos,sin,radians,hypot,atan2,degrees
import ctypes as ct
from pathlib import Path
from functools import lru_cache
import cv2
cv2.setNumThreads(1)
lib=ct.CDLL(str(Path('light.so').absolute()))
lib.light.argtypes=[ct.c_int,ct.c_int,ct.c_double,ct.c_int,ct.c_void_p,ct.c_void_p]
K='211820'; B='633326'; C='ad5532'; G='e8a938'; W='ffe8bd'; R='cc3430'; T='42b6a6'; P='ff9d7d'; D='325179'
@lru_cache(None)
def col(c):
    return tuple(bytes.fromhex(c))
def start(x,y,z,angle,yaw=0,flip=1,sx=1,sy=1):
    global base,Q
    a,b=map(radians,[angle,yaw])
    Q=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])@np.array([[cos(b),0,sin(b)],[0,1,0],[-sin(b),0,cos(b)]])@np.diag([flip*sx,sy,1])
    base=np.array([x,y,z])
def e(x,y,w,h,c,ang=0,z=0,r=None):
    # A profile relief has much less depth than a solid mask.
    if r is None:r=min(w,h)*(.23 if relief else .76)
    a=radians(ang)
    U=Q@np.array([[w*cos(a),-h*sin(a),0],[w*sin(a),h*cos(a),0],[0,0,r]])
    center=base+Q@np.array([x,y,z])
    pigment=col(c)
    if relief:
        pigment=col(foil.get(c,leaf))
    shapes.append((*center,*np.linalg.inv(U).ravel(),*pigment,*np.linalg.norm(U[:2],axis=1),1))
def line(x,y,X,Y,w,c,z=0):
    e((x+X)/2,(y+Y)/2,hypot(X-x,Y-y)*.5+w*.52,w,c,degrees(atan2(Y-y,X-x)),z)
def path(seq,w,c,z=0):
    for (x,y),(X,Y) in zip(seq,seq[1:]):line(x,y,X,Y,w,c,z)
    for x,y in seq[1:-1]:e(x,y,w,w,c,0,z)
def eye(x,y,s,z):
    e(x,y,s,s,W,0,z)
    e(x+.14*s,y,.67*s,.78*s,K,0,z+.68*s)
    e(x-.05*s,y-.27*s,.20*s,.20*s,'fff5ed',0,z+1.17*s)
def star(x,y,n,l,w,c,z=0,phase=0):
    for i in range(n):
        a=phase+i*360/n
        e(x+.64*l*cos(radians(a)),y+.64*l*sin(radians(a)),.36*l,w,c,a,z)
def head(i,front,f):
    # Paired but separately composed forms. b is the animal's coat colour.
    b=[f,W,T,C,G,W,G,C,'a09896',C,'ad7154',W,'b9a9aa',W,G,C,G,'d96732',C,W,P,W,C,'70c46b',D,B,T,G,'95a551',R,R,'b17aba'][i]
    if front:
        x,y,w,h=0,3,24,25
        if i in (5,7,10,17,18,19,21):w,h=20,28
        if i==4:y,w,h=7,15,26
        if i==0:w,h=21,24
        if i==1:y,w,h=13,20,20
        if i in (12,15,16,25):w,h=21,19
        if i in (28,29,30):w,h=13,16
        if i==3:y,w,h=12,17,20
        if i==6:y,w,h=10,21,22
        if i==2:y,w,h=13,24,18
        if i==26:y,w,h=10,12,14
        e(x,y,w,h,b,0,0,15)
        for d in [-1,1]:
            if i==0:
                e(28*d,0,14,29,b,15*d,-4)
                e(31*d,-1,8,19,P,15*d,1)
                e(15*d,21,4,13,W,-18*d,12)
            if i==1:
                e(12*d,-18,8,24,W,15*d,-1)
                e(12*d,-18,4,19,P,15*d,5)
            if i==2:e(28*d,17,14,5,T,30*d,-4)
            if i==3:
                path([(8*d,-1),(22*d,-15),(25*d,-35)],3,G)
                line(20*d,-13,36*d,-23,3,G)
                line(23*d,-20,14*d,-31,2.5,G)
                e(21*d,2,12,5,b,-15*d)
            if i==4:
                e(22*d,-10,12,6,b,-27*d);e(9*d,-24,3,13,C)
                e(9*d,-36,5,5,C);e(6*d,-10,4,5,C,0,9)
            if i==5:
                e(28*d,-9,13,19,G,0,2);e(29*d,-8,6,11,B,0,12)
                e(26*d,-6,5,7,G,0,16)
            if i==6:e(6*d,28,6,10,R,-24*d,7)
            if i in (7,14,17):
                l=18 if i==17 else 13
                e(17*d,-16,9,l,b,24*d,-3)
                e(17*d,-16,5,l*.68,P,24*d,4)
            if i==7:e(17*d,16,4,14,W,17*d,18)
            if i==8:e(23*d,-16,8,12,b,30*d,-1)
            if i==9:
                e(20*d,-20,8,16,B,38*d,-3)
                e(12*d,-3,13,15,W,0,12);e(12*d,-3,10,11,G,0,17)
            if i==10:e(10*d,25,4,17,W,-4*d,15)
            if i==12:
                e(23*d,-15,17,17,b);e(23*d,-15,12,12,P,0,10)
            if i==13:
                e(20*d,-18,11,11,K);e(11*d,1,8,12,K,25*d,10)
            if i==14:
                for j in range(3):line(12*d,12,35*d,6+j*6,1.45,W,21)
            if i==15:e(23*d,0,10,24,B,-15*d,4)
            if i in (18,19):
                e(12*d,-23,6,13,b,18*d);e(12*d,-22,3,8,B,18*d,5)
                if i==19:
                    for j in range(3):e(12*d,1-j*7,10,2,K,-29*d,12)
            if i==20:e(16*d,-18,7,7,P)
            if i==21:
                e(26*d,-6,13,6,B,-10*d)
                path([(14*d,-12),(28*d,-22),(31*d,-33)],3.5,W)
                e(0,26,6,6,G,0,26);e(0,26,3,3,B,0,31)
            if i==22:
                e(24*d,-2,10,10,C);e(25*d,-2,6,6,P,0,6)
                e(8*d,0,11,12,W,0,10)
            if i==23:e(16*d,-16,11,12,b,0,3)
            if i==25:
                e(13*d,-18,8,19,B,13*d)
                path([(12*d,1),(32*d,-16),(40*d,6),(29*d,2),(22*d,13)],5,B,-6)
            if i==27:
                for j in (-1,1):e(29*d,6+j*7,11,6,R,45*d*j)
            if i==28:
                e(17*d,12,17,16,C,0,-8)
                e(20*d,13,10,11,G,0,2)
                line(5*d,-3,13*d,-23,3,b)
            if i==29:
                e(21*d,-12,15,22,f,35*d,-6)
                e(21*d,15,13,16,T,-30*d,-5)
                e(24*d,-12,6,9,W,35*d,6)
                line(4*d,-6,12*d,-32,1.5,B)
            if i==30:
                path([(7*d,6),(27*d,9),(33*d,-8)],4,b)
                e(32*d,-16,9,11,b,15*d);e(28*d,-24,4,8,R)
                for j in range(3):line(7*d,11,30*d,16+j*6,2.7,R)
            if i==31:
                for j in range(4):path([(8*d,10),(d*(10+j*5),26-5*j),(d*(10+j*9),33-j*7),(d*(12+j*9),29-j*7)],3.2,b)
        if i==0:path([(0,7),(1,30),(8,35),(17,32)],6,b,18)
        if i==2:
            e(0,-17,4,24,W,0,3)
            for j in range(4):e(0,-14-5*j,4,1.5,G,-27,6)
        if i in (1,3,4,5,7,8,10,12,13,14,15,16,17,18,19,20,21,22,25):
            xx=20 if i in (20,8) else (15 if i in (7,10,21) else 11)
            yy=18 if i!=12 else 13
            e(0,yy,xx,10,P if i in (7,20,21) else W,0,16)
            if i in (7,18,19,20,21):
                for d in [-1,1]:e(xx*d*.48,yy-1,2.6,4,B,d*15,24)
            else:e(0,yy-5,5,4,K,0,24)
        if i==8:e(0,0,5,16,W,0,24)
        if i==16:star(0,3,17,39,8,B,-10)
        if i==6:
            for j in (-1,0,1):e(j*9,-21,7,13,R,j*15)
        if i in (6,9,11,24,26):e(0,13,20 if i==11 else 8,16 if i==24 else 7,G,0,21)
        if i==24:e(0,24,7,6,R,0,28)
        if i==11:e(0,16,17,1.3,C,0,27)
        if i==18:e(0,-20,6,17,B,0,6)
        if i==19:e(0,-20,4,16,K,0,9)
        if i==26:
            for j in range(-3,4):
                a=radians(27*j)
                e(25*sin(a),2-25*cos(a),10,18,T,j*27,-7)
                e(32*sin(a),2-32*cos(a),5,7,D,j*27,4)
        if i==27:e(0,14,11,5,R,0,18);e(0,14,7,2,K,0,22)
        for d in (-1,1):
            ex,ey=(16,-16) if i==23 else (13,-23) if i==28 else (12,-3) if i==9 else (.43*w,y-4)
            eye(ex*d,ey,7 if i in (9,23) else 4,22 if i==9 else 18)
        return
    # Tin profile. Shallow repoussé, punched eye and contrasting outline.
    e(-5,5,22,20,b)
    for j in range(3):
        e(-16+j*2,4+j*6,6,1.3,G if b!=G else B,30,6)
    if i==0:
        e(-21,3,15,25,b,-19,5);e(-22,3,10,18,P,-16,9)
        path([(11,5),(19,7),(23,28),(31,32),(38,24)],5,b,2)
        line(7,16,26,21,3,W,10)
    if i==1:
        for d in (0,1):
            e(-22+15*d,-19,7,21,b,-35+33*d)
            e(-22+15*d,-19,3,16,P,-35+33*d,3)
        e(12,13,13,8,W,0,4);e(21,10,4,3,P,0,8)
    if i==2:
        line(10,-2,38,-26,3,W)
        for j in range(4):e(16+j*5,-8-4*j,4,1.4,G,35,3)
        path([(-14,4),(-30,16),(-37,9)],6,T)
        e(-5,24,11,5,T,-28)
    if i in (3,4,5,7,8,15,16,17,18,19,21):
        e(16,13,20 if i in (4,8,18,19) else 15,12 if i in (7,8,21) else 8,P if i in (7,21) else b,20,2)
        e(31 if i in (4,8,18,19) else 26,15,4,4,K,0,6)
    if i==3:
        path([(-7,-4),(-18,-20),(-8,-38)],3,G)
        path([(-16,-17),(-29,-24),(-32,-34)],3,G)
        line(-14,-28,2,-32,2.5,G)
        e(-21,-8,11,5,C,25,3)
    if i==4:
        for d in (-1,1):
            e(d*7-2,-19,3,11,C);e(d*7-2,-31,4,5,G)
        e(-20,-13,13,6,b,30)
        for x,y in [(-12,-3),(-7,10),(7,15),(-1,20)]:e(x,y,4,4,C,0,7)
    if i==5:
        for j in range(3):e(-15,-6,23-7*j,22-7*j,[G,B,G][j],0,5+j*4)
    if i==6:
        for j in range(4):e(-22+8*j,-19,6,9+j*2,R,-18)
        e(22,7,14,6,G,5);e(8,23,7,13,R,0,5)
    if i in (7,14,17):
        e(-10,-16,9,17,b,-18)
        e(-10,-16,5,11,P,-18,5)
    if i==7:e(19,10,4,14,W,21,9)
    if i==8:
        e(24,-4,5,17,W,25);e(14,0,4,7,W,10)
        e(-16,-12,6,12,b,-20)
    if i==9:
        for d in (-1,1):e(-5+d*14,-13,6,15,B,d*43,-3)
        e(6,1,15,15,W,0,6);e(6,1,10,10,G,0,10)
        e(19,12,6,9,G,-25)
    if i==10:
        e(16,13,13,8,W,0,7);e(25,8,5,4,K,0,11)
        for j in (0,1):e(13+j*9,24,3.5,16,W,-15,5)
    if i==11:
        e(23,10,17,7,G);e(23,12,15,1.2,B,0,4)
    if i==12:
        e(-18,-12,18,17,b,0,5);e(-18,-12,12,11,P,0,10)
        e(13,14,13,7,b);e(25,13,4,4,K)
    if i==13:
        e(-18,-15,11,11,K);e(6,0,8,11,K,-30,6);e(16,12,6,4,K,0,6)
    if i==14:
        for j in range(3):line(9,11,35,6+j*7,1.55,W,7)
        e(17,10,5,3,P,0,8)
    if i==15:e(-13,4,12,25,B,13,8)
    if i==16:
        star(-6,6,14,36,9,B,-6)
        e(-15,-11,9,9,G,0,6)
    if i==17:e(10,18,17,6,W,-8,6)
    if i in (18,19):
        for j in range(6):e(-27+j*3,17-j*7,11,5,B if i==18 else K,-20)
        e(-7,-19,6,13,b,-22)
        if i==19:
            for j in range(5):e(-14+j*6,3+j*.5,2,15-j*2,K,-22,6)
    if i==20:
        e(-15,-14,7,7,P);e(16,15,21,15,P,0,5)
        e(29,8,3,4,B,0,11);e(17,29,4,6,W)
    if i==21:
        path([(-8,-5),(-19,-22),(-22,-31)],4,G)
        e(-20,-4,16,7,B,15,5)
        e(0,-6,9,6,K,0,6)
        e(24,22,6,6,G,0,9);e(24,22,3,3,B,0,12)
    if i==22:
        e(-24,4,12,12,C);e(-24,4,8,8,P,0,4)
        e(5,4,12,15,W,0,5);e(13,15,16,8,W,0,7)
        e(22,12,4,2,B,0,10)
    if i==23:
        e(9,-11,13,13,b,0,5);e(11,10,21,10,b,0,4)
        line(-9,12,26,13,1.6,B,8)
    if i==24:
        e(21,0,20,11,G,17,5);e(35,6,6,8,R,22,10)
        e(5,13,8,11,W,0,5)
    if i==25:
        e(-7,-16,8,19,B,-14)
        path([(-15,8),(-29,-9),(-39,5),(-28,6),(-22,16)],5,B)
    if i==26:
        for j in range(4):
            x=-28+9*j
            line(-7,-6,x,-29,2,T);e(x,-29,6,8,T,-18);e(x,-29,3,5,D,0,4)
        e(19,7,10,4,G)
    if i==27:
        for d in (-1,1):e(-30,5+d*8,7,13,R,d*26)
        e(-7,-11,12,9,R);e(0,17,13,5,R,-18,8)
        e(17,9,6,3,R)
    if i==28:
        e(-12,3,19,20,C,0,4);e(-12,3,13,13,G,0,9)
        e(-12,3,7,7,C,0,12)
        e(-3,21,32,7,b);e(19,10,8,14,b,23,4)
        line(19,6,28,-16,2.8,b)
    if i==29:
        e(-15,-10,15,25,f,-28,4);e(-20,12,14,15,T,0,10)
        e(-15,-14,7,9,W,0,11);line(6,4,22,-25,2,B)
    if i==30:
        for j in range(4):line(-14+j*7,7,-23+j*9,30,3,b)
        path([(6,4),(28,10),(30,-10)],4,b)
        e(30,-14,9,12,b);e(25,-21,4,10,b)
    if i==31:
        for j in range(5):path([(j*4-12,12),(j*9-24,29),(j*10-18,34),(j*10-15,26)],3,b)
    if i==23:eye(10,-11,8,12)
    elif i==28:eye(28,-16,5,12)
    else:eye(6,0,7 if i==9 else 4.5,15)
def prop(i,solid,f):
    k=int(solid)
    r=1 if solid else -1
    if solid:
        rebuilt(i,f)
        return
    if i==0:
        line(0,-29,0,24,2.8,G)
        path([(0,20),(-7,27),(-13,20)],2.8,G)
        for d in (-1,1):e(d*(11+2*k),-10,20,8+6*k,f,d*(5+15*k))
        e(0,-13,14,9+5*k,R,0,6)
    if i==1:
        e(0,-22,9,9,G);e(0,-22,4,5,K,0,7)
        line(0,-15,0,26,3.5,W);line(-17,-10,17,-10,3.5,G)
        for d in [-1,1]:
            path([(0,25),(d*16,19+k*4),(d*26,4)],3.5,W)
            line(17*d,10,27*d,4,3,W)
    if i==2:
        line(-3,-6,3,-27,3,B);e(-9,-19,12,6,T,25)
        for d in [-1,1]:e(d*(8+2*k),6,15,21,R,d*14)
        e(-12,0,3,7,W,20,13)
    if i==3:
        for j in [-1,0,1]:e(j*8,-20,5,12,T,j*(31+16*k))
        e(0,-1,12,14,C);e(0,11,7,19,C)
        for j in range(3):e(3*r*(-1)**j,-5+j*8,5,1.3,G,10,10)
    if i in (4,5):
        e(-17,0,11,15,G);e(-17,0,7,10,K,0,9)
        e(0,7,15+6*(i==5),19+3*k-6*(i==5),f,0,7)
        if i==4:
            e(2,-9,11-k*3,14,f,0,7)
            e(3,-22,13,4,G,7*r,10)
        else:
            path([(12,8),(22,1),(28,-12)],5,f)
            e(0,-8,16-k*4,4,R,0,9);e(0,-14,5,5,G,0,10)
        if k:star(0,6,6,9,2,G,23)
    if i==6:
        star(0,0,5+3*k,29,9-k*3,f,0,-90)
        e(0,0,11,11,G,0,5);e(0,0,6,6,R,0,13)
    if i==7:
        e(0,0,7,26,T)
        for d in (-1,1):path([(0,8),(15*d,4),(20*d,-6-d*(6+4*k))],5,T)
        e(0,-25,6,5,R,0,4)
        e(0,23,13,6,C,0,5)
    if i==8:
        e(0,9,9-k*3,18,W);e(0,-9,26-k*5,12+6*k,R)
        for d in [-1,0,1]:e(d*12,-9-6*(d==0),4,4,W,0,13)
    if i==9:
        e(-13,-13,11+3*k,11+3*k,G);e(-13,-13,6,6,B,0,11)
        line(-8,-9,22,21,4,G)
        for j in range(2+k):line(22-6*j,21-6*j,15-6*j,28-6*j,3,G)
    if i==10:
        e(0,-17,9,10,G);e(0,-17,5,6,K,0,8)
        line(0,-9,0,15,3,G);e(0,14,13,14,W,0,4);e(0,8,15,5,W,0,4)
        if k:line(0,8,0,23,2,C,16)
    if i==11:
        line(0,-10,0,28,5,C);e(0,-14,21+6*k,7,W)
        e(-17,-14,6,12,W)
        if k:line(12,-15,26,-6,4,W)
    if i==12:
        for d in (-1,1):
            e(12*d,15,9,11,R);e(12*d,15,5,6,K,0,9)
            line(8*d,9,-(12+6*k)*d,-25,3.5,W)
        e(0,-1,4,4,G,0,6)
    if i==13:
        star(0,0,9+4*k,31,2+k,G,0)
        e(0,0,15,15,R,0,4);e(0,0,10,10,G,0,15)
    if i==14:
        e(0,0,24,26,G)
        e(9,-6,18+k*3,21,'241a23',0,18)
        star(15,-8,5,12,3,W,35)
    if i==15:
        for d in (-1,1):e(10*d,-2,13+2*k,27,R,33*d)
        e(-11,-10,3,7,W,33,11)
    if i==16:
        e(0,17,14,12,C);e(0,1,11,10,C)
        line(0,-24,0,22,3.5,B,10);e(0,-22,6,7,G)
        for d in (-1,1):e(7*d,11,1.5,5,K,20*d,11)
        line(18,-24,18,24,2.1,W)
    if i==17:
        e(0,-18,11,12,G);e(0,-18,7,8,B,0,10)
        e(0,3,16+6*k,19,R,0,10)
        for j in [-1,1]:e(0,2+17*j,15,4,G,0,13)
        for j in (-1,0,1):e(9*j,2,2,15,W,0,27)
        line(0,17,0,29,3.5,G,14)
    if i==18:
        for j in range(-12,13,4):e(0,j,30,4,W)
        for d in (-1,1):line(d*26,-11,0,6,2,C,5)
        e(0,7,5,5,R,0,7)
    if i==19:
        e(0,-20,5,6,G);e(0,21,6,6,R)
        e(0,1,15+k*4,20,G);e(0,14,25,6,G,0,7)
        if not k:e(0,-5,13,2,C,0,13)
    if i==20:
        e(0,5,8,20,W);e(0,-20,5,10,G,12)
        e(0,21,22,6,G)
        if k:
            for d in (-1,1):
                path([(0,16),(15*d,8),(18*d,-3)],3,G)
                e(18*d,-7,5,11,W);e(18*d,-22,3,7,G)
    if i==21:
        e(0,17,29,8,C);line(-2,-26,-2,16,2,G)
        for d in (-1,1):
            for j in range(6):line(-2+d*4,-18+j*5+5*d,-2+d*(6+j*3),-18+j*5+5*d,3,W if d==1 else R)
    if i==22:
        line(-18,0,22,0,2.5,W)
        for d in (-1,1):
            line(-16,0,-26,10*d,4,W)
            for j in range(4):line(j*6-9,0,j*6-14,12*d,2,W)
        e(18,0,10,10,W);e(20,-3,2.5,2.5,K,0,9)
    if i==23:
        for d in range(-1,2):
            e(19*d,-2,6,20,G,18*d);e(25*d,-19,5,5,R)
        e(0,13,26,8,G,0,5)
        for d in (-1,0,1):e(d*14,13,4,4,T,0,12)
    if i==24:
        e(0,8,11+3*k,19,T);e(0,-12,5,14,T);e(0,-24,6,3,G)
        e(0,8,9,7,W,0,11)
    if i==25:
        for j in range(7):e(0,j*4,13-j*1.6,5,G)
        for d in (-1,1):e(d*8,-8,11,11,P if d==1 else W,0,3)
        e(0,-18,10,10,T);e(4,-27,4,4,R,0,6)
    if i==26:
        for d in [-1,1]:
            e(12*d,12*d,15,6,T,45)
            e(12*d,-12*d,15,6,R,-45)
        e(0,0,6,6,G,0,6);line(0,0,0,29,2.5,G,-4)
    if i==27:
        for d in (-1,1):
            e(0,d*22,21,4,G)
            line(16*d,-22,16*d,22,2.2,G)
            e(0,d*13,10,10,W);e(0,d*8,5,9,W)
            e(0,d*14,7,5,R,0,9)
    if i==28:
        for d in (-1,1):
            path([(0,21),(15*d,14),(20*d,-6),(16*d,-21),(23*d,-26)],4,G)
        line(-16,-12,16,-12,3,G)
        for j in range(-2,3):line(j*5,-12,j*5,17,1.6,W)
    if i==29:
        line(0,-23,0,26,2.5,G)
        for j in range(4):
            for d in [-1,1]:e(8*d,j*8-13,10,4,G,-42*d)
        e(0,-22,5,8,G)
    if i==30:
        for j in range(10):e(0,-26+4*j,3+4*min(j,9-j),4,T if j<=4 else R)
        line(0,-26,0,11,1.7,W,5)
        path([(0,11),(7,17),(-4,22),(4,28)],2,G)
    if i==31:
        for j in range(-9,18,4):e(0,j,20,5,R)
        for d in (-1,1):e(7*d,-17,10,6,G,-30*d)
        line(0,-14,0,20,3,G,6);line(-20,1,20,1,3,G,6)
def rebuilt(i,f):
    if i==0:
        path([(0,-25),(0,23),(9,28),(14,22)],3,W)
        for j in range(-2,3):e(j*11,-10+abs(j)*3,9,12,[T,f,G,f,T][j+2],j*16)
        e(0,-24,3,5,G)
    if i==1:
        path([(-27,0),(-22,15),(0,25),(21,15),(27,0)],4,G)
        path([(-14,-9),(14,-9)],4,W)
        line(0,-16,0,24,4,G)
        e(0,-21,8,8,T);e(0,-21,4,4,K,0,7)
        for d in (-1,1):e(d*23,3,7,5,W,30*d)
    if i==2:
        e(0,7,21,18,'a8bb45');e(0,17,16,10,'a8bb45')
        path([(0,-9),(2,-19),(9,-25)],2,B)
        e(-7,-16,13,5,T,14)
        e(-11,3,3,6,W,12,13)
    if i==3:
        for j in (-1,0,1):path([(0,-4),(j*5,-13),(j*14,-21+abs(j)*5)],4,T)
        for j in range(8):e(0,j*4-4,13-1.5*j,5,'ec7745')
    if i==4:
        e(15,-7,10,12,G);e(15,-7,6,8,K,0,9)
        e(-2,9,19,16,f,0,7)
        e(-2,-9,8,15,f,0,6)
        e(-2,-21,11,3,G,0,9)
        for q in [-7,0,7]:e(-2+q,9,2,11,W,q,18)
    if i==5:
        path([(-14,10),(-26,3),(-24,-13),(-8,-14)],3,B)
        path([(6,10),(18,6),(21,-8),(27,-10)],4,T)
        e(-3,7,17,17,T,0,8)
        e(-3,-10,13,3,G,0,7)
        e(-3,-16,6,5,G,0,7)
        star(-3,5,5,10,2.5,W,22)
    if i==6:
        path([(0,25),(0,4)],3,T)
        e(9,13,12,5,T,-31)
        star(-3,-10,8,19,5,R,0)
        e(-3,-10,8,8,G,0,7)
    if i==7:
        path([(0,8),(-18,0),(-18,-19)],5,'7fa853')
        path([(0,5),(14,5),(18,-7)],5,'7fa853')
        e(0,-6,8,22,'7fa853')
        for j in (-1,0,1):e(j*6,17,6,10,R,-10*j,5)
        e(0,10,17,4,G,0,12)
    if i==8:
        for d in (-1,1):
            e(d*11,8-7*d,7,16,W,d*14)
            e(d*14,-6-7*d,14,10,R,d*16)
            e(d*18,-10-7*d,3,3,W,0,9)
    if i==9:
        for d in (-1,1):
            e(8*d,-17,8,8,G);e(8*d,-17,4,4,K,0,6)
        e(0,-9,7,7,G)
        line(0,-6,0,26,3.5,G)
        for j in (15,24):line(0,j,12,j,3.5,G)
    if i==10:
        path([(-8,-24),(8,-24),(0,-12),(-8,-24)],3,T)
        line(0,-12,0,17,3,C)
        for j in range(6):e(0,6+j*4,15-2*j,5,'9da3ad')
        line(0,5,0,22,2,W,7)
    if i==11:
        line(0,-17,0,28,4,G)
        e(-6,-12,17,10,'9da3ad')
        e(-21,-12,5,13,K)
        path([(1,-11),(12,-14),(25,-6)],5,'9da3ad')
    if i==12:
        for d in (-1,1):
            e(9*d,15,8,11,T,-15*d)
            e(9*d,15,4,7,K,-15*d,7)
            line(6*d,6,-18*d,-20,4,W)
        e(0,0,5,5,G,0,5)
    if i==13:
        star(0,0,15,30,2.9,G,0)
        e(0,0,16,16,'ff8336',0,8)
        e(-4,-5,5,4,G,0,20)
    if i==14:
        for j in range(-8,9):
            a=radians(12*j)
            e(-18*cos(a),21*sin(a),10-.94*abs(j),9-.76*abs(j),W)
        star(13,0,5,13,3,G,8,-90)
    if i==15:
        e(0,3,17,16,R)
        for d in (-1,1):e(d*10,-7,12,13,R,-32*d)
        e(0,16,8,9,R);e(-10,-8,4,4,P,0,11)
    if i==16:
        e(-3,15,12,13,G);e(-3,-1,11,8,G);e(-3,6,7,8,G)
        e(-3,-21,5,8,C);line(-3,-20,-3,20,2,K,11)
        for d in (-1,1):line(d*5-3,10,d*5-3,16,1.6,K,12)
        line(15,25,15,-22,2.3,B)
    if i==17:
        e(0,-21,10,8,B);e(0,-21,6,4,K,0,9)
        e(0,0,23,17,G)
        for d in (-2,-1,0,1,2):e(d*8,0,5,17,R,-d*7,10)
        for d in (-1,1):e(0,16*d,13,3,G,0,14)
        for d in (-1,0,1):e(6*d,23,3,8,G,d*9)
    if i==18:
        for j in range(7):e(0,-17+j*4,6+j*3,4,W)
        for j in range(6):e(0,1+j*4,25,5,T)
        for d in (-1,1):line(d*21,-2,0,12,2,G,7)
        e(0,12,6,6,R,0,10)
    if i==19:
        e(0,-19,7,7,B)
        e(0,-1,14,19,'96bec4')
        for j in range(5):e(0,4+j*3,15+2*j,4,'96bec4')
        e(0,21,6,7,G)
        e(0,13,21,3,D,0,5)
    if i==20:
        for d in (-1,1):
            path([(0,19),(14*d,9),(17*d,-1)],3,G)
            e(17*d,-6,5,11,W);e(17*d,-22,3,7,'ff8833')
        e(0,1,6,16,W);e(0,-22,4,8,'ff8833')
        e(0,22,16,5,G)
    if i==21:
        for j in range(4):e(0,13+3*j,28-3*j,4,T)
        line(-8,-25,-8,18,2,C)
        for j in range(8):line(-4,-20+4*j,3+j*3,-20+4*j,3,W)
        e(-14,-20,8,4,R)
    if i==22:
        e(-17,1,11,10,G)
        e(-20,-1,3,3,K,0,10)
        line(-11,0,17,0,3,W)
        for d in (-1,1):
            for j in range(3):line(-6+8*j,0,0+8*j,d*(13-2*j),2,W)
            e(20,6*d,5,10,G,-d*32)
    if i==23:
        e(0,11,23,11,G)
        for j in range(-2,3):
            e(10*j,-1,6,19-abs(j)*3,G,12*j)
            e(13*j,-18+3*abs(j),4,4,T)
        e(0,12,19,3,R,0,8)
    if i==24:
        e(0,-13,6,13,D);e(0,-23,8,4,G)
        e(0,9,15,18,D)
        e(0,8,13,11,W,0,12)
        star(0,8,6,7,1.6,R,22)
    if i==25:
        for j in range(6):e(0,j*4+4,11-1.6*j,5,C)
        e(0,-7,15,14,W);e(0,-15,10,9,P,0,6)
        e(0,-24,6,6,R)
    if i==26:
        line(0,0,0,27,3,C)
        for j in range(4):
            a=radians(15+90*j)
            e(15*cos(a),15*sin(a),14,7,[R,G,T,W][j],30+90*j,5)
        e(0,0,7,7,G,0,12)
    if i==27:
        for d in (-1,1):
            line(15*d,-23,15*d,23,3,W)
            e(0,d*23,21,3,C)
            for j in range(5):e(0,d*(1+j*4),3+j*2,4,G if d==1 else T)
    if i==28:
        line(-17,-14,17,-14,3,G)
        for d in (-1,1):
            path([(0,21),(16*d,16),(24*d,-3),(18*d,-21)],4,C)
            e(18*d,-21,6,6,G)
        e(0,17,16,8,G)
        for j in range(-3,4):line(j*4,-14,j*4,15,1.4,W)
    if i==29:
        line(0,-20,0,27,2.5,T)
        for j in range(3):
            for d in (-1,1):e(7*d,j*9-11,9,5,G,-50*d)
        e(0,-21,4,8,G)
        e(-9,16,11,4,T,30)
    if i==30:
        for d in (-1,1):
            path([(0,14),(d*17,-7),(0,-26)],3,R)
        line(0,-26,0,14,2,W)
        line(-17,-7,17,-7,2,W)
        path([(0,14),(-8,19),(4,26)],2,G)
    if i==31:
        for j in range(-9,18,4):e(0,j,18,5,T)
        for d in (-1,1):
            e(11*d,-15,10,8,R,-30*d)
            e(11*d,-15,6,4,K,-30*d,7)
        e(0,-7,22,4,G,0,8)
        line(0,-14,0,20,3,G,9)

scale=1.5
def figure(i,j,w,rng,u=0):
    global shapes,relief,foil,leaf
    shapes=[]
    relief=False
    front=w is not None
    ch=rng.choice
    # Plated repoussé. Compare antique white metal, bronze and gilding.
    leaf,highlight,oxide=ch([('d79857','ffe4ac','804623'),('bfc2c7','e6f5ff','616376'),('ce805a','ffc584','784334'),('c6a85b','ffe1a0','7f5026')])
    foil={K:'291e27',W:highlight,G:highlight,B:oxide,C:oxide,P:highlight,R:oxide,T:leaf,D:oxide,'fff5ed':'fff5ed','241a23':'241a23'}
    tone=ch(['d59351','8c6865','ad7f6b','748d9b','976c7b'])
    dye=ch(['bc433f','8372a5','2b9a91','466599','cd6944','669b62'])
    suit=ch(['aa2a32','90486b','1e776e','3d5985','a3552c'])
    start(0,0,0,0)
    # Lifting pad and spindle, lacquer robe, handgrip and arm.
    e(86,145,50,5.5,G);e(86,139,44,4,C)
    e(86,142,43,2,W,0,6)
    e(85,178,6,41,G,0,-6)
    e(84,110,24,30,suit,-18,-5)
    e(90,128,30,11,suit,0,5)
    for d in range(5):e(69+d*10,124,3,10,G,-8,14)
    e(73,91,21,6,W,-17,8)
    e(103,104,18,9,suit,10,-2)
    e(125,108,18,7,suit,-7,-3)
    e(141,104,7,7,W)
    line(141,105,146,65,2.3,G)
    line(59,53,78,97,6,G,-6)
    if front:
        path([(68,104),(49,94),(24,94),(24,99+9*w)],2.1,G,-5)
        for q in range(5):
            offset=32*u if q>=w else 0
            e(24,102+q*9+offset,8,5.3,B,0,0)
            e(24,103+q*9+offset,15,3.6,W,0,2)
            e(24,101+q*9+offset,14,2.6,G,0,5)
        e(24,98+9*w,5,2,C)
        e(24,148+32*u,18,4,B)
    else:
        # Folded sleeve
        e(56,107,9,20,suit,25,-5)
        e(51,122,10,7,G,0,5)
    relief=not front
    U=rng.uniform
    start(54+U(-2,2),50+U(-2,2),32,U(-24,24)+(u-.5)*18,U(-13,13)+(u-.5)*12 if front else U(-5,5)+(u-.5)*16,ch([-1,1]),U(.82,1.06),U(.82,1.05))
    head(i,front,tone)
    start(146+U(-3,3),65+U(-3,3),20,U(-47,47)+(u-.5)*18,U(-16,16)+(u-.5)*23,ch([-1,1]),U(.89,1.18),U(.89,1.16))
    prop(j,front,dye)
    return raster(192,192)
def raster(w,h):
    obj=np.array(shapes,dtype='d')
    im=np.zeros((int(h*scale),int(w*scale),4),np.uint8)
    lib.light(im.shape[1],im.shape[0],scale,len(obj),obj.ctypes.data,im.ctypes.data)
    im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    return im
def stage():
    global shapes,relief
    shapes=[]
    relief=False
    start(0,0,0,0)
    for d in [0,192]:
        e(96,d,144,7,'87482a')
        e(d,96,5,145,'a9673c')
        for k in [0,192]:
            e(k,d,12,12,G,0,5)
        e(96,d,121,1,G,0,7)
    for x in (78,92):
        e(x,181,2,18,'84644d')
    deck=raster(192,192)
    y,x=np.indices((192,192))
    grad=np.clip(1-((x-105)**2+(y-91)**2)/23000,.1,1)
    sky=np.array([24,14,24])+grad[...,None]*np.array([26,22,29])
    return (sky*(1-deck[:,:,3:]/255)+deck[:,:,:3]).astype('uint8')
def composite(actor,base,dy=0):
    actor=np.roll(actor,dy,axis=0)
    actor[:dy]=0
    a=actor[:,:,3:].astype(np.float32)*(1/255)
    shade=cv2.GaussianBlur(a[:,:,0],(13,13),2)
    shadow=np.roll(shade,(4,4),(0,1))
    shadow[:4,:]=0
    result=np.clip(actor[:,:,:3]+base*(1-a)*(1-shadow[:,:,None]*.65),0,255).astype('uint8')
    result[dy+150:186,82:90]=result[dy+151,82:90]
    result[186:]=base[186:]
    return result
if __name__=='__main__':
    from PIL import Image
    out=[]
    rng=random.Random(650)
    deck=stage()
    for w in [None,5]:
        for j in range(4):
            out.append(np.hstack([composite(figure(i,i,w,rng),deck) for i in range(8*j,8*(j+1))]))
    Image.fromarray(np.vstack(out)).save('cast.png')
