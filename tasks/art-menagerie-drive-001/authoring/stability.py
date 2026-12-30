"""Pixel and marker perturbations without looking at the source log."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import *

reference=np.load(Path(sys.argv[2])/'observations.npz')
names=json.loads((Path(__file__).resolve().parents[1]/'solution/visual.json').read_text())
old,new,H,M=decode(Path(sys.argv[1]))
for dx,dy in [(1,0),(0,1),(0,0)]:
    pair=[]
    for side,raw in enumerate((old,new)):
        tiles=np.roll(raw,(dx,dy),(2,1))
        if (dx,dy)==(0,0):
            rng=np.random.default_rng(31)
            tiles=np.clip(tiles.astype(np.int16)+rng.integers(-1,2,size=tiles.shape,dtype=np.int16),0,255).astype(np.uint8)
        gs,priors=[],[]
        for i in (2*side,2*side+1):
            g=graph(similarities(tiles,i))
            labels=names[str(i)]
            obs=[(j,k) for k,name in enumerate(sorted(labels)) for j in labels[name]]
            gs.append(g)
            priors.append(solve(g,obs))
        X,_=joint(gs,priors)
        baseline=reference[['old','new'][side]]
        q=32*X[0]+X[1]
        pair.append(q)
        print('changed locations',np.flatnonzero(q!=baseline))
        print(dx,dy,side,'changes from original',sum(32*X[0]+X[1]!=baseline),flush=True)
    w=np.empty(1024,int)
    w[pair[1]]=2+M
    print('Signed activity',np.diff(w[pair[0]]@H),flush=True)
