"""Spherical camera heads and drive witness. Authoring only."""
import ctypes as ct, sys, subprocess, hashlib, json
from functools import lru_cache
from pathlib import Path
import cv2 as cv
import numpy as np
from bench import poles, turn, rays, east, north, unit, record
cv.setNumThreads(1)

H,W=1080,1920
R=406
N=832
lens=155
mosaic=[(180,180),(180,540),(180,900),(1740,180),(1740,540),(1740,900)]

def buf(x):
    assert x.flags.c_contiguous
    return ct.c_void_p(x.ctypes.data)
lib=ct.CDLL(str(Path('carve.so').absolute()))
lib.prepare(buf(rays),buf(east),buf(north))
lib.carve.restype=None

def cameras():
    x,y,z=np.eye(3)
    return [(y,z,x),(z,x,y),(x,y,z),(-y,z,-x),(-z,x,-y),(-x,y,-z)]

def gleam(shape,c,r):
    y,x=np.indices(shape,dtype=np.float32)
    x=(x+.5-c[0])/r
    y=(y+.5-c[1])/r
    d=np.hypot(x,y)
    phi=np.arctan2(y,x)
    return x,y,d,phi

def trim(im,d,a,r,width,base):
    t=(d-r)/width
    m=abs(t)<1
    v=t[m]; angle=a[m]
    f=(.69+.21*np.cos(angle*2-.7)+.2*np.sin(angle*5)+.19*np.cos(angle-.7))
    h=np.cos(v*3+.62)**2*.28+.72*(1-v*v)
    im[m]=np.clip((f*h*1.54)[:,None]*base,0,255)

def backdrop():
    x,y,d,a=gleam((H,W),(960,540),R)
    glow=np.exp(-.45*((x+.43)**2+(y+.35)**2))
    im=np.clip([6,13,22]+glow[...,None]*[19,43,46]+np.cos(x[...,None]*55+np.sin(y[...,None]*20))*1.3,0,255).astype('uint8')
    for t in [1.222,1.214,1.15,1.104,1.024]:
        trim(im,d,a,t,.0028,[178,131,71])
    trim(im,d,a,1.19,.019,[165,107,48])
    trim(im,d,a,1.055,.021,[185,133,62])
    for c in [1,2,3]:
        v=1.258+c*.012
        q=(d>v)&(d<v+.006)&(np.sin(a*120)>0)
        im[q]=[94,96,75]
    for k in range(60):
        th=np.pi*k/30
        pt=lambda r:(int(960+r*R*np.cos(th)),int(540+r*R*np.sin(th)))
        cv.line(im,pt(1.135),pt(1.088 if k%5==0 else 1.118),(201,166,114),2 if k%5==0 else 1,cv.LINE_AA)
        if k%5==0:
            for r,c in [(13,(195,144,72)),(10,(54,41,24)),(8,(33,127,119)),(4,(53,162,142))]:
                cv.circle(im,pt(1.19),r,c,-1,cv.LINE_AA)
    return im

