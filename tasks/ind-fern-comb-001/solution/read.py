"""Measure twin heights and infer upper lever connectivity from optical views."""
from pathlib import Path
import numpy as np
from scipy.ndimage import minimum_filter
from PIL import Image

def picture(root,n):
    return np.asarray(Image.open(root/(n+'.jpg')).convert('RGB'),dtype=np.int16)

def relief(root,jitter=(0,0)):
    # Compare each crown against an isolated reference in both orthographic views.
    errors=[]
    for angle,name in [(-32,'west'),(32,'east')]:
        a=np.radians(angle)
        im=picture(root,name)
        y=1096+40*(6.4*(np.arange(8)[:,None,None]-3.5)+2-np.arange(5)[None,:,None])+jitter[1]
        x=666+40*(np.arange(28)[None,None,:]-13.5)*np.cos(a)+jitter[0]
        ref_x=666+40*15*np.cos(a)
        ref_y=1096-40*6.4*3.5
        v,u=np.mgrid[-13:14,-10:11]
        keep=(u*u+v*v<178)
        def read(p,q):
            return im[np.floor(np.asarray(q)[...,None]+v[keep]).astype(int),
                      np.floor(np.asarray(p)[...,None]+u[keep]).astype(int)].astype('f')
        ref=read(ref_x,ref_y)
        errors.append(np.stack([np.mean(abs(read(x+40*h*np.sin(a),y)-ref),(-2,-1))
                                for h in (-.42,0)]))
    e=np.mean(errors,axis=0)
    print('height losses, worst selected vs best rival',e.min(0).max(),e.max(0).min(),
          'min difference',abs(e[0]-e[1]).min())
    return e[1]<e[0]

def teeth(im,shift):
    # Hinge is on the left of the inspection plate. x increases down.
    x,y=np.indices((28,40))
    ey=(820+(x-13.5)*50+shift[1]).astype(int)
    ex=(1140+(19.5-y)*50+shift[0]).astype(int)
    grey=(im.min(-1)>90)&(abs(im[:,:,0]-im[:,:,2])<45)
    mass=sum(grey[ey+i,ex+j].astype(float) for i in range(-10,11,3) for j in range(-10,11,3))/49
    print('isolated steel',mass[mass>.5].min(),mass[mass<=.5].max())
    return np.argwhere(mass>.5)

def screws(root,direct,shift,see_depth):
    # Scan half-pitch sites on every seam for the brass surround of a
    # central slotted screw. The annulus is measured on the frontal photo.
    yy,xx=np.mgrid[-21:22,-21:22]
    r=np.hypot(xx+.5,yy+.5)
    def ring(im,x,y):
        patch=im[int(y)+yy,int(x)+xx]
        amber=patch[:,:,0]-patch[:,:,2]>47
        return amber[(r>16)&(r<21)].mean(),amber[(r>12)&(r<14)].mean()
    centers=[]
    for v in np.arange(4.5,35,5):
        for u in np.arange(.5,27):
            bright,dark=ring(direct,1140+50*(19.5-v)+shift[0],820+50*(u-13.5)+shift[1])
            if bright>.80 and dark<.32:
                centers.append((u,v))
    hubs=np.asarray(centers)
    assert len(hubs)==42
    # Each seam alternates depths. Compare both possible phases separately.
    index=np.arange(len(hubs))%2
    if see_depth:
        scores=np.zeros((7,2))
        for name,sgn in [('heel',-1),('toe',1)]:
            im=picture(root,name)
            a=np.radians(37*sgn)
            for i,(x,y) in enumerate(hubs):
                for flip in (0,1):
                    z=[-.89,-1.63][index[i]^flip]+.23
                    px=1140+50*(19.5-y)+shift[0]
                    py=820+50*((x-13.5)*np.cos(a)+z*np.sin(a))+shift[1]
                    bright,dark=ring(im,px,py)
                    scores[i//6,flip]+=bright-dark
        print('weakest seam ring contrast',np.min(abs(scores[:,0]-scores[:,1]))/12)
        index^=np.repeat(scores.argmax(axis=1),6)
    return hubs,np.where(index==0,-.89,-1.63)

def stems(root,shift=(0,0),angles=(0,-37,37)):
    direct=picture(root,'face')
    tips=teeth(direct,shift)
    # Locate the apertures in the frontal view, then trace shallow parabolic bows
    # of unknown curvature. Copper casts a continuous trace except at occluders.
    hubs,layer=screws(root,direct,shift,len(angles)>1)
    ti,hi=np.nonzero((np.linalg.norm(tips[:,None]-hubs,axis=2)<6.4)&
                     (np.linalg.norm(tips[:,None]-hubs,axis=2)>1.36))
    vec=tips[ti]-hubs[hi]
    dist=np.linalg.norm(vec,axis=1)
    para=np.array([-1.03,-.73,-.38,.38,.73,1.03])
    t=np.linspace(.025,.975,101)
    off=para[:,None]*4*t*(1-t)
    x=hubs[hi,0,None,None]+vec[:,0,None,None]*t+off*(vec[:,1]/dist)[:,None,None]
    y=hubs[hi,1,None,None]+vec[:,1,None,None]*t-off*(vec[:,0]/dist)[:,None,None]
    score=np.zeros(x.shape[:2])
    for name,beta in zip(['face','heel','toe'],angles):
        im=direct if name=='face' else picture(root,name)
        a=np.radians(beta)
        # A visible background hole contradicts an arm. Caps, posts and screws
        # can cover the projected centreline even along a real arm.
        solid=im[:,:,0]-im[:,:,2]>27
        def block(point,zlo,zhi,r):
            u,v=point
            cx=1140+50*(19.5-v)
            cy=820+50*(u-13.5)*np.cos(a)
            yc=sorted([cy+50*z*np.sin(a) for z in (zlo,zhi)])
            y0,y1=int(yc[0]-r-1),int(yc[1]+r+2)
            x0,x1=int(cx-r-1),int(cx+r+2)
            yy,xx=np.ogrid[y0:y1,x0:x1]
            solid[y0:y1,x0:x1]|=((xx+.5-cx)**2+(yy+.5-np.clip(yy+.5,*yc))**2<r*r)
        for point,l in zip(hubs,layer):
            block(point,l-.17,l+.25,24)
            block(point,-2.20,l,14)
        for point in tips:
            block(point,0,0,23.5)
            block(point,-1.63,0,10.5)
        solid=minimum_filter(solid,size=5)
        px=np.floor(1140+50*(19.5-y)+shift[0]).astype(int)
        py=np.floor(820+50*((x-13.5)*np.cos(a)+layer[hi,None,None]*np.sin(a))+shift[1]).astype(int)
        score+=(~solid[py,px]).sum(axis=-1)
    score[abs(para[None,:])>.32*dist[:,None]+.001]=999
    best=score.min(axis=1)
    final=[]
    gaps=[]
    for i,tip in enumerate(tips):
        ids=np.flatnonzero(ti==i)
        ids=ids[np.argsort(best[ids])]
        final.append((hi[ids[0]],*tip.tolist()))
        gaps.append(best[ids[1]]-best[ids[0]])
        if best[ids[1]]-best[ids[0]]<2:
            print('check',tip,[(hubs[hi[j]].tolist(),best[j],para[score[j].argmin()]) for j in ids[:3]])
    print('tips',len(tips),'ambiguous',sum(sum(best[ti==i]==0)!=1 for i in range(len(tips))),
          'fewest rival contradictions',min(gaps))
    return final

if __name__=='__main__':
    import sys
    root=Path(sys.argv[1])
    plates=relief(root)
    print('high',plates.sum())
    print(len(stems(root)))
