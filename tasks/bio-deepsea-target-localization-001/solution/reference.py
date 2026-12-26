from pathlib import Path
import cv2,numpy as np, itertools, sys, json
from scipy.ndimage import gaussian_filter
cv2.setNumThreads(2)
def prep(im):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    return cv2.createCLAHE(clipLimit=2.5,tileGridSize=(12,8)).apply(g)
def hpass(g):
    return (g.astype(np.float32)-cv2.GaussianBlur(g.astype(np.float32),(0,0),3))
def clipbox(b,shape):
    H,W=shape
    x,y,w,h=b
    x0=np.clip(x,0,W);x1=np.clip(x+w,0,W);y0=np.clip(y,0,H);y1=np.clip(y+h,0,H)
    return np.array([x0,y0,max(0,x1-x0),max(0,y1-y0)],float)
def iou(a,b):
    if a is None or b is None:return float(a is None and b is None)
    ai=np.minimum(a[:2]+a[2:],b[:2]+b[2:])-np.maximum(a[:2],b[:2])
    i=np.prod(np.maximum(ai,0));u=np.prod(a[2:])+np.prod(b[2:])-i
    return i/max(u,1e-6)
def isok(a,b):
    if a is None or b is None:return a is None and b is None
    d=abs(a[:2]+a[2:]/2-b[:2]-b[2:]/2)
    tol=np.maximum(3,b[2:]*.25)
    return iou(a,b)>=.5 and np.all(d<=tol)
def dense(a,b):
    x=cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    y=cv2.resize(b,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    return dis.calc(x,y,None)*2
def pts_grid(box):
    x,y,w,h=box
    return np.array([[x+w*fx,y+h*fy] for fx,fy in itertools.product((.1,.3,.5,.7,.9),repeat=2)],np.float32)
def dense_info(f,b):
    p=pts_grid(b)/2
    coords=np.rint(p).astype(int)
    coords[:,0]=coords[:,0].clip(0,f.shape[1]-1)
    coords[:,1]=coords[:,1].clip(0,f.shape[0]-1)
    d=f[coords[:,1],coords[:,0]]
    return np.median(d,axis=0)
def optical(g,h,f,boxes):
    P=[];idx=[]
    for i,b in enumerate(boxes):
        if b is None:continue
        p=pts_grid(b)
        P.extend(p.tolist());idx.extend([i]*len(p))
    if not P:return []
    pts=np.array(P,np.float32).reshape(-1,1,2)
    q,s,e=cv2.calcOpticalFlowPyrLK(g,h,pts,None,winSize=(31,31),maxLevel=4,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,.01))
    back,t,_=cv2.calcOpticalFlowPyrLK(h,g,q,None,winSize=(31,31),maxLevel=4,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,.01))
    fb=np.linalg.norm((back-pts).reshape(-1,2),axis=1)
    valid=(s.ravel()>0)&(t.ravel()>0)&(fb<2.5)&(e.ravel()<45)
    inp=pts.reshape(-1,2);out=q.reshape(-1,2)
    idx=np.array(idx);results=[]
    for i,box in enumerate(boxes):
        if box is None:results.append(None);continue
        dd=dense_info(f,box)
        m=(idx==i)&valid
        center=box[:2]+box[2:]/2
        pred=dd
        size=box[2:].copy()
        if m.sum()>=5:
            dr=out[m]-inp[m]; med=np.median(dr,axis=0)
            if np.median(np.linalg.norm(dr-med,axis=1))<6:
                pred=med
                X=inp[m]-center
                Y=out[m]-(center+med)
                # local affine estimate with scale clamp; ignore rotation of originally axis-aligned bounding extent.
                L=np.linalg.lstsq(X,Y,rcond=None)[0]
                if np.all(np.isfinite(L)):
                    stretch=np.linalg.norm(L,axis=0)
                    size*=np.clip(stretch,.9,1.1)
        results.append((center+pred,size,dd))
    return results
def patch(g,box,context=1.2):
    x,y,w,h=np.asarray(box,float)
    c=(x+w/2,y+h/2)
    W=max(9,round(w*context));H=max(9,round(h*context))
    return cv2.getRectSubPix(g,(W,H),c),np.array([W,H],float),np.array(c)
