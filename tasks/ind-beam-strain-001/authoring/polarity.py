"""Select the cleaner polarity by predicting held-out sensor columns.

With no arguments use only the public optical files. Pass the source directory
for an additional camera placement and comparison with both strain bridges.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.io import loadmat
from numpy.polynomial.polynomial import polyvander2d

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK/'solution'))
import compute as m


def event_lists(data):
    frames, matrix = data
    result = {}
    for tag, channel in [('rising', 0), ('falling', 2)]:
        j, row, col = np.nonzero(frames[:, :, :, channel])
        x,y = (polyvander2d((col-120)/120, (row-24)/24, (6,3)) @ matrix * .001).T
        ok = (x >= 0) & (x <= m.L) & (abs(y)<.024)
        result[tag] = ((j[ok]+.5)/2000, x[ok], y[ok], col[ok])
    return result


def column_errors(t, x, y, col):
    keep = abs(y)<.021
    t,x,y,col = t[keep],x[keep],y[keep],col[keep]
    dyn = (m.shapes(x).T[:, :, None] * m.basis(t)).reshape(-1, 4)
    design = np.column_stack((np.ones(len(t)), x, x*x, x**3, dyn))
    errors = []
    for k in range(4):
        test = col % 4 == k
        fit = np.linalg.lstsq(design[~test], y[~test], rcond=None)[0]
        errors.append(round(1000*float(np.median(abs(y[test]-design[test]@fit))), 5))
    return errors


def cubic(events, position):
    # Best generic setting in controls.json, repeated without changing its span.
    t,x,y,_ = events
    ok = abs(x-position)<.24
    u = (x[ok]-position)/.24
    poly = np.polynomial.polynomial.polyvander(u,3)
    basis = np.column_stack((np.ones(len(u)), m.basis(t[ok]).reshape(-1,4)))
    design = (poly[:,:,None]*basis[:,None,:]).reshape(len(u),-1)
    coeff = np.linalg.lstsq(design,y[ok],rcond=None)[0].reshape(-1,5)
    return m.feature(coeff[2,1:].reshape(2,2)*1000/.24**2)


def optical(data):
    events = event_lists(data)
    cv = {key:column_errors(*v) for key,v in events.items()}
    choice = min(cv, key=lambda k:np.median(cv[k]))
    events['both'] = tuple(map(np.concatenate,zip(*events.values())))
    output = {}
    for key,(t,x,y,col) in events.items():
        modes = m.estimate((t,x,y))
        output[key] = {}
        for station, location in [('SG1',.2343), ('SG2',.0442)]:
            output[key][station] = m.feature(m.at_gauge(modes,location=location)).tolist()
    output['cubic_rising'] = {tag:cubic(events['rising'], position).tolist()
                              for tag,position in [('SG1',.2343),('SG2',.0442)]}
    return dict(held_column_median_abs_mm=cv, selected=choice, predictions=output)


def other_camera(root, manifest):
    from contextlib import redirect_stdout
    from rebuild import optics
    for name, digest in manifest.items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    directory = root/'event_data_25032019/test1b'
    e = np.loadtxt(directory/'events.txt')
    raw = loadmat(directory/'events_worldPoints_test1b.mat', simplify_cells=True)
    u, x, t = raw['x_'], raw['u_'], raw['t']
    pick = ((t>=6.7)&(t<=8)&(u>=-.005)&(u<=.04)&(x>=-.1)&(x<=.4)&(e[:,3]==1))
    origin = (u[pick].max()+u[pick].min())*.5-.005
    raw['x_'],raw['u_'] = u+.096-origin, x+.235-(.315+.1062)
    with redirect_stdout(sys.stderr):
        matrix = optics(e,raw)
    t,x,y,p = e.T
    keep = (t>=6.7)&(t<7.2)&(y>=56)&(y<104)
    j = np.floor((t[keep]-6.7)*2000+1e-7).astype(int)
    frames = np.zeros((1000,48,240,3), np.uint8)
    frames[j, y[keep].astype(int)-56, x[keep].astype(int), 2-2*p[keep].astype(int)] = 1
    return frames, matrix.reshape(-1,2)


if __name__ == '__main__':
    public = optical(m.read(TASK/'environment/assets'))
    if len(sys.argv) == 1:
        print(json.dumps(public,indent=2))
    else:
        rows = json.loads(Path(__file__).with_name('transfer.json').read_text())
        other = optical(other_camera(Path(sys.argv[1]),rows[1]['sha256']))
        for pred,row in zip([public,other],rows):
            pred['source'] = row['source']
            pred['relative_errors'] = {}
            for key, estimates in pred['predictions'].items():
                scores = {}
                for station, value in estimates.items():
                    ref = np.asarray(row[station]['gauge'])
                    if key == 'rising':
                        np.testing.assert_allclose(value, row[station]['optical'], atol=1e-6)
                    scores[station] = round(float(np.linalg.norm(value-ref)/np.linalg.norm(ref)),6)
                pred['relative_errors'][key] = scores
        print(json.dumps([public,other],indent=2))
