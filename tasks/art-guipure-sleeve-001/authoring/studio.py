"""Helical sleeve-mount inspection, guipure relief, inlaid centre channels."""
from pathlib import Path
import numpy as np
import cv2, json, math, ctypes, subprocess, sys, random
cv2.setNumThreads(1)
C=ctypes.CDLL(str(Path("wheel.so").absolute())).drum
C.argtypes=(ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_double)
C.restype=None
red=0xdd6849
silk=0xffe1b2
gold=0xe09948
garnet=0xab423a
pale=0xd5ad79
teal=0x3aa99e
mint=0x8de3bf
def turn(x,y,k):
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]
def circle(x,y,r,n=25):
    return [(x+r*math.cos(t*math.tau/n),y+r*math.sin(t*math.tau/n)) for t in range(n+1)]
def arc(x,y,rx,ry,a,b,n=15):
    t=np.linspace(a,b,n)
    return list(zip(x+rx*np.cos(t), y+ry*np.sin(t)))
def leaf(x,y,rx,ry,a=0,n=32):
    t=np.linspace(0,math.tau,n)
    dx=rx*np.sin(t)*(.89+.21*np.cos(t))
    dy=ry*np.cos(t)
    return list(zip(x+dx*np.cos(a)-dy*np.sin(a),y+dx*np.sin(a)+dy*np.cos(a)))
def motif(panel,m,rng):
    curves=[]
    arm=0
    def tube(shape,z,r,color,mat=0):
        path=[]
        for q in shape:
            x,y=turn(*q[:2],arm)
            path.append((648*m+x,y,z if len(q)<3 else q[2]))
        d=rng.uniform(0,4)
        for a,b in zip(path,path[1:]):
            curves.append([*a,*b,r,color,mat,d,0])
            d+=math.dist(a,b)
    def dot(x,y,z,r,col):
        tube([(x-.03,y),(x+.03,y)],z,r,col,1)
    # Two brocaded tubular passages in the central square. Outboard
    # segments are below the lace, with their mouths at the side centres.
    c=panel['center']
    q,r=[v for v in range(1,4) if v!=c]
    for index,(i,j) in enumerate([(0,c),(q,r)]):
        arm=i
        z=6+11*index
        if (j-i)%4==2:
            path=[(0,y) for y in range(-96,97,4)]
        else:
            sign=1 if (j-i)%4==1 else -1
            path=[(sign*x,y) for x,y in arc(96,-96,96,96,math.pi,math.pi*.5,44)]
        tube(path,z-3,14,0x135553)
        tube(path,z,11.8,teal)
        tube(path,z+3,6,mint)
        tube(path,z+4,2.9,teal)
    for arm in range(4):
        tube([(0,-96),(0,-113)],5,12,teal)
        tube([(-13,-108),(13,-108)],12,4,gold,1)
        tube([(-12,-103),(12,-103)],11,2,silk)
        tube([(-9,-310),(-9,-289),(9,-289),(9,-310)],3,2.8,teal)
        tube([(-11,-307),(11,-307)],7,3.5,gold,1)
        # Ground ornament and diagonal spokes carrying the hem mount.
        tube([(74,-74),(298,-298)],4,1.9,pale,1)
        tube([(-296,-302),(296,-302)],3,2,gold,1)
        for x in (69,136,190,246,288):
            for sign in [1,-1]:
                tube(leaf(x+sign*9,-x+sign*9,9 if x>90 else 7,24,.785),6,2.5,gold,1)
            dot(x,-x,9,5,silk)
        for a in range(9):
            ang=math.tau*a/9
            tube(leaf(285-13*math.sin(ang),-285+13*math.cos(ang),5,12,ang),10,2.7,red,2)
        dot(285,-285,14,9,gold)
        dot(285,-285,18,5,silk)
        tube(circle(79,-79,16),10,3,garnet,1)
        tube(circle(79,-79,11),12,3,red,1)
        dot(79,-79,17,7,silk)
        side=panel['sides'][arm]
        if side is None:
            for x in range(-220,221,44):
                for y in range(160,286,60):
                    tube(leaf(x*y/285,-y+17,y/285*16,26,.0034*x),4,3,gold,1)
                    dot(x*y/285,-y+17,7,5,red)
            for y in [135,195,255]:
                tube([(-y*.82,-y),(y*.82,-y)],8,2.7,pale)
            continue
        # Finer couching mesh under the cut rings. Radial branches,
        # crossed stems, lozenge and picot ornament in the same cotton.
        for j0 in range(-4,5):
            sx=j0*51
            a0=rng.uniform(0,6.28)
            def ray(u,t):
                return ((sx+u)*(1-.46*t/164)+5*math.sin(a0+t*.05), -288+t)
            for s1 in [1,-1]:
                tube([ray(s1*26*math.sin(t*(math.pi/55)),t)
                      for t in range(0,166,3)],2,1.22,silk)
            for k0 in [26,83,138]:
                tube([ray(*p) for p in leaf(0,k0,14,21,0,22)],2.3,1.4,silk)
                tube([ray(*p) for p in leaf(0,k0,7,10,0,16)],2.8,1.0,gold,1)
                for s1 in [1,-1]:
                    tube([ray(*p) for p in circle(s1*20,k0,5,12)],2.1,0.9,pale,1)
        for t0 in [0,55,110,165]:
            tube([(u*(1-.46*t0/164),-288+t0+4*math.sin(u*.12)) for u in range(-230,232,3)],2,1.26,silk)
        # Arch order respects containment. No intersections besides interleavings.
        pairs=sorted([sorted(p) for p in side])
        tmp=pairs[:]
        order=[]
        while tmp:
            p=rng.choice([a for a in tmp if not any(a[0]<b[0]<b[1]<a[1] for b in tmp)])
            order.append(p)
            tmp.remove(p)
        loc=[(k-5.5)*42+rng.uniform(-2.5,2.5) for k in range(12)]
        phi,theta,alpha=[rng.uniform(0,math.tau) for _ in range(3)]
        layers=rng.sample(range(6),6)
        for ki,((i,j),layer) in enumerate(zip(order,layers)):
            H=31+22.5*ki+rng.uniform(-2,2)
            L,U=loc[i],loc[j]
            rad=min((U-L)*.49,rng.uniform(13,19))
            parts=[[(L,t) for t in np.linspace(0,H-rad,round(H/4))],
                   arc(L+rad,H-rad,rad,rad,math.pi,math.pi*.5,9),
                   [(x,H) for x in np.linspace(L+rad,U-rad,max(2,round((U-L)/4)))],
                   arc(U-rad,H-rad,rad,rad,math.pi*.5,0,9),
                   [(U,t) for t in np.linspace(H-rad,0,round(H/4))]]
            # Blocked off the pins with a smooth transverse/bias distortion.
            xy=np.array(sum(parts,[]))
            x,h=xy.T
            w=h/155
            y=h+np.sin(x*.032+phi)*np.sin(np.pi*w)*7+np.sin(.018*x+theta)*5*w
            u=x*(1-.525*y/155-.052*np.sin(np.pi*y/155))+np.sin(.058*h+alpha)*np.sin(w*np.pi)*4
            v=-284+y
            z=6+layer*3.15*np.minimum(1,h/24)
            tube(list(zip(u,v,z)),0,3.85,silk)
        for x in loc:
            tube([(x,-297),(x,-284)],6,3.8,pale,1)
            tube([(x-4.5,-286),(x+4.5,-286)],10,2.8,gold,1)
            dot(x,-292,11,3.7,silk)
    return np.array(curves,'d')
