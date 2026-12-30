"""The indexing bench. Movie frames are rendered from moving solids."""
import json, sys, subprocess, math
from pathlib import Path
import numpy as np
from PIL import Image
from stage import Scene, Studio, headbase, sprig, strip
from mechanism import C, R, RECESS, START, RADIUS, PERIOD, CYCLES

pi=math.pi
sin=math.sin
cos=math.cos

def ease(x):
    t=max(0,min(1,x))
    return t*t*(3-2*t)

def camera(yaw,lift):
    return (cos(yaw),sin(yaw),0), (sin(yaw)*sin(lift),-cos(yaw)*sin(lift),-cos(lift))

def transform(data,delta,angle=0.,org=(0,0,0),flip=False):
    a=data.copy()
    v=a[:,3:].reshape(-1,3)
    if flip:
        v[:,1]=39-v[:,1]
        v[:,2]=C-v[:,2]
    if angle:
        y0,z0=org[1:]
        y=v[:,1]-y0
        z=v[:,2]-z0
        v[:,1]=y0+y*cos(angle)-z*sin(angle)
        v[:,2]=z0+z*cos(angle)+y*sin(angle)
    v+=np.asarray(delta)
    a[:,3:]=v.reshape(-1,9)
    return a

def rosette(s,x,y,z,r):
    for k,(frac,m) in enumerate([(1,0),(.97,3),(.91,6),(.81,2),(.79,1)]):
        s.disk(m,x,y,z+.1*k,z+.1*(k+1),frac*r)
    for k in range(16):
        th=k*pi/8
        s.sphere(3,(x+r*.862*cos(th),y+r*.862*sin(th),z+.32),.021*r)
        P=None
        for t in np.linspace(0,2*pi,20):
            a=th+.155*sin(t)
            R=r*(.43+.31*cos(t))
            curr=(x+R*cos(a),y+R*sin(a),z+.48)
            if P:
                s.rod(3,P,curr,.015*r)
            P=curr
    s.disk(3,x,y,z+.5,z+.6,.21*r)
    s.disk(0,x,y,z+.6,z+.7,.16*r)
    s.sphere(12,(x,y,z+.62),.125*r)

def lid(head):
    s=Scene()
    headbase(s)
    s.box(5,-2,-2,-5.02,29,41,-4.05)
    s.box(1,-1,-1,-5.28,28,40,-4.96)
    for k in (0,.48):
        s.frame(3,-1.22+k,-1.22+k,-5.27,28.22-k,40.22-k,.13 if k==0 else .06)
    for y in (1,38):
        for x in (1,26):
            s.disk(2,x,y,-5.2,-5.45,.86)
            s.disk(4,x,y,-5.45,-5.58,.48)
        for x in range(4,24,2):
            s.sphere(2,(x,y,-5.28),.12)
    for x in (2,25):
        s.rod(8,(x,6,-5.2),(x,6,-6.8),.36)
        s.rod(8,(x,33,-5.2),(x,33,-6.8),.36)
        s.rod(2,(x,6,-6.8),(x,33,-6.8),.4)
        for y in (6,33):
            s.sphere(3,(x,y,-6.8),.5)
    badge=Scene()
    rosette(badge,13.5,19.5,5.23,8.2)
    data=badge.array()
    data[:,5::3]*=-1
    return np.vstack((s.array(),data))

def bench():
    s=Scene()
    s.box(13,-150,-100,-16,150,160,-13.9)
    for x in (-8,35):
        for y in (-1,41):
            s.disk(0,x,y,-14,-12,1.54)
            s.disk(2,x,y,-12.6,-12,1.62)
    s.box(5,-11,-3,-12.1,38,44,-4)
    s.box(0,-11.25,-3.4,-12.2,38.25,44.4,-11.4)
    s.box(1,-11,-3.18,-11,38,44,-5.5)
    s.box(2,-11.09,-3.22,-5.25,38.09,44.22,-4.94)
    s.box(6,-11,-3,-4,38,44,-3.8)
    for x in (-10,37):
        s.box(2,x-.8,-3,-4,x+.8,43.7,-1.8)
        for y in (0,9,19,29,39):
            s.bolt(x,y,-1.81,.54)
    s.box(1,-9,41.1,-4,36,43,3.45)
    s.rod(4,(-10,41,3.45),(37,41,3.45),.93)
    for x in (-9,-5,32,36):
        s.box(0,x-.75,40,-4,x+.75,43,3.45)
        s.rod(2,(x-.8,41,3.45),(x+.8,41,3.45),1.24)
    for y in (.12,39):
        s.rod(4,(-9,y,-2.93),(36,y,-2.93),.56)
    for x in (-7,34):
        s.rod(0,(x,-3.1,-8),(x,-3.62,-8),1.98)
        s.rod(3,(x,-3.62,-8),(x,-3.72,-8),1.64)
        s.rod(6,(x,-3.72,-8),(x,-3.8,-8),1.49)
        for j in range(12):
            a=j*pi/6
            s.sphere(3,(x+1.17*cos(a),-3.84,-8+1.17*sin(a)),.11)
    return s.array()

