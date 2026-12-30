"""Restore the sleeve from the exposed faces of its components."""
import cv2,numpy as np,sys,json
from pathlib import Path
from mechanism import inventory, solve
cv2.setNumThreads(1)

def scan(path):
    cap=cv2.VideoCapture(str(path))
    index=0
    if not cap.isOpened(): raise ValueError('film')
    old=[None]*192
    views={f:[] for f in [4,24,27,33]}
    while cap.grab():
        if index<96 and index%4==2:
            frame=cap.retrieve()[1]
            for row in range(8):
                old[row*24+index//4]=frame[128+row*130:258+row*130,895:1025].copy()
        if 96<=index<392 and (index-96)%37 in views:
            frame=cap.retrieve()[1]
            views[(index-96)%37].extend(frame.reshape(4,320,6,320,3).transpose(0,2,1,3,4).reshape(24,320,320,3))
        index+=1
    cap.release()
    return np.stack(old),{i:np.stack(j) for i,j in views.items()}

R=24/(2*np.pi)
def projection(u,v,yaw,pitch,d):
    angle=(u-.5)/R
    radius=R-.24+d
    xx=radius*np.sin(angle)
    zz=radius*np.cos(angle)-(R-.12)
    swing=np.pi+np.deg2rad(yaw)
    tip=np.deg2rad(pitch)
    x=xx*np.cos(swing)+zz*np.sin(swing)
    y=(v-.5)*np.cos(tip)-(zz*np.cos(swing)-xx*np.sin(swing))*np.sin(tip)
    return 159.5+256*x,159.5+256*y

def align(views):
    # Fit both views at once from the reverse medallions. Use their blue annuli
    # against the surrounding white porcelain. No channel interior in the fit.
    a,b=np.mgrid[23:45.01:.5,21:39.01:.5]
    a,b=a.ravel(),b.ravel()
    t=np.arange(24)*np.pi/12
    centers=np.array([(x/3,y/3) for x in range(4) for y in range(4)])
    x,y=np.repeat(centers,24,axis=0).T
    dx,dy=np.tile(np.cos(t),16),np.tile(np.sin(t),16)
    valid=(x+.101*dx>=0)&(x+.101*dx<=1)&(y+.101*dy>=0)&(y+.101*dy<=1)
    cost=0
    for side in [1,-1]:
        images=views[27 if side==1 else 33]
        for radius,sgn in [(.088,1),(.100,-1)]:
            u=(x+radius*dx)[valid]
            v=(y+radius*dy)[valid]
            X,Y=projection(u,v,side*a[:,None],side*b[:,None],0)
            X,Y=X.astype('float32'),Y.astype('float32')
            score=[]
            for img in images:
                samples=cv2.remap(img,X,Y,cv2.INTER_LINEAR)
                score.append(np.mean(samples[:,:,0].astype(float)-samples[:,:,2],axis=1))
            cost=cost+sgn*np.array(score)
    ix=cost.argmax(axis=1)
    return a[ix,None],b[ix,None]

def channel_samples(views,pose,side=1,du=0,dv=0):
    # Sample each potential side wall halfway between the two depth gauges.
    u,v,vertical=[],[],[]
    for col in range(3):
        for k in range(4):
            a=(col+.5)/3
            b=(k+(.154 if k==0 else -.154 if k==3 else 0))/3
            u.extend([a,b])
            v.extend([b,a])
            vertical.extend([True,False])
    u,v,vertical=map(np.asarray,(u,v,vertical))
    # Choose the far lip, whose exposed wall faces the viewing direction.
    u=u-.064*side*vertical
    v=v-.064*side*~vertical
    xc,yc=projection(u,v,pose[0]*side,pose[1]*side,.056)
    x=np.rint(xc+du).astype(int)
    y=np.rint(yc+dv).astype(int)
    img=views[27 if side==1 else 33]
    return np.mean([img[np.arange(len(img))[:,None],y+j,x+i,1] for j in range(-1,2) for i in range(-1,2)],axis=0)

def cuts(s):
    # Shape 192, 3 fixed node rows/columns, 4 possible connectors, vertical/horizontal.
    data=s.reshape(-1,3,4,2)
    return [[''.join(c for c,is_open in zip('UDLR',(a[i,j,0],a[i,j+1,0],a[j,i,1],a[j,i+1,1])) if is_open)
                 for j in range(3) for i in range(3)] for a in data]

def architecture(img,old,delta=0):
    p=cv2.resize(img,(160,160),interpolation=cv2.INTER_AREA)
    b,g,r=cv2.split(p)
    if old:
        gold=(g>139+delta)
        side=gold[22:84,90:130].sum(axis=1).max()>gold[22:84,30:70].sum(axis=1).max()
        mask=gold[:,::-1] if side else gold
        roof=np.flatnonzero(mask[8:94,30:70].sum(axis=1)>=12)[0]+8
        n=int(1+sum(roof<t for t in [68,51,34]))
        b_mask=mask.copy().astype('uint8')
        y,x=np.indices(b_mask.shape)
        b_mask[(y+.5*x<127)|(x>153)|(y>148)]=0
        c=cv2.morphologyEx(b_mask,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
        sizes=cv2.connectedComponentsWithStats(c)[2][1:,-1]
        bridges=sum(sizes>95)
    else:
        # Cobalt eaves are the uppermost wide dark stroke over the pilasters.
        mask=(g<83+delta)
        sun=(r[:53].astype(float)-b[:53]>54+delta)
        side=sun[:,:80].sum()>sun[:,80:].sum()
        mask=mask[:,::-1] if side else mask
        roof=np.flatnonzero(mask[12:98,32:69].sum(axis=1)>=10)[0]+12
        n=int(1+sum(roof<t for t in [79,60,42]))
        c=cv2.morphologyEx(mask[123:141,31:147].astype('uint8'),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
        sizes=cv2.connectedComponentsWithStats(c)[2][1:,-1]
        bridges=sum(sizes>75)
    return int(side),n,bridges,roof,sizes

def subjects(study,faces,delta=0):
    return [[tuple(map(int, architecture(img,old,delta)[:3])) for img in seq]
            for seq,old in ((study,True),(faces[:,32:288,32:288],False))]

def reconstruct(path):
    study,views=scan(path)
    archive,fronts=subjects(study,views[4])
    pose=align(views)
    readings=.5*(channel_samples(views,pose,1)+channel_samples(views,pose,-1))
    parts=cuts(readings<130)
    arrangements=list(inventory(archive,fronts,parts))
    if len(arrangements)!=1:
        raise ValueError('check subject interpretation and channel depths')
    motion=solve([parts[i] for i in arrangements[0]])
    if not motion:
        raise ValueError('no extraction')
    return {'moves':motion}

if __name__=='__main__':
    work=Path(sys.argv[1])
    (work/'answer.json').write_text(json.dumps(reconstruct(work/'atelier.mp4'))+'\n')
