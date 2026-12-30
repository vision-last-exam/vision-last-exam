"""After imaging only. Reconcile the optical solution with the separate log.
Run on either control or the scored film. Records use zero-based indexing.
"""
import sys
from pathlib import Path
import json
import random
import numpy as np
import cv2
from scipy.optimize import linear_sum_assignment
from itertools import combinations

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import scan, subjects, align, channel_samples, cuts, architecture
from mechanism import frame, inventory, solve


def read_slots(board,x,y):
    x=x%72
    i=y//3*24+x//3
    j=y%3*3+x%3
    return i,j,board[i][j]

def first_block(board,path):
    x,y=0,23
    step={'U':(0,-1),'D':(0,1),'R':(1,0),'L':(-1,0)}
    for k,m in enumerate(path):
        for shift in [0,36]:
            i,j,p=read_slots(board,x+shift,y)
            if m not in p:
                return k,m,i,j
        dx,dy=step[m]
        x,y=(x+dx)%72,y+dy
        if y<0: break
    return None

def probe_index(node,m):
    row,col=divmod(node,3)
    if m in 'UD':
        return 8*col+2*(row+(m=='D'))
    return 8*row+2*(col+(m=='R'))+1

def controls(path,record):
    study,views=scan(path)
    poses=align(views)
    faces=views[4]
    old,new=subjects(study,faces)
    score=lambda xy,x=0,y=0:sum(channel_samples(views,xy,t,x,y) for t in (-1,1))*.5
    s=score(poses)
    parts=cuts(s<130)
    stats={}
    arrangements=list(inventory(old,new,parts,stats=stats))
    print('Singletons before branching, final assemblies',stats,len(arrangements))
    order=arrangements[0]
    board=[parts[i] for i in order]
    answer=solve(board)
    # Compare only after reconstructing from pixels.
    d=json.loads(Path(record).read_text())
    tray=d['tray']
    target=[(f//12,f//3%4+1,f%3+1) for f in d['subjects']]
    assert old==target and new==[target[i] for i in tray]
    assert [[''.join(sorted(s)) for s in p] for p in board]==d['parts'] and [tray[i] for i in order]==list(range(192))
    assert answer==d['stroke'] and len(arrangements)==1
    def setting(i):
        r=random.Random(d['seed']*9203+i)
        return r.uniform(25,43), r.uniform(23,37)
    print('Max unsigned angle errors',np.max(abs(np.column_stack(poses)-[setting(i) for i in range(192)]),axis=0))
    for o,images in [(True,study),(False,faces[:,32:288,32:288])]:
        features=[architecture(img,o) for img in images]
        bands=[[a[3] for a in features if a[1]==j] for j in (1,2,3,4)]
        print('Highest eave response ranges',o,[(int(min(t)),int(max(t))) for t in bands])
    print('Pigment cutoff changes',[(k,sum(a!=b for x,y in zip((old,new),subjects(study,faces,k))
          for a,b in zip(x,y))) for k in [-8,-4,4,8]])
    for x,y in [(0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1)]:
        z=score(poses,x,y)
        print('Probe shift, max deep/min shallow',x,y,round(z[s<130].max(),2),round(z[s>=130].min(),2))
    fixed=score((36,30))
    print('Fixed gimbal misreads',np.count_nonzero((s<130)!=(fixed<130)),'of',s.size)
    for side in [1,-1]:
        z=channel_samples(views,poses,side)
        print('One side given dual-view pose, misreads',side,np.count_nonzero((s<130)!=(z<130)))
    def thumbnail(images):
        pix=np.stack([cv2.resize(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY),(40,40),
                      interpolation=cv2.INTER_AREA).astype(float).ravel() for i in images])
        return (pix-pix.mean(axis=1,keepdims=True))/pix.std(axis=1,keepdims=True)
    sim=thumbnail(study)@thumbnail(faces[:,32:288,32:288]).T
    for mode in (sim,-sim,abs(sim)):
        perm=linear_sum_assignment(-mode)[1]
        print('Direct NCC, correct subjects and pieces',sum(x==new[j] for x,j in zip(old,perm)),
              sum(i==j for i,j in zip(order,perm)))
    print('Prose/metadata straight lift',answer=='U'*24,'first blockage',first_block(board,'U'*24))
    # All rotations keep channels and contacts but strip the archive datum.
    rotated=[[board[i//24*24+(i+k)%24] for i in range(192)] for k in range(24)]
    options={solve(b) for b in rotated}
    print('Distinct strokes among 24 rotations without datum',len(options))
    # Count all cross-subject two-panel interchanges preserving every seam.
    same=[(i,j) for i,j in combinations(range(192),2) if frame(board[i])==frame(board[j])]
    other=[]
    for i,j in same:
        b=board.copy()
        b[i],b[j]=b[j],b[i]
        route=solve(b)
        if route and route!=answer:
            other.append((sum(a!=c for a,c in zip(old[i],old[j])),i,j,len(route),first_block(board,route)))
    print('Equal-edge swaps, route-changing feasible swaps',len(same),len(other))
    if other:
        _,i,j,length,stop=min(other)
        print('Competing swap, archive indices and subjects',i,old[i],j,old[j],'tray',order[i],order[j],
              'length',length,'blocked',stop)
    # Drop only one architectural condition at a time. Exhaust the remaining problems.
    for k in range(3):
        coarse=lambda xs:[f[:k]+f[k+1:] for f in xs]
        sols=list(inventory(coarse(old),coarse(new),parts))
        moves={solve([parts[j] for j in a]) for a in sols}
        print('Without condition, assemblies, distinct exits',k,len(sols),len(moves-{None}))
    solo=solve(board,False)
    k,m,i,j=first_block(board,solo)
    print('Stroke lengths, two and one',len(answer),len(solo))
    print('One-lug blocked at step',k,m,'archive',i,'tray',order[i],'local node',j,'probe',
          probe_index(j,m),'G',round(s[order[i],probe_index(j,m)],2))
    walked=set()
    x,y=0,23
    step={'U':(0,-1),'D':(0,1),'R':(1,0),'L':(-1,0)}
    for m in answer:
        for off in [0,36]:
            walked.add(read_slots(board,x+off,y)[0])
        dx,dy=step[m]
        x,y=x+dx,y+dy
    print('Sectors occupied during the stroke',len(walked))

if __name__=='__main__':
    controls(*sys.argv[1:])
