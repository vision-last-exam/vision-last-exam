"""Rebuild the mechanical reference from the released experiment's acquisition log."""
from decimal import Decimal
from pathlib import Path
import csv
import hashlib
import json
import sys

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'solution'))
import solver


def raw(directory, item, region):
    f = directory/item["member"]
    assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256']
    name = f.stem.split('_')
    assert int(name[-2])==item["row"] and name[-1]=="0"
    x,y,w,h=region
    return cv2.imread(str(f),cv2.IMREAD_UNCHANGED)[y:y+h,x:x+w]


def verify(directory):
    listing=json.loads((HERE/'source.json').read_text())
    f=directory/listing['force_log']
    assert hashlib.sha256(f.read_bytes()).hexdigest()==listing['log_sha256']
    with f.open(encoding='utf-8-sig') as handle:
        rows={int(r['Image name'].split('_')[-1]):r for r in csv.DictReader(handle,delimiter='\t')}
    def readings(i):
        r=rows[i]
        return Decimal(r['ai0'])*1000,Decimal(r['ai1'])
    frames=[]
    samples=[]
    for name,details in listing['row_keys'].items():
        crop=raw(directory,details,listing['crop_xywh'])
        shown=cv2.imread(str(ROOT/'environment/assets'/name),cv2.IMREAD_UNCHANGED)
        assert np.array_equal(crop,shown)
        if name.startswith('view'):
            samples.append(readings(details['row']))
        elif name=='cal.png':
            assert readings(details['row'])==(Decimal('134.452'),Decimal('6.133692'))
        else:
            assert name=='closed.png'
        frames.append(crop)
    assert len(samples)==23 and all(a[1]<b[1] for a,b in zip(samples,samples[1:]))
    W=sum((b[1]-a[1])*(b[0]+a[0])/2 for a,b in zip(samples,samples[1:]))
    F=samples[-1][0]
    truth=json.loads((ROOT/'tests/gt.json').read_text(),parse_float=Decimal)
    assert abs(W-truth['work_mJ'])<Decimal('1e-9') and F==truth['end_N']
    checks=listing["holdout"]
    probe=[raw(directory,a,listing['crop_xywh']) for a in checks]
    _,gap,forces=solver.report(solver.measurements(frames[:2]+probe))
    ref=np.asarray([readings(a['row']) for a in checks],float)
    A=np.column_stack((forces[1:],gap[1:]))
    print(json.dumps(dict(verified=len(frames),work_mJ=str(W),end_N=str(F),
                          holdout_indices=[a['row'] for a in checks],
                          max_abs_force_N=float(np.max(abs(A[:,0]-ref[:,0]))),
                          max_abs_opening_mm=float(np.max(abs(A[:,1]-ref[:,1]))),
                          rms_force_N=float(np.mean((A[:,0]-ref[:,0])**2)**.5),
                          load_path=[[float(f),float(d)] for f,d in samples]),indent=2))


if __name__=='__main__':
    verify(Path(sys.argv[1]))
