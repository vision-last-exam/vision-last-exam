"""Pixel measurements + ink reading atlas + rigid bearing load minimization."""
from pathlib import Path
import json,sys,os
import cv2
import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist
cv2.setNumThreads(1)

def census(p, shift=0, bias=0, cols=16):
    # One front-on row per 4 frames. Resample one frame later for the motion diagnostic.
    cap=cv2.VideoCapture(str(p/'inspection.mp4'))
    dye=[]; cuts=[]
    for i in range(144):
        ok,bgr=cap.read()
        assert ok
        if i%4!=shift:continue
        rgb=bgr[:,:,::-1].astype(np.int16)
        bluegreen=np.maximum(rgb[:,:,1],rgb[:,:,2])
        red=(rgb[:,:,0]-bluegreen)>122+bias
        dye.append([red[500:580,u-40:u+40].sum() for u in [240,1680]])
        y=540-round(457.2*np.sin(shift*np.pi/72))
        for j in range(cols):
            x=360+80*(j+(16-cols)//2)
            cuts.append(np.clip((rgb[y-34:y+34,x-34:x+34,0].astype('f')-60-bias)/145,0,1))
    cap.release()
    ink=[];metal=[]
    for file in sorted(p.glob('bench*.jpg')):
        a=np.array(Image.open(file),dtype=np.int16).reshape(18,160,16,256,3)
        for t in a.transpose(0,2,1,3,4).reshape(-1,160,256,3):
            ink.append(np.clip((196+bias-t[32:128,24:120,0].astype('f'))/141,0,1))
            v=t[52:108,153:233]
            metal.append(np.count_nonzero(v[:,:,0]-v[:,:,2]>45+bias))
    return np.array(cuts),np.array(ink),np.array(dye),np.array(metal)/710.

def glyphs(crops):
    return np.round(255*np.stack([cv2.resize(x,(28,28),interpolation=cv2.INTER_AREA)
                                 for x in crops])).astype('uint8')

def read_atlas(path,crops):
    """The alphabet is a source-audited annotation of public ink crops, tagged
    only by character, never by position, weight, angle or inferred setting."""
    atlas=np.array(Image.open(path)).reshape(-1,28,24,2,28).transpose(3,0,2,1,4).reshape(2,-1,28,28)
    IDs=[];margins=[]
    for raw,dictionary in zip(crops,atlas):
        n=len(raw)
        d=cdist(glyphs(raw).reshape(n,-1),dictionary.reshape(n,-1))/28
        order=d.argmin(axis=1)
        assert len(set(order))==n
        IDs.append(order)
        best=np.sort(d,axis=1)[:,:2]
        margins.append((float(best[:,0].max()),float(best[:,1].min())))
    return IDs,margins

def reactions(weights):
    rows,cols=weights.shape
    arm=.5+20*(np.arange(cols)-(cols-1)/2)/480
    phasor=np.exp(2j*np.pi*np.arange(rows)/rows)
    left,right=phasor@weights@np.column_stack((1-arm,arm))
    return left,right

def solve(weights,datums,top=2):
    # Divide through by common 100 mm and angular speed squared.
    a,b=reactions(weights)
    masses=np.r_[0,np.tile(np.arange(2,101,2),36)]
    holes=np.r_[0,np.repeat(np.arange(36),50)]
    u,v=[masses*np.exp(2j*np.pi*(holes+d)/36) for d in datums]
    options=[]
    for i,w in enumerate(u):
        z=abs(a+7*w/8+v/8)**2+abs(b+w/8+7*v/8)**2
        for j in np.argpartition(z,top)[:top]:
            options.append((float(z[j]),int(holes[i]),int(masses[i]),int(holes[j]),int(masses[j])))
    return sorted(options)[:top]

def infer(p,atlas,cols=16,shift=0,bias=0):
    cuts,ink,dye,rings=census(p,shift,bias,cols)
    roster=(p/'repertoire.txt').read_text().split()
    assert len(roster)==len(cuts)==len(ink)
    (a,b),margins=read_atlas(atlas,[cuts,ink])
    # Sorted roster index names an old cut and a brush legend jointly.
    mass=np.rint(rings).astype(int)[np.argsort(b)[a]].reshape(36,cols)
    assert np.all((mass>0)&(mass<7))
    positions=dye.argmax(axis=0)
    print('Distance bounds, closest and next glyph',margins)
    print('Datum rows',positions,'runner and winner pixel counts',np.sort(dye,axis=0)[-2:])
    print('Largest residual from a whole ring',np.max(abs(rings-rings.round())))
    ranking=solve(mass,positions)
    print('Best two load costs and settings',ranking)
    _,i,m,j,n=ranking[0]
    return dict(left=[i,m],right=[j,n])

if __name__=='__main__':
    p=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    report=infer(p,Path(__file__).with_name('letters.png'))
    (p/'answer.json').write_text(json.dumps(report)+'\n')