def guard():
    s=Scene()
    for a,b in ((-9.16,-2),(29,36.16)):
        s.box(0,a,-2.17,1.04,b,41,4.8)
        edge=a if a<0 else b-.5
        s.box(0,edge,-2.17,-3.8,edge+.5,41,1.04)
        s.box(1,a+.19,-1.85,4.8,b-.19,40.6,5.3)
        s.frame(2,a+.28,-1.76,5.33,b-.28,40.5,.1)
        for j in range(33):
            y=3.1+j
            s.rod(0,(a+1.4,y,5.32),(b-1.4,y,5.32),.18)
        for x in (a+.94,b-.94):
            for y in (-.7,39.5):
                s.bolt(x,y,5.3,.46)
    s.box(1,-9.2,-3.22,-1,36.2,-1.94,4.82)
    s.box(3,-9.3,-3.31,4.1,36.3,-1.94,4.46)
    s.box(0,-8.9,-3.4,.08,35.9,-3.26,3.57)
    for x in (-7.25,34.25):
        s.rod(2,(x,-3.28,1.7),(x,-3.65,1.7),1.25)
        s.rod(4,(x,-3.64,1.7),(x,-3.79,1.7),.66)
    for i in range(-17,18):
        x=13.5+i
        s.box(3,x-.05,-3.45,.5,x+.05,-3.39,2.93 if i%5==0 else 1.73)
    return s.array()

def drive(t):
    s=Scene()
    theta=2*pi*max(0.,min(CYCLES,(t-START)/PERIOD))
    d=RADIUS*cos(theta)
    h=RADIUS*sin(theta)
    x,z=13.5,-4.3
    # Enamel flywheel in a vertical plane.
    for a,b,r,m in ((-3.3,-5,2.5,0),(-5,-6.4,7.2,2),(-6.4,-6.6,6.95,3),
                    (-6.6,-6.66,6.66,6),(-6.66,-6.7,5.87,2),(-6.7,-6.78,5.70,1),
                    (-6.78,-7,1.7,3),(-7,-7.1,1.29,0)):
        s.rod(m,(x,a,z),(x,b,z),r)
    for i in range(12):
        a=theta+i*pi/6
        for r,m in ((6.24,4),(4.7,0)):
            s.sphere(m,(x+r*cos(a),-6.7,z+r*sin(a)),.26 if m==4 else .57)
        s.rod(2,(x+1.72*cos(a),-6.81,z+1.72*sin(a)),(x+3.86*cos(a),-6.81,z+3.86*sin(a)),.21)
    X=x+d
    for u in (-1.12,1.12):
        s.box(2,X+u-.29,-8.5,z-6.3,X+u+.29,-7.42,z+6.47)
        s.box(3,X+u-.17,-8.56,z-6.1,X+u+.17,-8.5,z+6.15)
    s.box(2,X-1.4,-8.55,z-6.3,X+1.4,-7.39,z-5.9)
    s.box(3,X-1.4,-8.57,z+5.9,X+1.4,-7.39,z+6.44)
    # Transfer bus to the two horizontal side rails, clearance around the wheel.
    for sign in (-1,1):
        end=X+sign*13.5
        s.box(8,min(end,X),-8.5,1.9,max(end,X),-7.36,2.52)
        s.rod(4,(end,-7.89,2.23),(end,-7.89,-1.55),.37)
        s.rod(2,(end,-7.9,-1.55),(end,-.5,-1.55),.37)
        s.sphere(3,(end,-7.91,2.24),.56)
        s.sphere(3,(end,-7.91,-1.55),.54)
    s.rod(4,(X,-6.7,z+h),(X,-8.76,z+h),.82)
    s.rod(0,(X,-8.76,z+h),(X,-8.97,z+h),1.16)
    s.rod(3,(X,-8.97,z+h),(X,-9.12,z+h),.92)
    s.rod(7,(X,-9.12,z+h),(X,-9.23,z+h),.73)
    s.sphere(4,(X,-9.22,z+h),.36)
    return s.array(),d

def carriage(log,blank=False):
    s=Scene()
    s.box(8,-.6,-.76,-2.35,27.6,39.76,-1.61)
    for i,n in enumerate(log['layout']):
        points=[] if blank else log['plates'][abs(n)-1]
        strip(s,{(x,y) if n>0 else (27-x,4-y) for x,y in points},0,i*5)
    return s.array()

