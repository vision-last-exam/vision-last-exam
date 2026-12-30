"""Independent checks on the photographed panel list before imaging."""
from pathlib import Path
import json,sys
from collections import defaultdict
root=Path(sys.argv[1])
job=json.loads((root/'fabric.json').read_text())
gt=json.loads((root/'gt.json').read_text())
mate={}
pieces={}
for unit in job['units']:
    loc=unit['original']
    s=unit['north']
    for j,e in enumerate(unit['sides']):
        port=4*loc+(s+j)%4
        pieces[port]=e
        if j==0 or j==unit['center']:
            mate[port]=loc*2
        else:
            mate[port]=loc*2+1
assert len(mate)==384
parent=list(range(192))
def find(x):
    if parent[x]!=x:parent[x]=find(parent[x])
    return parent[x]
def matching(edge):
    d={}
    for x,y in edge:
        d[x]=y
        d[y]=x
    assert len(d)==12
    return d
free=[]
seams=0
for q in range(384):
    i,j=divmod(q,4)
    row,col=divmod(i,12)
    if (row==0 and j==0) or (row==7 and j==2):
        assert pieces[q] is None
        free.append(mate[q])
    elif j in (1,2):
        p=(row*12+(col+1)%12)*4+3 if j==1 else (i+12)*4
        parent[find(mate[q])]=find(mate[p])
        left=matching(pieces[q])
        right=matching(pieces[p])
        for start in range(12):
            curr=start
            for k in range(4):
                curr=11-right[11-curr] if k%2 else left[curr]
                assert (curr==start)==(k==3)
        seams+=1
assert seams==180 and len(free)==24
groups=defaultdict(int)
for j in range(192):groups[find(j)]+=1
ends={find(x) for x in free}
out={k:sorted(n for i,n in groups.items() if (i in ends)==(k=='open')) for k in ['closed','open']}
assert out==gt
assert len(job['ring_log'])==540
print("Verified all 180 seam relations and draw lengths by union-find from displayed panels.")
