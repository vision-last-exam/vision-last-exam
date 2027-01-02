"""Compare the same broadband sharpness rule across independent excitations."""
from pathlib import Path
import sys
import json

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TASK/'solution'))
from compute import ranked, scans, wavenumber_ratio

def check(vel, dt):
    v = np.asarray(vel,dtype=np.float64)
    y,x = np.indices(v.shape[2:])
    r = np.hypot(y-23,x-23.5)
    lap = 4*v-np.roll(v,1,2)-np.roll(v,-1,2)-np.roll(v,1,3)-np.roll(v,-1,3)
    den = np.sum(v*v,1)
    num = np.sum(lap*lap,1)
    def feature(mask):
        return num[:,mask].sum(1)/den[:,mask].sum(1)
    def order(w):
        return ''.join(ranked(w))
    rows = []
    for radius in (3,4,5,6,7):
        for lo,hi in ((7,12),(9,14),(12,17)):
            s = feature(r<radius) / feature((r>lo)&(r<hi))
            rows.append({'radius':radius,'annulus':[lo,hi],'normalized_curvature_ascending':order(-s),
                         'ratio_A_to_D':s.round(6).tolist()})
    return {'windows':rows,'fixed_band_descending':order(wavenumber_ratio(v,dt=dt))}

def run(folder):
    root = TASK/'environment/assets'
    out = {'chirp':check(scans(root),.78125)}
    for f in [50,100]:
        with np.load(Path(folder)/f'{f}kHz.npz') as z:
            out[str(f)+'kHz']=check(z['v'],float(z['dt']))
    return out
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))
