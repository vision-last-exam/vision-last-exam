"""Cross-check native junctions against the authors' independent cluster maps.
Run with the repository manuscript PDF and the original data.zip. No panel is shipped.
"""
from pathlib import Path
import runpy
import sys
import zipfile

import cv2
import numpy as np
import pymupdf

build = runpy.run_path(str(Path(__file__).with_name('build.py')))
# Object, x relative to the rightmost 210 pixels, y, side, vertical cluster index.
PANELS = [(61,15,334,186,1), (47,33,322,176,2), (67,14,323,182,2),
          (67,14,111,182,1), (66,24,110,186,2), (82,0,137,210,1),
          (82,0,381,210,2), (97,0,141,208,1)]


def panel(pdf, spec):
    obj,x,y,n,v = spec
    raw = np.frombuffer(pdf.extract_image(obj)['image'], np.uint8)
    im = cv2.imdecode(raw, cv2.IMREAD_COLOR)[y:y+n,-210:][:,x:x+n]
    colors = np.array([[255,255,255],[38,0,0],[144,144,112],[42,136,232]])
    labels = ((im[:,:,None]-colors)**2).sum(3).argmin(2)
    return np.stack([labels==j for j in (0,3-v,v,3)], axis=2).astype(np.float32)


def junction(mask):
    n = len(mask)
    y,x = np.indices((n,n))
    axes = []
    for m in (mask[:,:,1],mask[:,:,2].T):
        valid = (m>.5) & ((x<.22*n) | (x>.78*n))
        axes.append(np.polyfit(x[valid],y[valid],1))
    (a,b),(c,d) = axes
    xx = (d+b*c)/(1-a*c)
    return np.array([xx,a*xx+b])


def register(data, mask):
    # Register using cluster separation, never the recorded deposition order.
    data = cv2.GaussianBlur(data.transpose(1,2,0).astype(float),(0,0),1.8)
    z = data[:,:,[0,4,5,6]]/(data.sum(2,keepdims=True)+.001)
    z = ((z-z.mean((0,1)))/z.std((0,1))).clip(-2,2).astype(np.float32)
    xy = junction(mask)
    coordinates = np.indices((128,128))[::-1]
    scores = []
    for k in range(8):
        image = build['transform'](z.transpose(2,0,1),k).copy()
        grid = build['transform'](coordinates,k)
        best = -np.inf
        for n in range(96,129,2):
            target = cv2.resize(mask,(n,n),interpolation=cv2.INTER_AREA)
            density = 0
            for m in target.transpose(2,0,1)[:3]:
                if m.sum()<50:
                    continue
                m = (m-m.mean())/np.linalg.norm(m-m.mean())
                density += sum(cv2.matchTemplate(c,m,cv2.TM_CCORR)**2 for c in image)/n**2
            _,score,_,(x,y) = cv2.minMaxLoc(density)
            if score>best:
                best = score
                u,v = (xy+.5)*n/len(mask)-.5+[x,y]
                origin = grid[:,0,0]
                point = origin + u*(grid[:,0,1]-origin) + v*(grid[:,1,0]-origin)
                crop = (x,y,n)
        scores.append((best,k,crop,point.round(2).tolist()))
    return sorted(scores,reverse=True)


if __name__ == '__main__':
    with pymupdf.open(sys.argv[1]) as pdf, zipfile.ZipFile(sys.argv[2]) as z:
        for row,spec in zip(build['SCANS'],PANELS):
            code = row[0]
            with z.open(f'{code}.asc') as fp:
                x,y,t = np.loadtxt(fp,skiprows=1,usecols=(0,1,3),dtype=np.int32).T
            windows = build['WINDOWS'][0] if code<2010000 else [
                (1140,1159),(1370,1384),(2037,2043),(3080,3105),
                (3125,3165),(3185,3210),(3520,3550)]
            data = build['histogram'](x,y,t,windows)
            scores = register(data,panel(pdf,spec))
            print(code,scores[:2])
            assert np.allclose(scores[0][-1],row[4],atol=.01)
