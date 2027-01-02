"""Rebuild Test 2b from the extracted experimental directory. No reference solver needed."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from PIL import Image
from scipy.io import loadmat

FILES = {
    'event_data_25032019/test2b/events.txt':
        'eaad9f19f1bd4a8903e2756d53555755213cb813427e4c747cdb9247e3f2c4c3',
    'event_data_25032019/test2b/events_worldPoints_test2b.mat':
        'db25f3a5450d2c1a1acf8b28ef33876d93bd69662a6314694c79809cf2d73366',
    'sensor data/test2b.txt':
        'd6fcd45dfc2e605b6be85ce2c3bcce5d13cfb4026b5631d3aa15a57b1a98366f',
    'strain_comp.m':
        '3f2042e08ec3bb291076a0433a0fd0af4fc8c574996a9337927635d0ce613fb5',
    'main_run_test2b_new.m':
        '209cb22364823ffb8af372d343bb79622c76e8b6a1a2824cb1c982b79527d77f'
}


def gauge(s, offset=9.155):
    # LabVIEW column 5, bridge correction from strain_comp.m
    lo = round(2000*(16.5-offset))
    t = s[lo:lo+1000, 0]+offset-16.5
    y = s[lo:lo+1000, 4]*2e6
    assert len(t)==1000 and np.max(np.abs(t-np.arange(1000)/2000))<1.e-8
    w = 2*np.pi*t[:, None]*[8.2, 51.5]
    x = np.stack((np.cos(w), np.sin(w)), -1).reshape(len(t), 4)
    a, b, c, d = np.linalg.lstsq(np.c_[np.ones(len(t)), t, x], y, rcond=None)[0][2:]
    first = complex(a,-b)
    tau = (-np.angle(first))%(2*np.pi) / (2*np.pi*8.2)
    second = complex(c,-d)*np.exp(2j*np.pi*51.5*tau)
    return np.array([abs(first), second.real, second.imag])


def optics(e, d):
    from numpy.polynomial.polynomial import polyvander2d
    t, x, y, _ = e.T
    np.testing.assert_allclose(t,d['t'])
    # One observation per distinct pixel, irrespective of brightness or time.
    ok = (y>=56) & (y<=103) & (x<=216)
    _, ix = np.unique(240*y[ok]+x[ok], return_index=True)
    k = np.nonzero(ok)[0][ix]
    X = polyvander2d((x[k]-120)/120,(y[k]-80)/24,(6,3))
    Y = np.stack([.235-d['u_'][k], .096-d['x_'][k]], axis=1)*1000
    B = np.linalg.lstsq(X,Y,rcond=None)[0]
    print("Calibration discrepancy, max mm per axis", np.max(abs(X@B-Y),axis=0))
    return B.reshape(7,4,2)


def encode(e, folder):
    t,x,y,p = e.T
    keep = (y>=56) & (y<104) & (t>=16.5) & (t<17.)
    t,x,y,p = e[keep].T
    a = np.zeros((1000,48,240,3),dtype=np.uint8)
    j = np.floor((t-16.5)*2000+1.e-7).astype(int)
    np.add.at(a, (j, y.astype(int)-56, x.astype(int), 2-2*p.astype(int)), 1)
    assert a.max()==1 and a.sum()==keep.sum()
    print("Polarity counts", int(a[:,:,:,0].sum()), int(a[:,:,:,2].sum()))
    for i, block in enumerate(np.split(a,10)):
        tile = block.reshape(10,10,48,240,3).transpose(0,2,1,3,4).reshape(480,2400,3)
        Image.fromarray(tile*255).save(folder/f'E{i:02d}.png',compress_level=5)


def save(f,d):
    f.write_bytes((json.dumps(d,indent=2)+'\n').encode())


def build(source,out):
    names = [source/k for k in FILES]
    for f, digest in zip(names,FILES.values()):
        assert hashlib.sha256(f.read_bytes()).hexdigest()==digest, f
    assets = out/'assets'
    assets.mkdir(exist_ok=True, parents=True)
    e = np.loadtxt(names[0])
    encode(e,assets)
    B = optics(e,loadmat(names[1],simplify_cells=True))
    save(assets/'optics.json',{'x':B[:,:,0].tolist(),'y':B[:,:,1].tolist()})
    s = np.loadtxt(names[2],skiprows=23,usecols=range(5))
    y = gauge(s)
    save(out/'gt.json',{'strain':y.tolist()})
    save(out/'clock.json',[{'offset':i/2000,'strain':gauge(s,i/2000).tolist()}
                          for i in range(18310,18341)])
    print("Measured vector", y)


if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
