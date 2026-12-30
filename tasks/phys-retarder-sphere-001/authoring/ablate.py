"""Construct all hypotheses after removal of two diagnostic cues."""
from pathlib import Path
from itertools import combinations
import sys,json,numpy as np
import bench

def check(root):
    raw=json.loads((root/'build.json').read_text())
    source=bench.record(raw)
    amp=abs(source[:-1]-.5)
    total=source[-1,:,:2].sum(axis=1)
    succeeded=conserved=0
    # A half-wave plate on the diagonal flips Q and V while leaving U fixed.
    flip=bench.coatings['11']
    mirror={}
    for key,mat in bench.coatings.items():
        mirror[key]=next(k for k,m in bench.coatings.items() if abs(np.vdot(m,flip@mat))>1.99999)
    for alt in combinations(range(1,13),3):
        trial=dict(raw,stalled=alt)
        test=bench.record(trial)
        conserved+=int(np.allclose(test[-1,:,:2].sum(axis=1),total))
        pose=np.eye(3)
        for p in raw['pulses'][:40-raw['delay'][-1]-int(12 in alt)]:
            pose=bench.turn(bench.poles[p])@pose
        lab=(bench.rays@pose.T@bench.rays.T).argmax(axis=1)
        plate=list(raw['windows'][-1])
        for j,r in enumerate(lab):
            if abs(test[-1,r,0]-source[-1,r,0])>.01:
                plate[j]=mirror[plate[j]]
        trial['windows']=raw['windows'][:-1]+[plate]
        new=bench.record(trial)
        succeeded+=int(np.allclose(amp,abs(new[:-1]-.5)) and np.allclose(source[-1],new[-1]))
    print(root,'without final analyzer',conserved,'unsigned calibration',succeeded)
    assert succeeded==conserved==220
if __name__=='__main__':
    for name in sys.argv[1:]: check(Path(name))