def trial(t):
    s=Scene()
    s.box(5,-47,-36,-4,47,36,-2.7)
    for i,c in enumerate((-5,5)):
        dx=max(-3.7,min(3.7,(t-1-i)*5))
        h=max(0,math.sqrt(max(0,(2*R)**2-dx*dx))-C)
        s.box(1,c-4,-1,-2.72,c+4,5,-1.6)
        s.frame(3,c-3.86,-.87,-1.57,c+3.86,4.87,.084)
        s.rod(4,(c-3.78,0,-1.03),(c+3.78,0,-1.03),.24)
        s.disk(2,c+dx,0,-1.45,0,.31)
        s.sphere(4,(c+dx,0,0),R)
        s.disk(2,c,4,-1.61,3.83,.43)
        s.rod(1,(c,4,3.72),(c,2,3.72),.44)
        s.disk(0,c,2,3.35,4,.58)
        s.disk(3,c,2,3.52,3.67,.61)
        s.disk(4,c,2,C+.95+h,4.47+h,.245)
        s.disk(2,c,2,C+.76+h,C+1.24+h,.53)
        s.disk(7,c,2,4.31+h,4.55+h,.33)
        for u,v in [(0,0),(-1.64,2.6),(1.64,2.6)]+([(-2.34,1.28),(2.34,1.28)] if i else []):
            s.rod(11,(c,2,C+1+h),(c+u,v,C+1+h),.12)
            s.disk(2,c+u,v,C+h,C+1.15+h,.19)
            s.sphere(4,(c+u,v,C+h),R)
        s.bolt(c-3.5,4.34,-1.6,.23)
        s.bolt(c+3.5,4.34,-1.6,.23)
    p=ease((t-.96)/1.0)
    return s.array(),(-5+10*p,1.3,1.2),.31-.58*p,.26,95

class Shoot:
    def __init__(self,studio,log):
        self.studio=studio
        self.head=lid(log['head'])
        self.base=bench()
        self.shield=guard()
        self.car=carriage(log)
        self.blank=carriage(log,True)
        self.log=log
        self.groups=[]
        self.heights=np.zeros((40,28)) - RECESS
        for j,n in enumerate(log['layout']):
            for x,y in log['plates'][abs(n)-1]:
                if n<0:
                    x,y=27-x,4-y
                self.heights[5*j+y,x]=0
        for k,g in enumerate(log['head']):
            p=Scene()
            sprig(p,k,g,0)
            self.groups.append(p.array())
        self.full=np.vstack([self.head]+self.groups)
        self.empty=False
    def loaded(self,d):
        shifted=[]
        for group,(_,_,tips) in zip(self.groups,self.log['head']):
            lift=0.
            for x,y,q in tips:
                u=math.floor(x-d+.5)
                if 0<=u<28:
                    lift=max(lift,self.heights[y,u]+math.sqrt((2*R)**2-(u+d-x)**2)-C)
            r=group.copy()
            r[2:,5::3]-=lift
            shifted.append(r)
        return np.vstack([self.head]+shifted)

    def frame(self,f,ss=2):
        t=f/25
        if t<2.56:
            data,center,yaw,lift,scale=trial(t)
        elif t<6.8:
            u=ease((t-2.56)/.64)
            v=ease((t-3.68)/2.8)
            tilt=pi/2*(1-ease((t-4.52)/2.08))
            openlid=transform(self.full,(0,0,0),-tilt,(0,41,3.45),True)
            data=np.vstack((openlid,self.base))
            center=(13.5,41-23*v,24.95-21*v)
            yaw=.64*(1-u)+.52*v
            lift=.21*(1-u)+.65*v
            scale=14.5+1.35*u-6.12*v
        else:
            w=ease((t-6.8)/1.99)
            driver,dx=drive(t)
            lidclosed=transform(self.head if self.empty else self.loaded(dx),(0,0,0),flip=True)
            data=np.vstack((lidclosed,self.base,self.shield,driver,
                            transform(self.car if not self.empty else self.blank,(dx,0,0))))
            center=(13.5,13-16*w,.8-3.15*w)
            yaw=-.50*(1-w)
            lift=.79-.54*w
            scale=12+10*w
        img=self.studio.shot(data,1280*ss,720*ss,center,*camera(yaw,lift),scale*ss)
        return img.resize((1280,720),Image.Resampling.LANCZOS) if ss>1 else img
    def shoot(self,path):
        command=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24',
                 '-s','1280x720','-r','25','-i','pipe:0','-filter_threads','1',
                 '-map_metadata','-1','-an','-c:v','libx264','-threads','1',
                 '-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
            for f in range(300):
                proc.stdin.write(self.frame(f).tobytes())
            proc.stdin.close()
            assert proc.wait()==0

if __name__=='__main__':
    shoot=Shoot(Studio(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()))
    if len(sys.argv)>4:
        for f in map(int,sys.argv[4:]):
            shoot.frame(f).save(Path(sys.argv[3])/f'{f}.jpg',quality=91)
    else:
        shoot.shoot(sys.argv[3])
