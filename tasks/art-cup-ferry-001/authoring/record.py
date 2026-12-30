"""Log ideal actuators and observations in physical units before photographing."""
import numpy as np
from damp import integrate
import json, hashlib, sys
from pathlib import Path

# Distances in berth pitches. One unit of mass is a brass insert.
# Vertical springs with individual stiffness k at (+/- 3, +/- 3), opposite pairs equal.
RAILS=[(x,y) for y in range(-2,3) for x in range(-2,3)]
SUPPORTS=[(x,y,2.35 if x*y>0 else 1.75) for x in (-3,3) for y in (-3,3)]
STIFF=sum(k*np.outer([x,y],[x,y]) for x,y,k in SUPPORTS)
XYZ=np.array([[x-2.5,y-2.5] for y in range(6) for x in range(6)])
CASES={'trial':65061,'transfer':65062,'show':65063}
T=16
HOLD=16
def sample(rng):
    vertical,offset=rng.integers(0,2,size=2)
    starts=rng.integers(0,2,size=3-offset)
    wheels=[]
    for j,b in enumerate(starts):
        row=int(offset)+j*2
        for col in range(int(b),5,2):
            x,y=(row,col) if vertical else (col,row)
            wheels.append([x-2,y-2,int(2*rng.integers(2)-1)])
    return wheels

def record(case):
    rng=np.random.default_rng(CASES[case])
    heavy=rng.choice(36,8,replace=False)
    schedule=[sample(rng) for t in range(24)]
    out={'name':case,'loads':heavy.tolist(),'strokes':schedule,'stops':[],'frames':[]}
    # Kinematic positions refer to the identity order at launch throughout.
    def emit(p,weights,mode,stroke=-1,t=-1):
        m=np.sum(p[weights],axis=0)
        slope=np.linalg.solve(STIFF,-m)
        assert slope@slope<.3
        out['frames'].append(dict(coords=p.round(9).tolist(),mode=mode,stroke=stroke,t=t,
            moment=m.round(9).tolist(),live=weights.tolist(),brass=weights.tolist() if mode==1 else []))
    empty=np.array([],int)
    for i in range(16): emit(XYZ,empty,0)
    for a in range(2):
        for sign in [-1,1]:
            inds=np.where((XYZ[:,a]*sign>2) | ((XYZ[:,a]*sign>1)&(abs(XYZ[:,1-a])==.5)))[0]
            for i in range(8): emit(XYZ,inds,1)
    p=XYZ.copy()
    for i in range(16): emit(p,empty,2)
    for i in range(8): emit(p,heavy,3)
    for st,w in enumerate(schedule):
        for j in range(T):
            q=p.copy()
            u=min(1,j/12)
            angle=np.pi*.5*u*u*(3-2*u)
            for x,y,s in w:
                c=np.array((x,y))
                use=np.linalg.norm(p-c,axis=1)<.8
                assert use.sum()==4
                co,si=np.cos(angle),np.sin(angle)*s
                q[use]=(p[use]-c)@np.array([[co,si],[-si,co]])+c
            emit(q,heavy,3,st,j)
        p=q.round(1)
        at=((p[:,1]+2.5)*6+p[:,0]+2.5).astype(int)
        assert sorted(at)==list(range(36))
        out['stops'].append(at.tolist())
        if st==11:
            for i in range(HOLD): emit(p,heavy,3)
    integrate(out["frames"],STIFF)
    data=json.dumps(out,separators=(',',':'))
    path=Path(case+'.json')
    path.write_text(data)
    print(path,hashlib.sha256(data.encode()).hexdigest(),len(out['frames']))
    gt={'loaded':sorted((np.array(out['stops'][11])[heavy]+1).tolist())}
    print(gt)
    if case=='show':
        Path('gt.json').write_text(json.dumps(gt)+'\n')

if __name__=='__main__': record(sys.argv[1])
