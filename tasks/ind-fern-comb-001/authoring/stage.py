"""Geometry shared by the inspection stills and moving bench."""
import json, ctypes, os, sys
from math import pi, sin, cos, sqrt, hypot
from pathlib import Path
import numpy as np
from PIL import Image
from mechanism import R, C, RECESS, W, H, N

class Scene:
    def __init__(self):
        self.items=[]
    def sphere(self,m,a,r):
        self.items.append((0,m,r,*a,0,0,0,0,0,0))
    def rod(self,m,a,b,r):
        self.items.append((1,m,r,*a,*b,0,0,0))
    def disk(self,m,x,y,z,q,r):
        self.rod(m,(x,y,z),(x,y,q),r)
    def tri(self,m,a,b,c):
        self.items.append((2,m,0,*a,*b,*c))
    def box(self,m,x0,y0,z0,x1,y1,z1):
        pts=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
        for a,b,c,d in [(0,1,3,2),(0,1,5,4),(0,2,6,4),(7,5,4,6),(7,3,2,6),(7,3,1,5)]:
            self.tri(m,pts[a],pts[b],pts[c])
            self.tri(m,pts[a],pts[d],pts[c])
    def frame(self,m,x0,y0,z,x1,y1,t=.1):
        for x in (x0,x1):
            self.rod(m,(x,y0,z),(x,y1,z),t)
        for y in (y0,y1):
            self.rod(m,(x0,y,z),(x1,y,z),t)
    def bolt(self,x,y,z,r):
        self.disk(0,x,y,z,z+.06,r)
        self.disk(3,x,y,z+.06,z+.15,r*.86)
        self.box(0,x-r*.77,y-r*.10,z+.15,x+r*.77,y+r*.1,z+.16)
    def array(self):
        return np.ascontiguousarray(self.items,dtype='f')

class Studio:
    def __init__(self,so):
        self.paint=ctypes.CDLL(str(Path(so).resolve())).paint
        self.paint.argtypes=[ctypes.c_int]*3+[ctypes.c_void_p]*3
        self.paint.restype=None
    def shot(self,scene,w,h,center,u,v,scale):
        out=np.empty((h,w,3),np.uint8)
        cam=np.array((*center,*u,*v,scale),np.float32)
        data=np.ascontiguousarray(scene,dtype='f')
        self.paint(w,h,len(data),cam.ctypes.data,data.ctypes.data,out.ctypes.data)
        return Image.fromarray(out)

def strip(s,high,x0,y0):
    s.box(1,x0-.5,y0-.49,-1.6,x0+27.5,y0+4.49,-.80)
    s.frame(2,x0-.475,y0-.455,-.79,x0+27.475,y0+4.455,.039)
    for y in range(5):
        for x in range(28):
            z=0 if (x,y) in high else -RECESS
            u,v=x+x0,y+y0
            s.disk(2,u,v,-.79,z,.25)
            s.sphere(4,(u,v,z),R)

def album(plates):
    s=Scene()
    s.box(5,-80,-80,-4,80,80,-2)
    s.box(0,-3,-2,-2,30,50.8,-1.75)
    s.frame(3,-2.7,-1.7,-1.7,29.7,50.5)
    for i,p in enumerate(plates):
        y=(7-i)*6.4
        strip(s,set(map(tuple,p)),0,y)
        for x in (-1.5,28.5):
            s.box(8,x-.8,y-.46,-1.76,x+.8,y+4.46,-.79)
            s.bolt(x,y,-.79,.28)
            s.bolt(x,y+4,-.79,.28)
            s.disk(0,x,y+2,-.79,-.59,.56)
            s.sphere(4,(x,y+2,-RECESS if x<0 else 0),R)
    return s.array()

def headbase(s):
    s.box(0,-2,-2,-4.1,29,41,-2.5)
    s.box(6,-1.25,-1.25,-2.5,28.25,40.25,-2.39)
    s.frame(3,-1.5,-1.5,-2.42,28.5,40.5,.14)
    for j in range(8):
        y=j*5+2
        for x in (-.95,27.95):
            s.bolt(x,y,-2.46,.32)
        s.rod(1,(0,y,-2.37),(27,y,-2.37),.065)
    for y in (-.6,39.6):
        for x in range(0,28,3):
            s.bolt(x,y,-2.44,.27)

def sprig(s,k,g,h):
    x,y,tips=g
    y=39-y
    z=-(.89 if k%2==0 else 1.63)-h
    s.disk(8,x,y,-2.39,-2.1,.49)
    s.disk(4,x,y,-2.10,z,.26)
    s.disk(2,x,y,z-.16,z+.16,.44)
    s.disk(0,x,y,z+.16,z+.21,.31)
    s.disk(3,x,y,z+.21,z+.27,.225)
    s.box(0,x-.19,y-.04,z+.27,x+.19,y+.04,z+.28)
    from branch import bow
    for u,b,q in tips:
        v=39-b
        path=bow((x,y),(u,v),-q)
        for t,(aa,bb) in enumerate(zip(path,path[1:])):
            s.rod(11,(*aa,z),(*bb,z),.117)
            s.sphere(11,(*aa,z),.117)
        s.disk(2,u,v,z-.12,z+.18,.23)
        s.disk(8,u,v,z+.17,-h,.178)
        s.sphere(4,(u,v,-h),R)

def jaw(head):
    s=Scene()
    headbase(s)
    for k,g in enumerate(head):
        sprig(s,k,g,0)
    return s.array()

def catalogue(studio,log,out):
    # Both end studs are witness spheres. Ice-blue glass is avoided to keep
    # reflections of the nickel beads consistent under independent views.
    pose=album(log['plates'])
    tool=jaw(log['head'])
    for angle,name in [(-32,'west'),(32,'east')]:
        a=angle*pi/180
        pic=studio.shot(pose,1332,2192,(13.5,24.4,0),(cos(a),0,sin(a)),(0,-1,0),40)
        pic.save(out/f'{name}.jpg',quality=96,subsampling=0)
    for angle,name in [(-37,'heel'),(37,'toe'),(0,'face')]:
        a=angle*pi/180
        pic=studio.shot(tool,2280,1640,(13.5,19.5,0),(0,1,0),(cos(a),0,sin(a)),50)
        pic.save(out/f'{name}.jpg',quality=96,subsampling=0)

if __name__=='__main__':
    catalogue(Studio(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]))
