"""Optical reachability certificate followed by unsigned and signed impact tests."""
from itertools import combinations, product
from pathlib import Path
import json
import sys
import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(1)
N=36
Q=108
PLATES=7


def screen(im,step,depth,extra=0):
    """A necessary condition using a superset of all possible conductor shapes."""
    y=np.arange(23,377,step)
    brass=(im[:,:,0]>=80).astype(np.uint8)
    cross=cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3))
    core=cv2.erode(brass,cross)[y]
    # Horizontal distance from a column to the nearest candidate core sample.
    cols=np.arange(im.shape[1])
    left=np.maximum.accumulate(np.where(core,cols,-10000),axis=1)
    right=np.minimum.accumulate(np.where(core,cols,10000)[:,::-1],axis=1)[:,::-1]
    dt=np.minimum(cols-left,right-cols)
    t=(y+.5)/400
    S=t*t*(3-2*t)
    B=16*(t-t*t)**2
    C=3*(2*t-1)*B
    start,end=np.where(abs(np.subtract.outer(np.arange(Q),np.arange(Q)))<=19)
    b=np.zeros(len(start))
    c=b.copy()
    hb,hc=150.,3.5
    for k in range(depth+1):
        # 0.5 px twice for discretizing both model and observation. The
        # remaining image tolerance is the published bound on wire waviness.
        budget=1.200001+(hb+1.8)*B+hc*abs(C)+extra
        ok=np.zeros(len(start),bool)
        for lo in range(0,len(ok),3000):
            block=slice(lo,lo+3000)
            x=96+32*start[block,None]+(32*(end[block]-start[block]))[:,None]*S
            x+=b[block,None]*B+c[block,None]*C
            probe=np.clip(x.astype(np.int32),0,im.shape[1]-1)
            gap=dt[np.arange(len(t)),probe]
            ok[block]=(gap<=budget).all(1)
        start,end,b,c=[u[ok] for u in (start,end,b,c)]
        if k==depth:
            break
        start,end,b,c=[np.tile(u,2) for u in (start,end,b,c)]
        if hb>hc:
            hb*=.5
            b[:len(start)//2]+=hb
            b[len(start)//2:]-=hb
        else:
            hc*=.5
            c[:len(start)//2]+=hc
            c[len(start)//2:]-=hc
    return start,end,b,c,hb,hc


def force(m):
    # A ferrule with one possible continuation fixes both ends.
    m=m.copy()
    while True:
        count=m.sum()
        for a in (m,m.T):
            i,j=np.where(a&(a.sum(axis=1)==1)[:,None])
            a[:,j]=False
            a[i,j]=True
        assert m.any(axis=1).all() and m.any(axis=0).all()
        if m.sum()==count:
            return m


def stereo(pair,extra=0):
    """Use both photographs, then couple the remaining interval constraints."""
    for step,depth in ((6,12),(3,16),(1,18)):
        supports=[]
        data=[]
        for im in pair:
            result=screen(im,step,depth,extra)
            m=np.zeros((Q,Q),bool)
            m[result[:2]]=True
            supports.append(force(m))
            data.append(result)
        joint=force(supports[0]&supports[1])
        hb,hc=data[0][-2:]
        for i,j in zip(*np.where(joint&(joint.sum(axis=1)>1)[:,None])):
            first,second=[np.stack([b[(s==i)&(e==j)],c[(s==i)&(e==j)]])
                          for s,e,b,c,_,_ in data]
            # Same slope correction. The sum and difference of the midpoint
            # bows are bounded by the in-plane and depth forming stops.
            same=np.abs(first[1,:,None]-second[1])<=2*hc+1e-8
            back=np.abs(first[0,:,None]-second[0])<=147+2*hb+1e-8
            side=np.abs(first[0,:,None]+second[0])<=138+2*hb+1e-8
            if not (same&back&side).any():
                joint[i,j]=False
        joint=force(joint)
        if joint.sum()==Q:
            break
    return joint,supports,depth


def assignments(links):
    # A projection ambiguity need not imply ambiguity of the initiating set.
    # Branch on all residual perfect matchings without choosing one by score.
    try:
        links=force(links)
    except AssertionError:
        return
    free=np.flatnonzero(links.sum(1)>1)
    if not len(free):
        yield links.argmax(1)
        return
    i=free[0]
    for j in np.flatnonzero(links[i]):
        m=links.copy()
        m[i,:]=False
        m[i,j]=True
        yield from assignments(m)


def layout(path,debug=False,extra=0):
    network=[]
    pivot=[]
    alternatives=[]
    for stage in range(1,PLATES+1):
        images=[np.asarray(Image.open(path/f'{side}{stage}.jpg')) for side in ('reed','leaf')]
        # The ivory hub lies above one of two triangular feet.
        value=[]
        for j in range(N):
            cx=128+96*j
            value.append([np.mean(im[2654:2662,cx+d-6:cx+d,2]) for d in (-16,16)
                          for im in images])
        gap=np.reshape(value,(N,2,2)).mean(2)
        assert np.abs(gap[:,0]-gap[:,1]).min()>50
        pivot.append(gap.argmax(axis=1))
        sources=[np.repeat(np.arange(N),3)]
        for bay in range(6):
            y=144+400*bay
            links,eyes,depth=stereo([im[y:y+400] for im in images],extra)
            alternatives.append([int(a.sum()-Q) for a in eyes])
            maps=list(assignments(links))
            assert maps
            if debug:
                print('panel/bay',stage,bay+1,'excess per eye',alternatives[-1],
                      'depth',depth,'matchings',[m.tolist() for m in maps],flush=True)
            sources=[src[np.argsort(mapping)] for src in sources for mapping in maps]
        network.append([src.reshape(N,3) for src in sources])
    if debug:
        print('individual view excess',np.sum(alternatives,axis=0))
    return [np.array(x) for x in product(*network)],np.array(pivot)


def witnesses(path,pivots,debug=False):
    movie=cv2.VideoCapture(str(path/'canopy.mp4'))
    found={}
    for f in range(192):
        ok,frame=movie.read()
        assert ok
        age=f%64
        if age not in (15,16,17,28,29,30):
            continue
        tier=4+f//64
        for j in range(7):
            i=36*j//7+tier-4
            central,sign=found.setdefault((tier,i),([],[]))
            img=frame[:,256*j:256*(j+1)]
            if age in (15,16,17):
                # A dropped central bead travels below the first tie bar.
                central.append(float(img[193:298,114:142,2].mean()))
            else:
                px=128+(2*int(pivots[tier,i])-1)*38
                rows=[]
                for side in (-1,1):
                    x=px+50*side
                    tip=img[461:519,x-9:x+9]
                    d=np.where((tip[:,:,0]>125)&(tip[:,:,1]>178)&(tip[:,:,2]>198))[0]
                    assert len(d)>40
                    rows.append(float(np.median(d)))
                sign.append(rows[1]-rows[0])
    movie.release()
    res=[]
    for (r,i),(means,dy) in found.items():
        if debug:
            print('tier/unit',r+1,i+1,'bead',np.round(means,1),'tip difference',dy)
        assert all(abs(u-67)>12 for u in means)
        assert all(abs(abs(d)-15)>9 for d in dy)
        res.append((r,i,int(np.median(means)>67),
                    int(np.sign(np.median(dy))) if abs(np.median(dy))>15 else 0))
    return res


def invert(network,pivots,observations):
    # Enumerate inlet sets once. Carry a row of possible active relays per set.
    choices=np.array(list(combinations(range(N),5)),dtype=np.int8)
    a=np.zeros((len(choices),N),np.int8)
    a[np.arange(len(choices))[:,None],choices]=1
    results=[]
    total=a[:,network[0,:,1]].sum(axis=1)
    for r,matrix in enumerate(network):
        l,m,h=matrix.T
        mid=a[:,m]
        right_sign=(1-2*pivots[r]).astype(np.int8)
        # Each caught mass times its unsigned lever arm is the same.
        sense=np.sign(a[:,h]-a[:,l]+mid*right_sign)
        for stage,i,center,direction in observations:
            if stage==r:
                results.append((mid[:,i]!=center,sense[:,i]!=direction,
                                abs(sense[:,i])!=abs(direction)))
        a=abs(sense)
    return choices,np.array(results,dtype=bool),total


def exposure(folder,debug=False):
    strip=np.asarray(Image.open(folder/'exposure.png'))
    loaded,mixed,empty=[float(strip[74:94,k+118:k+138,0].mean()) for k in (0,256,512)]
    assert loaded-empty>=140
    count=36*(loaded-mixed)/(loaded-empty)
    if debug:
        print('still levels',loaded,mixed,empty,'inferred releases',count)
    assert abs(count-round(count))<.30
    return round(count)


def solve(path,debug=False):
    links,pivot=layout(path,debug)
    evidence=witnesses(path,pivot,debug)
    count=exposure(path,debug)
    feasible=set()
    for network in links:
        candidates,errors,total=invert(network,pivot,evidence)
        keep=(total==count)&~errors[:,:2].any(axis=(0,1))
        feasible.update(tuple(row) for row in candidates[keep].tolist())
    assert len(feasible)==1
    winner=next(iter(feasible))
    return {'inlets':[i+1 for i in winner]}


if __name__=='__main__':
    workspace=Path(sys.argv[1])
    answer=solve(workspace,'--verbose' in sys.argv)
    (workspace/'answer.json').write_text(json.dumps(answer)+'\n')