def render(folder,lim=96,steps=4,crf=22):
    base=Path(folder)
    job=json.loads((base/'fabric.json').read_text())
    rng=random.Random(job['seed']+9000)
    panels=[motif(p,i,rng) for i,p in enumerate(job['units'][:lim])]
    img=np.zeros((720,1280,3),np.uint8)
    (base/'crops').mkdir(exist_ok=True)
    if steps:
        args=['ffmpeg','-loglevel','error','-y','-threads','1','-filter_threads','1','-f','rawvideo','-s','1280x720','-r',str(steps*2),'-pix_fmt','rgb24','-i','-', '-c:v','libx264','-preset','medium','-threads','1','-crf',str(crf),'-pix_fmt','yuv420p','-map_metadata','-1','-an',str(base/'drum.mp4')]
        pipe=subprocess.Popen(args,stdin=subprocess.PIPE)
    for i in range(lim):
        pieces=np.concatenate(panels[max(0,i-1):i+3])
        for k in range(max(1,steps)):
            C(img.ctypes.data,len(pieces),pieces.ctypes.data,648*(i+k/max(1,steps)))
            if steps:
                pipe.stdin.write(img.tobytes())
            if k==0:
                cv2.imwrite(str(base/'crops'/f'{i:02}.png'),img[:,280:1000,::-1])
    if steps:
        pipe.stdin.close()
        assert pipe.wait()==0
if __name__=='__main__':
    render(sys.argv[1],*map(int,sys.argv[2:]))
