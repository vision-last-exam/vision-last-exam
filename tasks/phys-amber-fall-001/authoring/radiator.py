from pathlib import Path
import ctypes as ct
import numpy as np
from PIL import Image
import cv2
cv2.setNumThreads(1)

def pointer(x):
    assert x.flags.c_contiguous
    return ct.c_void_p(x.ctypes.data)

lib=ct.CDLL(str(Path(__file__).with_name("glass.so")))

class Scene:
    def __init__(self):
        self.buffer=[]
    def rod(self,a,b,r,c,s=.55):
        self.buffer.append((*a,*b,0,0,0,r,c,s))
    def ball(self,a,r,c,s=.6):
        self.rod(a,a,r,c,s)
    def tri(self,a,b,d,c,s=.25):
        self.buffer.append((*a,*b,*d,0,c,s))
    def quad(self,a,b,c,d,h,s=.25):
        self.tri(a,b,c,h,s)
        self.tri(a,c,d,h,s)
    def rect(self,x,y,z,w,h,c,s=.25):
        self.quad((x,y,z),(x+w,y,z),(x+w,y+h,z),(x,y+h,z),c,s)
    def line(self,pts,r,c,s=.55):
        for a,b in zip(pts,pts[1:]):
            self.rod(a,b,r,c,s)
    def frame(self,w,h,scale=1,x=0,y=0,az=0,m=2):
        lib.begin_frame(w*m,h*m,*map(ct.c_double,(m*scale,m*x,m*y,az)))
        primitives=np.ascontiguousarray(self.buffer,dtype=np.float64)
        lib.draw(len(primitives),pointer(primitives))
        pixels=np.empty((m*h,m*w,3),np.uint8)
        lib.finish_frame(pointer(pixels))
        return cv2.resize(pixels,(w,h),interpolation=cv2.INTER_AREA) if m>1 else pixels
