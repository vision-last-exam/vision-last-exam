"""Film the workshop study and the rotating sectors. CPU, RGB, no audio."""
import ctypes as ct,sys,os,math,subprocess,json,random
from pathlib import Path
import numpy as np
import cv2
from PIL import Image,ImageDraw
from paint import paint
from study import study
cv2.setNumThreads(1)
W,H=1920,1280
PI=math.pi

def ground(h,w):
    y,x=np.indices((h,w),dtype=np.float32)
    x=x/w-.49
    y=y/h-.51
    light=np.exp(-2.1*x*x-2.9*y*y)
    light*=.8-.66*y
    return (light[:,:,None]*[35,66,72]+[4,8,21]).astype('uint8')

def medallions():
    # Underglaze key fret, quatrefoils and central dot flowers on the reverse.
    im=Image.new('RGB',(640,640),'#e1ebda')
    d=ImageDraw.Draw(im)
    for i in range(4):
        for j in range(4):
            c=i*640/3;y=j*640/3
            for r,col in [(62,'#406789'),(56,'#a8c0bd'),(49,'#345675')]:
                d.ellipse([c-r,y-r,c+r,y+r],col)
            for k in range(8):
                p=[]
                for a in np.linspace(0,PI*2,18):
                    b=k*PI/4
                    x1=23+23*math.cos(a)
                    y1=8*math.sin(a)
                    p.append((c+x1*math.cos(b)-y1*math.sin(b),y+x1*math.sin(b)+y1*math.cos(b)))
                d.polygon(p,'#eee3b5','#729eae',2)
            for r,col in [(13,'#22476c'),(10,'#ba7850'),(6,'#ecd595')]:
                d.ellipse([c-r,y-r,c+r,y+r],col)
    return cv2.resize(np.asarray(im),(320,320),interpolation=cv2.INTER_AREA)

def angles(j,stops):
    # Index four looks directly at the painting. Sweep in azimuth,
    # then rock the reverse toward opposite corners and settle.
    if j<24:
        return 9*(j-4), 9*math.sin((j-4)*PI/20)
    a=math.sin((j-24)*PI/6)
    return 180+stops[0]*a, stops[1]*a

def painted(d,i):
    raw=paint(d['subjects'][i],(d['seed']*300+i)*17)
    tex=cv2.resize(raw,(320,320),interpolation=cv2.INTER_AREA)
    tex[:,:,3]=cv2.GaussianBlur(tex[:,:,3],(13,13),2.7)
    bars=np.array([sum(1<<j for j,s in enumerate('UDLR') if s in p) for p in d['parts'][i]],'uint8')
    g=random.Random(d["seed"]*9203+d["tray"].index(i))
    return (tex,bars,(g.uniform(25,43),g.uniform(23,37)))

def prepare():
    lib=ct.CDLL(str(Path('render.so').resolve()))
    f=lib.render
    f.argtypes=[ct.c_float,ct.c_float]+[ct.c_void_p]*4
    f.restype=None
    pattern=medallions()
    bg=ground(320,320)
    y,x=np.indices((320,320),np.float32)
    bg=(bg*(1-.40*np.exp(-((x-166)/106)**2-((y-292)/9)**2))[:,:,None]).astype('uint8')
    def exposed(pair,j):
        surface,channels,stops=pair
        dest=bg.copy()
        a,b=angles(j,stops)
        f(a*PI/180,b*PI/180,surface.ctypes.data,pattern.ctypes.data,channels.ctypes.data,dest.ctypes.data)
        return dest
    return exposed

def trays(d):
    expose=prepare()
    for k in range(8):
        items=[painted(d,i) for i in d['tray'][k*24:k*24+24]]
        frame=np.empty((H,W,3),'uint8')
        for j in range(37):
            for i,item in enumerate(items):
                y,x=divmod(i,6)
                frame[320*y:320*y+320,320*x:320*x+320]=expose(item,j)
            yield frame

def collar():
    # One repousse lotus unit of the gilt foot.
    im=Image.new('RGB',(400,180),'#324443')
    d=ImageDraw.Draw(im)
    def petal(x,a,f,col):
        p=[]
        for u in np.linspace(0,2*PI,120):
            y=math.cos(u)*f
            p.append((x+.32*f*math.sin(u)*(.76+.24*math.cos(u))+y*a,y+88))
        d.polygon(p,col,'#f6d480',3)
        d.line([(x+a*f,87+f),(x-a*f,88-f)],'#d09848',3)
    for x in (0,100,200,300,400):
        for a in [-.65,.65]: petal(x,-a,44,'#645032')
        petal(x,0,69,'#a64e28' if x==200 else '#356164')
        for y in [12,164]:
            d.ellipse([x-7,y-7,x+7,y+7],'#f7db9a')
    for off in (1,176):
        d.line([(0,off),(399,off)],'#f0c680',4)
    return np.asarray(im)

