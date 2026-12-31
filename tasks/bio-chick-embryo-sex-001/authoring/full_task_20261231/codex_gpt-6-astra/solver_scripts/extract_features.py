from pathlib import Path
import csv, json, time, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cv2
from scipy import ndimage
cv2.setNumThreads(1)

Y,X=np.mgrid[:256,:256]
R=np.hypot(X-127.5,Y-127.5)
RADIAL=[R<32,(R>=32)&(R<64),(R>=64)&(R<96),(R>=96)&(R<124)]

def extract(path):
    cv2.setNumThreads(1)
    im=cv2.imread(path,cv2.IMREAD_GRAYSCALE).astype(np.float32)
    mask=im>8
    mask=cv2.erode(mask.astype('uint8'),np.ones((9,9),'uint8')).astype(bool)
    regions=[mask]+[mask&r for r in RADIAL]
    out=[]; names=[]
    def add(name,v):
        vals=np.asarray(v).ravel()
        out.extend(vals);names.extend([name] if len(vals)==1 else [f'{name}_{j}' for j in range(len(vals))])
    def stat(name,a,regs=regions):
        for j,reg in enumerate(regs):
            z=a[reg]
            if len(z)<8:z=np.zeros(8)
            mean=z.mean();sd=z.std()
            add(f'{name}_r{j}',[mean,sd,np.mean(np.abs(z)),*np.percentile(z,[5,25,50,75,90,95,99]),np.mean((z-mean)**3)/(sd**3+1e-5)])
    add('mask_size',[r.mean() for r in regions])
    add('all_quantile',np.percentile(im,[0,1,5,10,25,50,75,90,95,99,100]))
    stat('intensity',im)
    hist=np.histogram(im[mask],bins=32,range=(0,256))[0].astype(float)
    hist/=max(hist.sum(),1)
    add('hist',hist)
    add('entropy',-np.sum(hist*np.log(hist+1e-12)))
    # Regionwise contrast and curvilinear vessel features across spatial scales.
    smoothed={s:cv2.GaussianBlur(im,(0,0),s) for s in [0.7,1.4,2.8,5.6,11.2,22.4]}
    for s,g in smoothed.items():
        stat(f'hp{s}',im-g)
        gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3)/8
        gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3)/8
        stat(f'grad{s}',np.hypot(gx,gy))
        hxx=cv2.Sobel(g,cv2.CV_32F,2,0,ksize=3)/4*s*s
        hyy=cv2.Sobel(g,cv2.CV_32F,0,2,ksize=3)/4*s*s
        hxy=cv2.Sobel(g,cv2.CV_32F,1,1,ksize=3)/4*s*s
        d=np.sqrt((hxx-hyy)**2+4*hxy*hxy)
        lmin=(hxx+hyy-d)/2
        lmax=(hxx+hyy+d)/2
        ridge=np.maximum(0,-lmin)*np.exp(-0.5*(lmax/(lmin-1e-6))**2)
        stat(f'ridge{s}',ridge)
        stat(f'lap{s}',hxx+hyy)
        for j,reg in enumerate(regions):
            xx=(gx*gx)[reg].mean();yy=(gy*gy)[reg].mean();xy=(gx*gy)[reg].mean()
            add(f'anisotropy{s}_r{j}',np.sqrt((xx-yy)**2+4*xy*xy)/(xx+yy+1e-6))
    # Residual vessel masks: density and component/shape statistics.
    base=smoothed[11.2]
    for s in [0.7,1.4,2.8,5.6]:
        resid=smoothed[s]-base
        for t in [1,2,4,8]:
            binary=(resid>t)&mask
            add(f'density{s}_{t}',[binary[r].mean() if r.sum() else 0 for r in regions])
            n,lbl,stats,centroids=cv2.connectedComponentsWithStats(binary.astype('uint8'),8)
            area=stats[1:,cv2.CC_STAT_AREA]
            perim=np.sum(cv2.morphologyEx(binary.astype('uint8'),cv2.MORPH_GRADIENT,np.ones((3,3),'uint8')))
            dist=cv2.distanceTransform(binary.astype('uint8'),cv2.DIST_L2,3)
            z=dist[binary]
            add(f'shape{s}_{t}',[n-1, np.sum(area>10), np.sum(area>50), max(area,default=0),perim,
                z.mean() if len(z) else 0,np.percentile(z,90) if len(z) else 0,np.max(z) if len(z) else 0])
    # Local binary patterns; invariant to overall exposure.
    for rad in [1,2,4]:
        center=im[rad:-rad,rad:-rad]
        neigh=[im[rad+dy:256-rad+dy,rad+dx:256-rad+dx] for dy,dx in [(-rad,-rad),(-rad,0),(-rad,rad),(0,rad),(rad,rad),(rad,0),(rad,-rad),(0,-rad)]]
        bits=np.array([n>=center for n in neigh],dtype='uint8')
        trans=np.sum(bits!=np.roll(bits,1,axis=0),axis=0)
        lbp=bits.sum(0);lbp[trans>2]=9
        for j,reg in enumerate(regions):
            z=lbp[reg[rad:-rad,rad:-rad]]
            h=np.bincount(z.astype('int64'),minlength=10)/(len(z)+1e-6)
            add(f'lbp{rad}_r{j}',h)
    return np.array(out,dtype=np.float32), names

if __name__=='__main__':
    paths=sorted(str(p) for p in Path('reference/images').glob('*.jpg'))+sorted(str(p) for p in Path('query').glob('*/*/*.jpg'))
    t=time.time(); feats=[]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for i,(f,names) in enumerate(pool.map(extract,paths,chunksize=8)):
            feats.append(f)
            if (i+1)%250==0:print(i+1,'/',len(paths),'time',round(time.time()-t,1),flush=True)
    np.savez_compressed('image_features.npz',X=np.array(feats),paths=np.array(paths),names=np.array(names))
    print('SAVED',np.array(feats).shape,'seconds',time.time()-t,flush=True)