@lru_cache(None)
def master(i,k):
    # Two concentric witnesses driven at ratios +1 and -2. Both return to
    # identical-looking decoration at each icosahedral indexing stop.
    a=k*.4*np.pi/6
    outer=np.ascontiguousarray(turn(poles[i],a).T)
    nested=np.ascontiguousarray(turn(poles[i],-2*a).T)
    disk=base[540-N//2:540+N//2,960-N//2:960+N//2]
    buf2=cv.resize(disk,(2*N,2*N))
    lib.carve(buf(buf2),buf(outer),buf(nested),2*N,ct.c_double(2*R))
    return cv.resize(buf2,(N,N),interpolation=cv.INTER_AREA)

def panels():
    x,y,r,a=gleam((360,360),(180,180),lens)
    rim=np.zeros((360,360,3),'uint8')
    light=(.85-.25*np.cos(a-.6))
    rim[:]=np.clip((light*r)[...,None]*[12,24,30],0,255)
    for rad,w,c in [(1.085,.006,[204,169,111]),(1.046,.026,[164,113,58]),(1.004,.008,[180,138,81])]:
        trim(rim,r,a,rad,w,c)
    # Generate a direction table and per-pixel calibration for each sensor sphere.
    for cam in cameras():
        im=rim.copy()
        vy,vx=np.where(r<1.)
        n=np.stack([x[vy,vx],-y[vy,vx],np.sqrt(1-r[vy,vx]**2)],axis=1)@np.array(cam)
        j=(n@rays.T).argmax(axis=1)
        w=(n*rays[j]).sum(axis=1)
        s=(n*east[j]).sum(axis=1)
        t=(n*north[j]).sum(axis=1)
        b=np.arctan2(t,s)
        rho=np.arccos(np.clip(w,-1,1))
        light=.53+.45*np.maximum(0,n@unit(np.array([-.5,.86,.31])@np.array(cam)))
        detail=light*(.68+.32*np.sin(7*b+rho*35))
        col=(np.array([16,63,62])+detail[:,None]*[11,28,29])*light[:,None]
        band=np.abs(rho-.196)<.018
        spec=(.28+.62*np.cos((rho-.196)*79)**2+.14*np.cos(b*20))*light
        col[band]=[14,13,12]+spec[band,None]*[216,163,81]
        col[rho<.178]=[19,19,18]
        im[vy,vx]=np.clip(col,0,255)
        m=rho<.168
        local=j[m]
        angle=2*(b[m]+bias[local])
        factor=gain[local]*(1-.21*(rho[m]/.168)**2)
        g=np.stack([np.cos(angle),np.sin(angle)],axis=1)*factor[:,None]
        yield im,vy[m],vx[m],local,g,factor

def plate(measure,final=False):
    out=base.copy()
    for (cx,cy),(background,y,x,j,g,f) in zip(mosaic,heads):
        im=background.copy()
        # Sensor azimuthal analyzer mosaic, linear camera response in display codes.
        v=measure[j,0]*f if final else (measure[j]*g).sum(axis=1)
        lum=dark[j]+(f+v)/2
        im[y,x]=np.clip(lum[:,None]*[1.045,1,.852],0,255)
        out[cy-180:cy+180,cx-180:cx+180]=im
    return out

def render(root,still=False):
    global base,heads,bias,gain,dark
    raw=json.loads((root/'build.json').read_text())
    sensor=hashlib.sha256(('detector polar ice '+raw['case']).encode('ascii')).digest()
    rng=np.random.default_rng(int.from_bytes(sensor[:8],'big'))
    bias=rng.uniform(0,np.pi,60)
    gain=rng.uniform(155,212,60)
    dark=rng.uniform(11,23,60)
    base=backdrop()
    heads=list(panels())
    data=record(raw)
    measures=[np.tile(q,(60,1)) for q in [[1,0],[0,1],[-1,0]]*4][:11]
    measures+=list(data[:,:,0:2]-data[:,:,2:4])
    measures[-1]=data[-1,:,0:2]-data[-1,:,1::-1]
    if not still:
        for i in sorted(set(raw['pulses'])):
            for k in range(1,6): master(i,k)
        master(0,0)
        dwells=[plate(q,t==39) for t,q in enumerate(measures)]
        sink=subprocess.Popen(['ffmpeg','-loglevel','error','-threads','1','-filter_threads','1',
              '-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','16','-i','-',
              '-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','25',
              '-pix_fmt','yuv420p','-map_metadata','-1','-movflags','+faststart',str(root/'dome.mp4')],stdin=subprocess.PIPE)
    image=plate(np.zeros((60,2)))
    def draw(i,k):
        image[540-N//2:540+N//2,960-N//2:960+N//2]=master(i,k)
        if not still: sink.stdin.write(image.tobytes())
    if still:
        image=plate(measures[13])
        draw(0,2)
        cv.imwrite(str(root/'sample.jpg'),image[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,96])
        return
    for b,i in enumerate(raw['pulses']):
        for k in range(6):
            draw(i if k else 0,k)
        image=dwells[b]
        for _ in range(2): draw(0,0)
    sink.stdin.close()
    assert sink.wait()==0

if __name__=='__main__': render(Path(sys.argv[1]),'still' in sys.argv)