def archive(d):
    bg=ground(H,W)
    for y in range(H):
        if y>1235:
            bg[y]=np.clip(np.array([47,33,30])+(y-1236)*.24,0,255)
    # One physical span projects to 130 pixels on axis.
    r=130*24/(2*PI)
    strip=np.empty((8*184,24*184,3),'uint8')
    for i,c in enumerate(d['subjects']):
        y,x=divmod(i,24)
        art=study(c,(d['seed']*300+i)*73)
        strip[y*184:y*184+184,x*184:x*184+184]=cv2.resize(art,(184,184),interpolation=cv2.INTER_AREA)
    # Turned bronze and lacquer profile. Separate lid, shoulder, foot and collar.
    curve=[(0,0),(8,20),(14,44),(22,46),(25,39),(28,28),(32,50),(39,62),
           (42,170),(47,280),(56,420),(61,478),(65,496),(70,502),(76,502),
           (78,498),(79,501),(107,501),(109,502),(115,506),(119,501),(120,r),
           (1159,r),(1160,503),(1164,509),(1170,506),(1173,504),(1209,504),
           (1212,510),(1217,508),(1220,495),(1226,498),(1232,503),(1236,503)]
    yy=np.arange(1236)
    radii=np.interp(yy,*zip(*curve))
    x=np.arange(-512,512,dtype=np.float32)+.5
    nx=np.clip(x[None,:]/np.maximum(.01,radii[:,None]),-1,1)
    phi=np.arcsin(nx)
    nz=np.sqrt(1-nx*nx)
    ny=-np.gradient(radii)[:,None]
    norm=np.sqrt(ny*ny+1)
    diffuse=.56+.51*np.maximum(0,(-.51*nx-.49*ny+.705*nz)/norm)+.19*np.maximum(0,(.92*nx+.24*ny+.28*nz)/norm)
    spec=77*np.maximum(0,(-.538*nx-.04*ny+.841*nz)/norm)**64+53*np.maximum(0,(.72*nx+.69*nz)/norm)**85
    albedo=np.full((1236,1024,3),[211,152,71],'uint8')
    for a,b in [(10,22),(45,62),(69,74),(111,114),(1164,1168),(1219,1229)]:
        albedo[a:b]=[89,35,29]
    mask=(np.abs(x)[None,:]<=radii[:,None])
    # The datum is an actual cloisonne lozenge at the meridian.
    med=collar()
    body=(phi[120:1160]*strip.shape[1]/(2*PI)).astype('float32')
    bmap=np.broadcast_to(((np.arange(1040,dtype=np.float32)+.5)*184/130-.5)[:,None],body.shape).copy()
    band=diffuse.astype('float32')[:,:,None]
    gloss=spec.astype('float32')[:,:,None]
    for j in range(96):
        start=j/96.
        albedo[120:1160]=cv2.remap(strip,body+start*strip.shape[1]-.5,bmap,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        for a,b in [(79,107),(1173,1209)]:
            u=((phi[a:b]/(2*PI)+start)*24)%24
            v=np.broadcast_to((np.arange(b-a)[:,None]+.5)/(b-a),u.shape)
            block=cv2.remap(med,((u%1)*400).astype('float32'),(v*180).astype('float32'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
            loz=np.abs((u+12)%24-12)*3.7+np.abs(v-.5)*1.82
            block[loz<1]=[255,221,150]
            block[loz<.80]=[27,32,41]
            block[loz<.57]=[59,222,208]
            albedo[a:b]=block
        frame=bg.copy()
        lit=np.clip(albedo*band+gloss,0,255).astype('uint8')
        np.copyto(frame[8:1244,448:1472],lit,where=mask[:,:,None])
        yield frame

def handling(d):
    lib=ct.CDLL(str(Path('render.so').resolve()))
    f=lib.bench
    f.argtypes=[ct.c_float]*3+[ct.c_void_p]*4
    f.restype=None
    pattern=medallions()
    mock=dict(seed=181,subjects=[i*7%24 for i in range(34)],parts=[[""]*9]*34,tray=list(range(34)))
    design=np.stack([painted(mock,i)[0] for i in range(34)])
    # A separate demonstration cartridge, open on the near side.
    # Only the middle group of alcoves has deep connecting cuts.
    rail=np.zeros((34,9),'uint8')
    def mark(x,y,k):
        i=x+25
        rail[i//3+17*(y//3),y%3*3+i%3]|=k
    turns=[-3,2,-2,-1,3,-2,1]
    for j,(a,b) in enumerate(zip(turns,turns[1:])):
        mark(a,j,1)
        mark(b,j,2)
        for x in range(min(a,b),max(a,b)):
            mark(x,j,8)
            mark(x+1,j,4)
    poses=[(-3,-4.4),(-3,-2.5)]
    for i,x in enumerate(turns[1:]):
        poses.append((x,i-2.5))
        if i<5:poses.append((x,i-1.5))
    poses.append((turns[-1],4.4))
    bg=ground(H,W)
    for j in range(92):
        t=(len(poses)-1)*j/92
        n=int(t)
        a=.5-.5*math.cos(PI*(t-n))
        x,y=(1-a)*np.array(poses[n])+a*np.array(poses[n+1])
        frame=bg.copy()
        f(.37+.29*math.cos(PI*j/92),PI*x/36,y/3,design.ctypes.data,pattern.ctypes.data,
          rail.ctypes.data,frame.ctypes.data)
        yield frame


def encode(d,path,quality,kind):
    ff=['ffmpeg','-loglevel','error','-y','-threads','1','-filter_threads','1','-f','rawvideo',
        '-pix_fmt','rgb24','-s','1920x1280','-r','18','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p',
        '-threads','1','-preset','fast','-crf',quality,'-map_metadata','-1','-movflags','+faststart',path]
    with subprocess.Popen(ff,stdin=subprocess.PIPE) as p:
        for sequence in [archive,trays,handling]:
            if kind and sequence.__name__!=kind:continue
            for i,frame in enumerate(sequence(d)):
                if i%24==0:print(sequence.__name__,i,flush=True)
                p.stdin.write(frame.data)
        p.stdin.close()
        if p.wait(): raise RuntimeError('encoding failed')

if __name__=='__main__':
    encode(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2],sys.argv[3],sys.argv[4] if len(sys.argv)>4 else None)