def refine(g,h,b,center,size,prev_v=None,ctx=1.2,kind='benthic'):
    template,twh,oldcenter=patch(g,b,ctx)
    if template.size<36:return center,size,0.
    px,py=center
    speed=np.linalg.norm(center-oldcenter)
    if kind=='midwater':
        radius=max(50,2*float(np.max(size)),min(240.,speed*1.8+45))
    else:
        radius=max(22.,.9*float(np.max(size)),min(70.,speed*.6+20))
    maxscale=1.2
    mx=round(radius+twh[0]*maxscale/2+2);my=round(radius+twh[1]*maxscale/2+2)
    # Limit search bounds to original frame (no padded/duplicated edge artefacts).
    x0=max(0,int(px-mx));x1=min(h.shape[1],int(px+mx+1))
    y0=max(0,int(py-my));y1=min(h.shape[0],int(py+my+1))
    region=h[y0:y1,x0:x1]
    if region.size<36:return center,size,0.
    hpreg=hpass(region)
    best=None
    for s in [.85,.925,1.,1.075,1.15]:
        tw=max(7,round(twh[0]*s));th=max(7,round(twh[1]*s))
        if tw>region.shape[1] or th>region.shape[0]:continue
        tem=cv2.resize(template,(tw,th),interpolation=cv2.INTER_LINEAR)
        raw=cv2.matchTemplate(region,tem,cv2.TM_CCOEFF_NORMED)
        hp=cv2.matchTemplate(hpreg,hpass(tem),cv2.TM_CCOEFF_NORMED)
        score=.5*raw+.5*hp
        yy,xx=np.mgrid[:score.shape[0],:score.shape[1]]
        cx=x0+xx+(tw-1)/2;cy=y0+yy+(th-1)/2
        penalty=((cx-px)**2+(cy-py)**2)/(radius**2)
        objective=score-(.18 if kind=='benthic' else .08)*penalty-.04*abs(np.log(s))
        k=int(np.argmax(objective)); ij=np.unravel_index(k,score.shape)
        val=objective[ij]
        if best is None or val>best[0]:
            best=(val,np.array([cx[ij],cy[ij]]),np.array(b[2:])*s,float(score[ij]))
    if best is None:return center,size,0.
    val,cen,wh,ncc=best
    # Use high-quality image matching; preserve motion estimate when appearance is poor.
    if ncc<(.38 if kind=='benthic' else .45):return center,size,ncc
    refined=(.30*center+.70*cen) if kind=='benthic' else cen
    refined_size=(.6*size+.4*wh)
    return refined,refined_size,ncc
def track(images,boxes,kind='benthic'):
    gray=[prep(im) for im in images]
    tracks=[[None if b is None else np.array(b,float)] for b in boxes]
    last_v=[None for _ in tracks]
    for k,(g,h) in enumerate(zip(gray,gray[1:])):
        prev=[tr[-1] for tr in tracks]
        flow=dense(g,h)
        infos=optical(g,h,flow,prev)
        if not infos:
            for tr in tracks:tr.append(None)
            continue
        for i,(b,inf) in enumerate(zip(prev,infos)):
            if b is None:tracks[i].append(None);continue
            center,size,dd=inf
            last=b[:2]+b[2:]/2
            if kind=='midwater' and last_v[i] is not None:
                # Use motion continuity when optical flow cannot see particles through a large displacement.
                if np.linalg.norm(center-last)<5: center=last+last_v[i]
            if center[0]+size[0]/2<0 or center[1]+size[1]/2<0 or center[0]-size[0]/2>=h.shape[1] or center[1]-size[1]/2>=h.shape[0]:
                tracks[i].append(None);continue
            newcen,newsz,ncc=refine(g,h,b,center,size,last_v[i],ctx=1.3 if kind=='benthic' else 1.1,kind=kind)
            newbox=clipbox(np.r_[newcen-newsz/2,newsz],h.shape)
            if np.prod(newbox[2:])<5:
                tracks[i].append(None);continue
            last_v[i]=newcen-last
            tracks[i].append(newbox)
    return tracks


def solve(assets,method='full'):
    assets=Path(assets)
    manifest=json.loads((assets/'manifest.json').read_text(encoding='utf8'))
    query=json.loads((assets/'queries.json').read_text(encoding='utf8'))['queries']
    ans={}
    for clip in manifest['clips']:
        fs=clip['frames']
        qs=[q for q in query if q['clip']==clip['id']]
        images=[cv2.imread(str(assets/f['image'])) for f in fs]
        if not all(i is not None for i in images):raise ValueError('missing frame')
        boxes=[np.asarray(q['anchor_bbox_xywh'],float) for q in qs]
        if method=='full':
            paths=track(images,boxes,clip['scene'])
        elif method=='global':
            # Coarse camera drift only: no target-specific localization or shape.
            gray=[prep(x) for x in images]
            ds=[np.median(dense(a,b).reshape(-1,2),axis=0) for a,b in zip(gray,gray[1:])]
            paths=[[b.copy()] for b in boxes]
            for d in ds:
                for path in paths:
                    b=path[-1]
                    if b is None:path.append(None);continue
                    b=b.copy();b[:2]+=d
                    bc=clipbox(b,gray[0].shape)
                    path.append(bc if np.prod(bc[2:])>=5 else None)
        else:
            paths=[[b.copy() for _ in fs] for b in boxes]
        indices={f['id']:j for j,f in enumerate(fs)}
        for q,path in zip(qs,paths):
            ans[q['id']]={f:(None if path[indices[f]] is None else [round(float(x),6) for x in path[indices[f]]]) for f in q['target_frames']}
    return {'tracks':ans}
def cli():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--assets',default='/workspace/assets')
    p.add_argument('--output',default='/workspace/answer.json')
    p.add_argument('--method',choices=['full','global','constant'],default='full')
    a=p.parse_args()
    ans=solve(a.assets,a.method)
    Path(a.output).write_text(json.dumps(ans,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':cli()
