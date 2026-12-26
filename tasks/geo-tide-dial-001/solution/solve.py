"""Usage: python3 solve.py MEDIA_DIR INSTRUCTION_MD > answer.json

Standalone reference. I transcribed the printed thresholds and inner/outer
axis labels manually from the four sheets. Every sample and its order, angular
origin, direction, radius and radial calibration come from the PNG pixels.
"""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

READ = {
    'T1': ((-35,45,-60,-40), [(-120,100),(100,-80),(-80,120),(-80,80)]),
    'T2': ((-40,60,-45,-15), [(120,-80),(-80,120),(120,-80),(-120,120)]),
    'T3': ((-40,50,-5,30), [(-80,140),(140,-100),(-120,120),(60,-40)]),
    'T4': ((-10,50,10,35), [(100,-60),(-100,120),(-20,60),(120,-120)]),
}

def blobs(mask, low, high, size):
    ys,xs=np.where(mask)
    points=set(zip(xs.tolist(),ys.tolist()))
    while points:
        queue=[points.pop()]
        for x,y in queue:
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in points:
                    points.remove(p)
                    queue.append(p)
        if low<=len(queue)<=high:
            pts=np.array(queue)
            side=np.ptp(pts,axis=0)+1
            if np.max(abs(side-size))<=1:
                yield np.mean(pts,axis=0)

def dial(rgb,scale):
    dark=(rgb[:,:,0]<65)&(rgb[:,:,1]<85)&(rgb[:,:,2]<105)
    # Search a small square at the centre of the panel for a circular sight.
    off=np.array([rgb.shape[1]//2-60,rgb.shape[0]//2-60])
    x,y=off
    spots=list(blobs(dark[y:y+120,x:x+120],60,110,10))
    assert len(spots)==1,spots
    center=np.rint(spots[0]+off)
    # Dense arc strokes are peaks in the radial histogram of dark pixels.
    yy,xx=np.where(dark)
    dx=xx-center[0]
    dy=yy-center[1]
    rho=np.hypot(dx,dy)
    hist=np.bincount(np.rint(rho).astype(int))
    def peak(a,b):
        peaks=np.flatnonzero(hist[a:b]>0.65*hist[a:b].max())+a
        return round(np.median(rho[np.abs(rho-np.median(peaks)) < 3.0]))
    inner=peak(120,280)
    outer=peak(460,670)
    # Saturation isolates traces. Only the solid dots have compact round blobs.
    mask=(rgb.max(axis=2)-rgb.min(axis=2)>78)
    pts=np.stack(list(blobs(mask,77,133,12)))
    xy=pts-center
    radius=np.linalg.norm(xy,axis=1)
    ids=np.flatnonzero((radius>inner)&(radius<outer))
    assert len(ids)==72, (center,inner,outer,len(ids))
    angle=np.arctan2(xy[:,1],xy[:,0])
    ids=ids[np.argsort(angle[ids])]
    # Split the circular sequence at the open sector, then locate the solid badge.
    gaps=np.diff(np.r_[angle[ids],angle[ids[0]]+2*np.pi])
    ids=np.roll(ids,-1-np.argmax(gaps))
    def ink(i):
        bx,by=xy[i]*(outer+42)/radius[i]
        return np.count_nonzero((dx-bx)**2+(dy-by)**2 < 25**2)
    left,right=ink(ids[0]),ink(ids[-1])
    assert abs(left-right)>600
    if left<right:ids=ids[::-1]
    degrees=np.rad2deg(np.unwrap(angle[ids]))
    assert np.std(np.diff(degrees))<0.12
    u,v=scale
    gain=(v-u)/(outer-inner)
    values=u+(radius[ids]-inner)*gain
    return {'cm':values,'gain':gain,'degrees':degrees,'points':pts[ids],
            'center':center,'inner':inner,'outer':outer,'distance':radius[ids]}

def extract(path,scales):
    rgb=np.asarray(Image.open(path).convert('RGB'))
    # Crop around the four panels as identified visually.
    return [dial(rgb[y-700:y+700,x-700:x+700],scale)
            for (x,y),scale in zip(((750,990),(2250,990),(750,2480),(2250,2480)),scales)]

def answer(channels,levels):
    A,B,C,D=channels
    a,b,g,h=levels
    modes={}
    for mode,t in [('base',g),('tight',h)]:
        fail=np.array([A<a,B>b,C-D<t]).T
        ok=~np.any(fail,axis=1)
        connected=ok.copy()
        connected[1:-1]|=ok[:-2]&ok[2:]
        edges=np.where(np.diff(np.r_[0,connected,0]))[0]
        def code(i):
            if i<0 or i>=len(fail):return 'EDGE'
            return ''.join(c for c,f in zip('ABG',fail[i]) if f)
        modes[mode]=[[int(x),int(y-1),code(x-1),code(y)] for x,y in edges.reshape(-1,2) if y-x>=4]
    return modes

def main(directory):
    answers={}
    for key,(levels,scales) in READ.items():
        readings=extract(directory/(key+'.png'),scales)
        answers[key]=answer([r['cm'] for r in readings],levels)
    print(json.dumps(answers,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
