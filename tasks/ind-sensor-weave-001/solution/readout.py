"""Recover serialized sub-lattices without the RAF file or address ledger."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment

ANCHORS = [(6, 5), (5, 5), (7, 5)]
PATTERN = ["GGRGGB", "GGBGGR", "BRGRBG", "GGBGGR", "GGRGGB", "RBGBRG"]
LABELS = list("RGB")+[f"L{i:03}" for i in range(1,142)]


def load(root):
    return np.stack([np.asarray(Image.open(root/f"{k}.png"),float) for k in LABELS])


def register(lane, ref):
    # Half-rate correlations resolve each row direction separately.
    rows=[]
    flips=[]
    for p in [0, 1]:
        im=lane[p::2]
        corr=np.fft.irfft(np.fft.rfft(im,axis=1)*np.conj(np.fft.rfft(ref[p::2],axis=1)),axis=1)
        rev=np.fft.irfft(np.fft.rfft(im[:,::-1],axis=1)*np.conj(np.fft.rfft(ref[p::2],axis=1)),axis=1)
        flips.append(int(rev.mean(0).max()>corr.mean(0).max()))
        rows.append(im[:,::-1] if flips[-1] else im)
    # Adjacent rows have a common vertical gradient; compare both neighbors.
    f=np.fft.rfft(rows[0],axis=1)
    g=np.fft.rfft(rows[1],axis=1)
    signed=np.arange(-10,11)
    lag=np.fft.irfft((g*(f+np.roll(f,-1,axis=0)).conj()).mean(0))
    diff=int(signed[np.argmax(lag[-signed])])
    restored=np.empty_like(lane)
    restored[::2]=rows[0]
    restored[1::2]=np.roll(rows[1],diff,axis=1)
    corr=np.fft.ifft2(np.fft.fft2(restored)*np.fft.fft2(ref).conj()).real
    dx=np.arange(-6,7)
    dy=np.arange(-4,5)
    region=corr[-dy[:,None],-dx[None,:]]
    cy,cx=np.unravel_index(region.argmax(),region.shape)
    i,j=int(dx[cx]),int(dy[cy])
    return np.roll(restored,(j,i),axis=(0,1)), [i, i+diff, j, *flips]


def estimate(im,low=.03,high=.18):
    m,h,w=im.shape
    win=np.hanning(h)[:,None]*np.hanning(w)
    fy,fx=np.meshgrid(np.fft.fftfreq(h),np.fft.rfftfreq(w),indexing="ij")
    keep=(fx**2+fy**2>=low**2)&(fx**2+fy**2<high**2)
    coords=np.column_stack([fx[keep],fy[keep]])
    f=np.fft.rfft2(im*win)[:,keep]
    f/=np.maximum(1,np.mean(abs(f)**2,axis=0)**.5)
    ref=f[0]
    offsets=np.zeros((m,2))
    for outer in range(3):
        inv=np.linalg.pinv(coords.T@(coords*abs(ref[:,None])**2))
        for _ in range(4):
            aligned=f*np.exp(-2j*np.pi*(offsets@coords.T))
            offsets+=(aligned*ref.conj()).imag@coords@inv/(2*np.pi)
        ref=aligned.mean(0)
    return (offsets-offsets[0])*12


def recover(data,low=.03,high=.18, *, audit=None, independent=False, single_delay=False):
    im=np.log(np.maximum(data-1022,0)+80)
    means=im.mean((1,2))
    groups=np.abs(means[:,None]-means[:3]).argmin(1)
    im-=gaussian_filter(im,(0,6,6))
    im/=np.maximum(0.08,gaussian_filter(im**2,(0,6,6))**.5)
    pred={}
    debug=[]
    for band,anchor in enumerate(ANCHORS):
        grid=np.array([(x,y) for y in range(12) for x in range(12)
                       if PATTERN[y%6][x%6]=="RGB"[band] and (x,y)!=anchor])
        ids=np.flatnonzero(groups==band)
        clean,params=zip(*(register(im[k],im[band]) for k in ids))
        residual=estimate(np.stack(clean)[:,12:-12,12:-12], low, high)
        centers=residual+anchor
        delta=centers[1:,None]-grid[None]
        wrap=np.rint(delta/12).astype(int)
        cost=((delta-12*wrap)**2).sum(-1)
        rows,cols=linear_sum_assignment(cost)
        if audit is not None:
            best=float(cost[rows,cols].sum())
            margin=[]
            for i,j in zip(rows,cols):
                alternative=cost.copy()
                alternative[i,j]=np.inf
                margin.append(float(alternative[linear_sum_assignment(alternative)].sum()-best))
            audit.append(dict(band="RGB"[band],n=len(rows),cost=best,second_gap=min(margin),
                              independent_misses=int(np.sum(cols!=cost.argmin(1)))))
        if independent:
            cols=cost.argmin(1)
        for i,j in zip(rows,cols):
            x,y=map(int,grid[j])
            u,v=map(int,wrap[i,j])
            a,b,d,f,g=params[i+1]
            if single_delay:
                b=a
            key=LABELS[ids[i+1]]
            pred[key]=[x,y,a+u,b+u,d+v,f,g]
            debug.append((key,cost[i,j],float(np.min(np.delete(cost[i],j))-cost[i,j])))
    return pred,debug


if __name__=="__main__":
    folder=Path(sys.argv[1])
    ans,_=recover(load(folder))
    (folder/"answer.json").write_text(json.dumps(ans)+"\n")
