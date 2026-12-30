"""Telecentric scanline rendering of a faceted rigid rotor and assembly trays."""
import sys,json,math,subprocess
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from inventory import draw
cv2.setNumThreads(1)
rng=np.random.default_rng(31033)
W,H=1920,1080
D=math.pi/18
def u8(a):
    return np.clip(a,0,255).astype(np.uint8)
def ink(code,name,w):
    a=draw(code,name,228)
    a.thumbnail((w,w),Image.Resampling.LANCZOS)
    blank=Image.new('L',(w,w))
    blank.paste(a,((w-a.width)//2,(w-a.height)//2))
    return np.asarray(blank)
def shade(c,g):
    return np.asarray(c)*g[...,None]
def mix(a,b,t):
    t=t[...,None]
    return a*(1-t)+b*t
def ramp(d):
    return np.clip(.5+d,0,1)
def rounded(u,v,w,h,r):
    a,b=abs(u)-w+r,abs(v)-h+r
    return r-np.hypot(np.maximum(0,a),np.maximum(0,b))-np.minimum(np.maximum(a,b),0)
def wood(shape):
    y,x=np.indices(shape,dtype=np.float32)
    ax=x+.015*y+np.sin(y/32+.03*x)*2
    return .94+.038*np.sin(ax*.6)+.041*np.sin(ax*.19)+.04*np.sin(ax*.085)+.02*np.sin(2.3*ax)+rng.normal(0,.019,shape)
def steel(r):
    return .49+.15*np.sin(r*5)+.42*np.exp(-((r+.24)/.23)**2)+.3*np.exp(-((r-.8)/.12)**2)
def traybase():
    y,x=np.indices((160,256),dtype=np.float32)
    x-=127.5;y-=79.5
    q=rounded(x,y,124,76,8)
    g=wood(q.shape)
    a=shade([111,59,31],g*.92)
    a=mix(a,shade([43,30,24],g),ramp(q))
    a=mix(a,shade([52,84,83],.78*g+.19-.44*np.exp(-abs(q)/10)),ramp(q-4))
    # Rag paper label at left, assembly pin nest at right
    s=rounded(x+56,y,60,62,3)
    a=mix(a,a*.36,ramp(rounded(x+53,y-3,61,63,3)))
    a=mix(a,shade([235,213,165],1+.012*np.sin(x*.35)-.016*np.cos(y*.4)+.11*(g-1)),ramp(s))
    a=mix(a,np.array([163,82,54]),ramp(1-abs(s-5)))
    a=mix(a,np.array([167,108,70]),ramp(.6-abs(s-9)))
    u=x-65
    a=mix(a,a*.4,ramp(rounded(u,y-6,54,52,10)))
    a=mix(a,shade([22,33,34],g),ramp(rounded(u,y,54,52,10)))
    a=mix(a,shade([154,158,151],steel(y/16)),ramp(rounded(u,y,48,16,2)))
    for k in [-1,1]:
        d=rounded(u-45*k,y,5,31,2)
        a=mix(a,shade([161,160,149],steel(y/31)+.2*(d<1.5)),ramp(d))
    return a
def bench(entries,path):
    # 16 slots in each row, 18 rows per board
    base=traybase()
    y,x=np.indices((160,256),dtype=np.float32)
    x-=192.5;y-=79.5
    for n in range(len(entries)//288):
        board=np.zeros((160*18,256*16,3),np.uint8)
        for j,e in enumerate(entries[288*n:288*(n+1)]):
            a=base.copy()
            m=e['rings']
            for k in range(m):
                v=x-(k-(m-1)/2)*13
                d=rounded(v,y,6,36,2.4)
                c=steel(y/36)+.11-.25*(v>4)+.29*(v<-4)
                a=mix(a,shade([242,176,78],c),ramp(d))
            area=np.s_[32:128,24:120]
            a[area]=mix(a[area],np.array([37,28,27]),ink(e['brush'],'Zhi',96)/255)
            y0=(j//16)*160;x0=(j%16)*256
            board[y0:y0+160,x0:x0+256]=u8(a)
        Image.fromarray(board).save(path/f'bench{n+1}.jpg',quality=89,subsampling=2)
def rotor(data):
    # 2 samples/pixel on the type surface. Each insert has a stepped rim and cut ivory inlay.
    n=160
    y,x=np.indices((n,n),dtype=np.float32); x-=79.5;y-=79.5
    d=rounded(x,y,76,76,9)
    g=wood(x.shape)
    plate=shade([20,19,19],g)
    plate=mix(plate,shade([113,65,36],g*.74+.29*(y<0)),ramp(d))
    plate=mix(plate,shade([219,154,75],g*.91+.11),ramp(d-4))
    plate=mix(plate,shade([22,64,64],g+.09),ramp(d-6))
    plate=mix(plate,shade([23,58,58],g+.08),ramp(d-9))
    for i in [-1,1]:
        for j in [-1,1]:
            u=x-64*i;v=y-64*j
            plate=mix(plate,shade([231,175,101],.85-.06*v),ramp(3.3-np.hypot(u,v)))
    surf=np.tile(u8(plate),(36,16,1))
    for e in data['entries']:
        i=e['pocket']*n;j=int((e['x']-90)//20)*n
        a=surf[i:i+n,j:j+n]
        t=ink(e['old'],'qiji',126).astype('f')/255
        a[19:145,17:143]=mix(a[19:145,17:143],np.array([3,13,16]),t*.93)
        a[17:143,17:143]=mix(a[17:143,17:143],np.array([255,227,179]),t)
    return surf
def flanges(offset):
    y,x=np.indices((168,192),dtype=np.float32)
    x-=95.5;y-=83.5
    q=np.hypot(x,y)
    h=1-.16*(abs(y)>80)+.11*(y<-79)+.04*np.sin(x*2.7)
    a=shade([220,161,89],h)
    for r in [63,76,88]:
        a=mix(a,shade([87,42,20],h),ramp(2-abs(abs(x)-r)))
        a=mix(a,shade([246,214,165],h),ramp(.9-abs(abs(x)-r-3)))
    a=mix(a,shade([66,55,50],1+.51*y/58),ramp(59-q))
    a=mix(a,shade([218,164,96],1+.36*y/56),ramp(54-q))
    a=mix(a,np.array([17,22,23]),ramp(51-q))
    a=mix(a,shade([49,50,48],1+.28*y/44),ramp(43-q))
    a=mix(a,np.array([21,26,26]),ramp(39-q))
    b=a.copy()
    # Fired vermilion enamel surrounds the datum. No change in component mass.
    b=mix(b,np.array([237,49,29]),ramp(11-abs(q-63)))
    return np.vstack([u8(b if i==offset else a) for i in range(36)])
def stand():
    y,x=np.indices((H,W),dtype=np.float32);x-=W/2-.5;y-=H/2-.5
    u=abs(x)
    a=shade([40,40,36],wood(x.shape)*(.9+.2*np.cos(x/500)))
    for v in [-478,478]:
        z=(y-v)/12
        a=mix(a,shade([129,131,121],steel(z)),ramp(12-abs(y-v)))
    for w,r,c in [(961,126,[150,150,145]),(960,212,[32,95,88]),(916,198,[199,146,72]),(910,182,[37,76,73]),(899,117,[193,193,179]),(876,149,[126,83,56]),(866,322,[157,98,58]),(853,345,[201,141,77]),(840,91,[209,177,135]),(800,448,[128,71,38]),(782,456,[163,92,48]),(770,444,[39,86,78]),(738,454,[193,142,71]),(722,442,[50,40,33]),(666,450,[214,146,75])]:
        v=y/r;g=steel(v)+.20
        g=g*(1-.4*np.exp(-abs(u-w)/5))+.2*(u>w-3)
        if r==212:g=.94-.42*np.abs(v)+.07*np.sin(y*.073)
        a=mix(a,shade(c,g),ramp(r-abs(y))*ramp(w-u))
    return u8(a)
def project(pic,apo,turn):
    # At fixed y each plane has hit depth (apo-y*sin(theta))/cos(theta).
    # The convex front-envelope minimum is the visible facet.
    y=np.arange(H,dtype='f')-H/2+.5
    t=(np.arange(36,dtype='f')-turn)*D
    c=np.cos(t);s=np.sin(t)
    depth=np.where(c[:,None]>1e-5,(apo-y*s[:,None])/np.maximum(1e-5,c[:,None]),1e6)
    k=depth.argmin(0)
    v=(y-apo*s[k])/np.maximum(1e-5,c[k])
    half=apo*math.tan(D/2)
    inside=abs(v)<=half
    h=pic.shape[0]//36
    row=np.clip((v/(2*half)+.5)*h,.5,h-.5)+h*k-.5
    col=np.arange(pic.shape[1]//2,dtype='f')*2+.5
    uv=np.broadcast_to(row[:,None],(H,len(col))).astype('f')
    src=cv2.remap(pic,np.broadcast_to(col,uv.shape),uv,cv2.INTER_LINEAR)
    # diffuse key above and broad specular kick
    intensity=.41+.57*np.maximum(0,.96*c[k]-.28*s[k])+.105*np.exp(-((s[k]+.4)/.24)**2)
    return inside,u8(src*intensity[:,None,None].astype('f'))
def movie(data,path,crf,frames):
    back=stand()
    surfaces=[(rotor(data),40/math.tan(D/2),320),(flanges(0),480,192),(flanges(data['right_zero']),480,1632)]
    pipe=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','12','-i','-','-map_metadata','-1','-an','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-threads','1','-crf',str(crf),str(path/'inspection.mp4')],stdin=subprocess.PIPE)
    for n in range(frames):
        a=back.copy()
        for surf,ap,x in surfaces:
            l,im=project(surf,ap,n/4+data['front'])
            a[l,x:x+im.shape[1]]=im[l]
        pipe.stdin.write(a.tobytes())
    pipe.stdin.close()
    assert not pipe.wait()
if __name__=='__main__':
    path=Path(sys.argv[1]);data=json.loads((path/'ledger.json').read_text())
    crf=int(sys.argv[2]);frames=int(sys.argv[3])
    bench(data['entries'],path)
    pairs=sorted(e['old']+e['brush'] for e in data['entries'])
    (path/'repertoire.txt').write_text('\n'.join(' '.join(pairs[i:i+12]) for i in range(0,len(pairs),12))+'\n')
    movie(data,path,crf,frames)
