"""Verify files, robustness, and privileged single-channel controls. NOT the solver."""
from pathlib import Path
import hashlib
import itertools
import json
import runpy
import sys

import cv2
import numpy as np

here = Path(__file__).resolve().parent
root = here.parent
assets = root/'environment/assets'
gt = json.loads((root/'tests/gt.json').read_text())
records = json.loads((here/'records.json').read_text())['cases']
ref = runpy.run_path(str(here/'reference_solver.py'))
turn = runpy.run_path(str(here/'build.py'))['transform']
refs = {p.stem:ref['read'](p)[0,::32]/65535 for p in (assets/'references').glob('*.png')}


def audit_png(path, detector):
    raw = path.read_bytes()
    i = 8
    chunks = []
    while i<len(raw):
        chunks.append(raw[i+4:i+8])
        i += 12 + int.from_bytes(raw[i:i+4],'big')
    assert i == len(raw) and set(chunks)=={b'IHDR',b'IDAT',b'IEND'}
    im = ref['read'](path)
    assert np.array_equal(im,im[::2,::2].repeat(2,0).repeat(2,1))
    for scale in (255/65535,255/im.max()):
        img = cv2.cvtColor(np.rint(im*scale).astype('uint8'),cv2.COLOR_GRAY2BGR)
        assert detector.detect(img)[1] is None, path
    return hashlib.sha256(raw).hexdigest()


def control(data, truth, band, normalized=False):
    # Grant exact junction and unordered tool IDs, but not which ink goes where.
    x,y = (np.array(truth['junction_xy'])-.5)/2
    yy,xx = np.indices(data.shape[1:])
    mask = [(np.abs(yy-y)<14) & (np.abs(xx-63.5)>36),
            (np.abs(xx-x)<14) & (np.abs(yy-63.5)>36),
            (xx-x)**2+(yy-y)**2<=13**2]
    tic = data.sum(0)
    image = tic if band is None else data[band]
    values = [image[m].sum()/tic[m].sum() if normalized else image[m].mean() for m in mask]
    # TIC references have equal integrated fraction: break ties in stem order.
    tools = sorted(truth['instruments'])
    if band is not None:
        tools.sort(key=lambda i:refs[i][band])
    if values[0]>values[1]:
        tools.reverse()
    upper = tools[int(abs(values[0]-values[2])>abs(values[1]-values[2]))]
    return [int(tools==truth['instruments']),int(upper==truth['upper_instrument'])]


def main(model):
    detector = cv2.FaceDetectorYN.create(str(model),'',(256,256),.60,.30,5000)
    paths = sorted(assets.rglob('*.png'))
    hashes = {str(p.relative_to(assets)):audit_png(p,detector) for p in paths}
    assert len(hashes)==88
    report = dict(bytes=sum(p.stat().st_size for p in paths),faces=0,sha256=hashes)
    results = {}
    controls = {}
    for name,truth in gt.items():
        data = ref['stack'](assets/name)
        assert data.sum()==records[name]['events']
        pred,details = ref['estimate'](data,refs)
        dist = np.linalg.norm(np.subtract(pred['junction_xy'],truth['junction_xy']))
        assert dist<=18 and pred['instruments']==truth['instruments']
        weights = []
        for radius in range(10,18):
            ans,diag = ref['estimate'](data,refs,radius)
            assert ans['upper_instrument']==truth['upper_instrument']
            weights.append(diag[-1])
        for k in range(8):
            ans,_ = ref['estimate'](turn(data,k),refs)
            assert ans['upper_instrument']==truth['upper_instrument']
            assert ans['instruments']==truth['instruments'][::-1 if k%2 else 1]
            x,y = truth['junction_xy']
            if k>=4:
                x = 255-x
            for _ in range(k%4):
                x,y = y,255-x
            assert np.linalg.norm(np.subtract(ans['junction_xy'],[x,y]))<=18
        costs = details[0]
        results[name] = dict(error=dist, assignment_gap=costs[1][0]-costs[0][0],
                             horizontal_weight=weights, d4_passes=8)
        for band,normalized in [(None,False),*itertools.product(range(8),(False,True))]:
            label = 'TIC' if band is None else f'band_{band+1}'+('/TIC' if normalized else '')
            controls.setdefault(label,{})[name] = control(data,truth,band,normalized)
    report.update(results=results,controls=controls)
    print('bytes',report['bytes'],'YuNet 0, total D4 passes',8*len(gt))
    print('minimum assignment gap',min(r['assignment_gap'] for r in results.values()))
    for label,table in controls.items():
        hits = np.array(list(table.values()))
        bp = np.array([table[k] for k,v in records.items() if v['code'] in (2012078,2012079)])
        print(label,'pairs,upper',hits.sum(0), 'joint',hits.prod(1).sum(),'BP1/BP4',bp.sum(0),'joint',bp.prod(1).sum())
        assert not hits.all()
    return report


if __name__=='__main__':
    result = main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open('x') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
