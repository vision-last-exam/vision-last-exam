"""Estimate the individual throws; extract visual contact sheets for semantic inspection."""
from math import cos,acos,pi,sin,sqrt
import cv2
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import sys
cv2.setNumThreads(1)

# Approximate readings from the opening view: prow, pavilion, after, main and fore sails.
WINDOWS=[(1110,598,135,111),(440,578,125,88),
         (471,354,143,166),(717,351,174,212),(953,373,137,179)]
PITCH=np.array([1000,995,1040,1040,1050])
NAMES=['prow','pavilion','aft','main','fore']
TURNS=[(t,r) for t in (-5,-4,-3,3,4,5) for r in (-1,1)]

def index_fraction(x,r):
    # Inverse survey of a full slider stroke. r switches sign on the return.
    a=pi*x
    return (1-cos(a)+r*(2.4-sqrt(2.4**2-sin(a)**2)))/2


def sample(path,which):
    cap=cv2.VideoCapture(str(path))
    if not cap.isOpened(): raise ValueError('film unavailable')
    result={}
    for k in range(max(which)+1):
        if not cap.grab():raise ValueError('short film')
        if k in which:
            ok,frame=cap.retrieve()
            if not ok:raise ValueError('bad frame')
            result[k]=frame
    cap.release()
    return result

def stroke_scores(ref,test,offset,h,jitter=(0,0)):
    x,y,w,z=WINDOWS[h]
    x+=jitter[0];y+=jitter[1]
    temp=ref[y-z//2:y+z//2,x-w//2:x+w//2]
    loc=cv2.matchTemplate(test[y-z//2-39:y+z//2+39],temp,cv2.TM_CCOEFF_NORMED)
    scores=[]
    for n,r in TURNS:
        f=index_fraction(offset/66,r)
        q=x-w//2+round(n*PITCH[h]*f)
        span=round(.35*f*PITCH[h])+2
        scores.append(loc[:,max(0,q-span):max(0,q+span+1)].max(initial=-1))
    return scores

def measure(path,offsets=(6,7,8),jitter=(0,0)):
    # Measure separately both leaving a station and approaching the next stop.
    schedule=[8+i*74 for i in range(6)]
    where={s+e+d*k for s in schedule for e,d in [(0,1),(66,-1)] for k in (0,*offsets)}
    frames={k:cv2.cvtColor(a,cv2.COLOR_BGR2GRAY) for k,a in sample(path,where).items()}
    score=np.array([[[[stroke_scores(frames[s+e],frames[s+e+d*k],k*d,h,jitter)[::d]
                for k in offsets] for d,e in [(1,0),(-1,66)]] for s in schedule] for h in range(5)])
    return score

def candidates(score):
    from itertools import permutations,product
    paths=[[(d*t,r*(-1)**i) for i,t in enumerate(seq)]
           for d,r in product((-1,1),repeat=2)
           for seq in sorted(set(permutations((3,3,4,4,5,5))))]
    ix=np.array([[TURNS.index(a) for a in trial] for trial in paths])
    joint=score.mean((2,3))[:,np.arange(6)[None,:],ix].mean(axis=2)
    return np.array(paths),joint

def register(score):
    paths,joint=candidates(score)
    return paths[np.argmax(joint,axis=1)]

def sightings(turns):
    # At each stroke take the first station, not the shared final one.
    out=[]
    for i,seq in enumerate(turns):
        series=[]
        for b,(q,r) in enumerate(seq):
            for j in range(abs(q)):
                lo,hi=0.,1.
                for _ in range(25):
                    mid=.5*(lo+hi)
                    if index_fraction(mid,r)<j/abs(q):lo=mid
                    else:hi=mid
                at=8+b*74+66*mid
                series.append(at)
        out.append(series)
    return out

def crops(path,turns,directory):
    directory=Path(directory)
    directory.mkdir(exist_ok=True)
    stations=sightings(turns)
    samples={round(t) for line in stations for t in line}
    pages=[452+28*j for j in range(6)]
    frames=sample(path,samples.union(pages))
    for i,(x,y,w,h) in enumerate(WINDOWS):
        board=Image.new('RGB',(6*217,4*233),'#27333f')
        for j,t in enumerate(stations[i]):
            r=round(t)
            roi=frames[r][y-129:y+129,x-129:x+129]
            im=Image.fromarray(roi[:,:,::-1])
            a,b=j%6*217,j//6*233
            board.paste(im.resize((212,212)),(a,b))
            ImageDraw.Draw(board).text((a+2,b+213),f'{NAMES[i]}   visit {j}    f{r}',fill='white')
        board.save(directory/(NAMES[i]+'.png'))
    for j,k in enumerate(pages):
        Image.fromarray(frames[k][:,:,::-1]).save(directory/f'suite{j}.png')

if __name__=='__main__':
    scores=measure(sys.argv[1])
    print(register(scores))
    avg=scores.mean((2,3))
    print('gaps',np.sort(avg,axis=-1)[:,:,-1]-np.sort(avg,axis=-1)[:,:,-2])
    if len(sys.argv)>2:crops(sys.argv[1],register(scores),sys.argv[2])
