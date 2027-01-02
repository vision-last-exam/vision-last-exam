"""Compare a signed wave estimate with the total curvature energy on the same disks."""
from pathlib import Path
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'solution'))
from compute import scans, ranked

OPTICS = [(d,lo,hi) for d in (3,4,5,6,7) for lo,hi in ((7,12),(9,14),(12,17))]


def estimates(movie):
    y,x = np.indices((45,45))
    r = np.hypot(y-22,x-22.5)
    freq = np.fft.rfftfreq(movie.shape[1],.00078125)
    z = np.fft.rfft(movie.astype(float),axis=1,norm='ortho')
    center = z[:,:,1:-1,1:-1]
    lap = 4*center-z[:,:,2:,1:-1]-z[:,:,:-2,1:-1]-z[:,:,1:-1,2:]-z[:,:,1:-1,:-2]
    scale = np.where((freq>0)&(freq<freq.max()), 2., 1.)[None,:,None,None]
    measures = [abs(center)**2, (center.conj()*lap).real, abs(lap)**2]
    def rank(band):
        p,h,q = [((field*scale)[:,band]).sum(1) for field in measures]
        def value(field, mask):
            return field[:,mask].sum(1)/p[:,mask].sum(1)
        results = []
        for field in [h,q]:
            scores = [value(field,r<d) / value(field,(r>lo)&(r<hi)) for d,lo,hi in OPTICS]
            results.append([''.join(ranked(a)) for a in scores])
        return {'signed_desc':results[0],'energy_desc':results[1]}
    return {'all':rank(freq>=0), 'band':rank((freq>=15)&(freq<100))}


def report(v):
    sets = {'full':estimates(v), 'direct_200us':estimates(v[:,:256])}
    for j,u in enumerate(np.split(v,2,axis=1)):
        sets[f'half_{j}'] = estimates(u*np.hanning(u.shape[1])[None,:,None,None])
    gold = ''.join(json.loads((ROOT/'tests/gt.json').read_text())['order'])
    for pair in sets.values():
        for group in pair.values():
            group['hits'] = {k:dict(desc=a.count(gold),asc=a.count(gold[::-1])) for k,a in group.items()}
    return dict(geometry=OPTICS, results=sets)


if __name__ == '__main__':
    print(json.dumps(report(scans(ROOT/'environment/assets')), indent=2))
