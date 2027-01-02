"""Recheck the unmodified modal reconstruction on Test 1b and on the other gauge."""
import hashlib
import sys
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'solution'))
import compute
from rebuild import optics

def record(path, name):
    other = name=='test1b'
    start, stop, offset = (6.7, 8.0, 1.460) if other else (16.5, 18., 9.155)
    folder = path/'event_data_25032019'/name
    files = [folder/'events.txt', folder/('events_worldPoints_'+name+'.mat'),
             path/'sensor data'/(name+'.txt'), path/('main_run_'+name+'_new.m'),
             path/'strain_comp.m']
    e = np.loadtxt(files[0])
    raw = loadmat(files[1], simplify_cells=True)
    if other:
        # Convert the original camera coordinates to the Test 1b origin from the paper code.
        u, x, t = raw['x_'], raw['u_'], raw['t']
        pick = (t>=start)&(t<=stop)&(u>=-.005)&(u<=.04)&(x>=-.1)&(x<=.4)&(e[:,3]==1)
        y0 = (u[pick].max()+u[pick].min())*.5-.005
        raw['x_'] = u+.096-y0
        raw['u_'] = x+.235-(.315+.1062)
    mat = optics(e,raw)
    t, x, y, sign = e.T
    mask = (t>=start)&(t<start+.5)&(y>=56)&(y<104)&(sign==1)
    ix = np.floor((t[mask]-start)*2000+1e-7).astype(int)
    a = np.zeros((1000,48,240,1),np.uint8)
    a[ix,y[mask].astype(int)-56,x[mask].astype(int),0]=1
    assert a.sum()==mask.sum()
    modes = compute.estimate(compute.points((a,mat.reshape(-1,2))))
    out = {'source':name, 'start_s':start,'offset_s':offset,'rising_events':int(mask.sum()),
           'sha256':{s.relative_to(path).as_posix():hashlib.sha256(s.read_bytes()).hexdigest()for s in files}}
    data = np.loadtxt(files[2],skiprows=23,usecols=range(5))
    for label, col, station in [('SG1',4,.2343), ('SG2',3,.0442)]:
        pred = compute.feature(compute.at_gauge(modes,location=station))
        first = round(2000 * (start - offset))
        sample = data[first:first+1000]
        time = sample[:, 0] - start + offset
        np.testing.assert_allclose(time, np.arange(1000)/2000, atol=1e-8)
        basis = compute.basis(time).reshape(len(time), 4)
        design = np.column_stack((np.ones(len(time)), time, basis))
        coeff = np.linalg.lstsq(design, sample[:, col]*2e6, rcond=None)[0]
        measured = compute.feature(coeff[2:].reshape(2, 2))
        err = np.linalg.norm(pred-measured)/np.linalg.norm(measured)
        out[label] = {'station_mm':station*1000,'optical':pred.tolist(),'gauge':measured.tolist(),
                      'relative_error':float(err),'within_25_percent':bool(err <= .25)}
    return out

if __name__ == '__main__':
    r = [record(Path(sys.argv[1]), k) for k in ('test2b', 'test1b')]
    expected = json.loads(Path(__file__).with_name("transfer.json").read_text())
    for a, b in zip(r, expected, strict=True):
        assert a["sha256"] == b["sha256"]
        for key in ("SG1", "SG2"):
            for field in ("optical", "gauge", "relative_error"):
                np.testing.assert_allclose(a[key][field], b[key][field], atol=1e-6)
            print(a["source"], key, f'{100*a[key]["relative_error"]:.2f}%')
