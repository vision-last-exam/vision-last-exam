"""Post-trial audit, isolated from the solver. No change to scoring.
python rank_evidence.py TASK_ROOT
Read the four outlined pip counts directly in C20, trick tile 3.
Then compare every disputed printed figure against these visible examples.
"""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import json,csv,sys,itertools
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
base=Path(sys.argv[1]);here=Path(__file__).resolve().parent;img=base/'environment/assets'
centers={'N':(352,171),'E':(555,436),'S':(352,701),'W':(149,436)}
@lru_cache(maxsize=20)
def load(label):return cv.imread(str(img/(label+'.png')),cv.IMREAD_GRAYSCALE)
def crop(pos,who):
    x,y=centers[who];y+=872*(int(pos[-1])-1)
    return load(pos[:-1])[y-150:y+150,x-107:x+107]
def dots(arr,threshold):
    _,_,props,centroids=cv.connectedComponentsWithStats((arr>threshold).astype('uint8'))
    return [[round(x,2),round(y,2)] for (_,_,w,h,area),(x,y) in zip(props[1:],centroids[1:])
            if 11<x<203 and 15<y<285 and 11<=w<=43 and 10<=h<=38 and 60<area<920]
def raw(a):return cv.resize(255-a,None,fx=.35,fy=.35,interpolation=cv.INTER_AREA)
anchor='C203'
points={s:dots(crop(anchor,s),128) for s in centers}
ranks={s:len(x) for s,x in points.items()}
assert list(ranks.values())==[10,8,6,9]
for s,x in points.items():
    assert all(len(dots(crop(anchor,s),k))==len(x) for k in (64,128,192))
def vector(a):return raw(a)
evidence={u:vector(crop(anchor,s))[10:-10,13:-13] for s,u in ranks.items()}
def compare(z):
    return sorted([(float(cv.matchTemplate(vector(z),a,cv.TM_CCOEFF_NORMED).max()),n) for n,a in evidence.items()],reverse=True)
def check(key,seat,n):
    u=crop(key,seat)
    a=compare(u)
    return dict(location=key+seat,expected=n,closed=len(dots(u,128)),best=a[0][1],margin=round(a[0][0]-a[1][0],6),score=round(a[0][0],6))
opening=[check(k,s,n) for k,s,n in [('k014','E',10),('k022','S',8),('k033','S',9)]]
with (here/'ledger.tsv').open() as f:table=list(csv.DictReader(f,delimiter='\t'))
entries=[]
for line in table:
    for s in centers:
        value=line[s]
        if value not in ('H8','H9','HT'):continue
        n={'H8':9,'H9':10,'HT':8}[value]
        entries.append(check(line['Source'],s,n))
assert len(entries)==210
competing=[]
for v in itertools.permutations((8,9,10)):
    # Model labels in N,E,W order on the crucial trick are H9, HT, H8
    rival=dict(zip(('H8','H9','HT'),v))
    wrong=sum(rival[lab]!=ranks[seat] for lab,seat in [('H8','W'),('H9','N'),('HT','E')])
    competing.append([v,wrong])
out=dict(anchor=anchor,counts_NESW=ranks,centers=points,opener=opening,permutations_and_pip_mismatches=competing,
   single_assignment=sum(w==0 for p,w in competing)==1,total=len(entries),closed_matches=sum(x['closed']==x['expected'] for x in entries),
   optical_matches=sum(x['best']==x['expected'] for x in entries),min_margin=min(x['margin'] for x in entries),
   review=[x for x in entries if x['expected']!=x['closed'] or x['expected']!=x['best']])
print(json.dumps(out,indent=2))
