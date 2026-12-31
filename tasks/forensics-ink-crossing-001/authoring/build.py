"""Author-only conversion. Usage: python -I build.py data.zip NEW_DIRECTORY"""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import cv2
import numpy as np


WINDOWS = [
    [(2276, 2297), (2815, 2834), (3318, 3350), (6210, 6270),
     (6330, 6390), (7055, 7110), (7640, 7700)],
    [(1141, 1158), (1725, 1755), (1788, 1868), (2024, 2050),
     (3180, 3218), (3520, 3550), (3800, 5200)],
]
# ELOG, native left-right, native top-bottom, later tool, registered junction,
# isolated arm reference apertures in left, right, top, bottom order.
SCANS = [
    (2001134, 'E', 'G', 'G', (60.98, 61.74), [(18,70),(107,42),(56,16),(66,110)]),
    (2001136, 'A', 'G', 'G', (72.59, 53.43), [(20,64),(112,48),(81,16),(75,110)]),
    (2001138, 'B', 'A', 'B', (55.51, 72.75), [(18,75),(106,70),(60,16),(65,112)]),
    (2001140, 'B', 'A', 'A', (67.92, 73.55), [(18,69),(105,74),(65,16),(60,111)]),
    (2001141, 'B', 'E', 'E', (64.04, 69.25), [(19,58),(102,72),(59,15),(70,107)]),
    (2012078, 'BP4', 'BP1', 'BP4', (73.97, 69.47), [(16,60),(110,73),(77,15),(69,112)]),
    (2012079, 'BP1', 'BP4', 'BP1', (77.23, 65.20), [(16,55),(112,65),(59,15),(87,112)]),
    (2012082, 'BP5', 'BP2', 'BP5', (70.87, 44.44), [(16,33),(112,55),(65,14),(84,112)]),
]


def histogram(x, y, t, windows):
    band = np.full(16384, 7, dtype=np.int32)
    for i, (lo, hi) in enumerate(windows):
        band[lo:hi] = i
    indices = band[t]*16384 + y*128 + x
    data = np.bincount(indices, minlength=8*16384).reshape(8, 128, 128)
    assert data.max() <= 65535 and data.sum() == len(x)
    return data.astype(np.uint16)


def transform(data, k):
    return np.rot90(data[..., ::-1] if k >= 4 else data, k % 4, axes=(-2, -1))


def save(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not path.exists() and cv2.imwrite(str(path), image)
    assert np.array_equal(cv2.imread(str(path), -1), image)


def build(source, dest):
    assert hashlib.md5(source.read_bytes()).hexdigest() == '8d0e8007129e3d1b33458af88f6e2886'
    dest.mkdir()
    assets = dest/'assets'
    rng = np.random.default_rng(52785)
    tools = {str(name): f'tool_{i+1}' for i, name in enumerate(
        rng.permutation(['A','B','E','G','BP1','BP2','BP4','BP5']))}
    refs = {tool: [] for tool in tools}
    cases = []
    with zipfile.ZipFile(source) as z:
        for code, h, v, top, xy, rois in SCANS:
            with z.open(f'{code}.asc') as fp:
                a = np.loadtxt(fp, skiprows=1, usecols=(0, 1, 3, 4)).T
            x, y, t = a[:3].astype(np.int32)
            assert np.array_equal([x,y,t], a[:3]) and min(x.min(),y.min(),t.min()) >= 0
            assert max(x.max(),y.max()) < 128 and t.max() < 16384
            w = WINDOWS[int(code > 2010000)]
            for (u, r), tool in zip(rois, (h,h,v,v)):
                mask = (x-u)**2+(y-r)**2 <= (13 if code > 2010000 else 10)**2
                counts = histogram(x[mask], y[mask], t[mask], w).sum((1,2))
                refs[tool].append(counts/counts.sum())
            selections = [np.ones(len(t), bool)]
            if code in (2001136, 2012082):
                early = a[3] < np.median(a[3])
                selections = [early, ~early]
            for mask in selections:
                data = histogram(x[mask], y[mask], t[mask], w)
                cases.append((code, h, v, top, xy, data, a[3,mask].min(), a[3,mask].max()))
    for tool, values in refs.items():
        spectrum = np.mean(values, axis=0)
        levels = np.rint(65535*spectrum).astype(np.uint16)
        save(assets/'references'/f'{tools[tool]}.png', np.tile(levels.repeat(32), (256,1)))
    gt, log = {}, {}
    for i, idx in enumerate(rng.permutation(len(cases)), 1):
        code, h, v, top, (x,y), data, start, end = cases[idx]
        case = f'case_{i:02d}'
        k = int(rng.integers(8))
        if k >= 4:
            x = 127-x
        for _ in range(k%4):
            x, y = y, 127-x
            h, v = v, h
        for j, image in enumerate(transform(data, k), 1):
            save(assets/case/f'band_{j}.png', image.repeat(2,0).repeat(2,1))
        gt[case] = dict(junction_xy=[round(2*x+.5, 2), round(2*y+.5, 2)],
                        instruments=[tools[h], tools[v]], upper_instrument=tools[top])
        log[case] = dict(code=code, d4=k, seconds=[start,end], events=int(data.sum()))
    for name, doc in [('gt',gt), ('records',dict(tools=tools,cases=log))]:
        (dest/f'{name}.json').write_text(json.dumps(doc,indent=2)+'\n')


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
