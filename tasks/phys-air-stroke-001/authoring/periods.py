"""Full-cycle and half-cycle checks, including the two individual repeats."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from rebuild import FILES
from transfer import ROOT, SOURCES, from_cache, symmetric_velocity


def extract(root, cache):
    import h5py
    cache.mkdir(exist_ok=True, parents=True)
    scans = [('released'+key, *info) for key,info in FILES.items()] + SOURCES
    for code, name, checksum in scans:
        file = root/name
        if hashlib.md5(file.read_bytes()).hexdigest() != checksum:
            raise ValueError(name)
        with h5py.File(file,'r') as data:
            assert data['fs'][0,0] == 125000
            p = data['measurementLocations'][...].T * 1000
            crossing = data['ref'][...] > -.09
            y = data['y'][...].astype('f')
        start = np.argmax(crossing, axis=1)
        missing = np.argwhere(~crossing.any(axis=1))
        indices = start[:,None,:] + np.arange(22500)[None,:,None]
        wave = np.take_along_axis(y, indices, axis=1)
        for j in range(2):
            np.savez(cache/f'{code}{j}.npz', points=p, wave=wave[j], missing=missing)
        if not code.startswith('released'):
            np.savez(cache/f'{code}.npz', points=p, wave=wave.mean(0), missing=missing)


def estimate(data):
    from compute import traverse
    result = [traverse(*field) for field in data]
    odd = result[0][1] * result[1][1]
    (a, lo), (b, lo2) = [symmetric_velocity(*series) for series in data]
    ids = np.arange(len(a)//2)
    ids = ids[ids/2 >= max(lo, lo2)]
    even = a[2*ids] * b[2*ids]
    return dict(speeds=[round(float(r[0]),4) for r in result],
                lateral_hz=float(odd.argmax()/2),
                symmetric_hz=float(ids[even.argmax()]/2))


def public():
    sys.path.insert(0,str(ROOT/'solution'))
    from compute import read
    return estimate([read(ROOT/'environment/assets', k) for k in 'AB'])


def run(cache):
    sys.path.insert(0,str(ROOT/'solution'))
    from compute import read
    answer = {}
    for pair in ['released','reverse','slow']:
        for rep in ['', '0', '1']:
            scans = []
            for key in 'AB':
                if pair == 'released' and rep == '':
                    scans.append(read(ROOT/'environment/assets', key))
                else:
                    scans.append(from_cache(cache/f'{pair}{key}{rep}.npz')[0])
            answer[pair + ('_rep'+rep if rep else '_mean')] = estimate(scans)
    return answer


if __name__ == '__main__':
    if len(sys.argv) == 3:
        extract(Path(sys.argv[1]),Path(sys.argv[2]))
    elif len(sys.argv) == 2:
        print(json.dumps(run(Path(sys.argv[1])), indent=2))
    else:
        print(json.dumps(public(), indent=2))
