"""Whole-page and local contrast controls. No reference reads before assignment."""
from pathlib import Path
import itertools
import json
import sys
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def features(f):
    with Image.open(f) as opened:
        im = opened.convert('L')
        x = np.asarray(im.resize((512,160)),dtype=float)
        layout = [im.width,im.height,im.width/im.height]
        histogram = np.histogram(np.asarray(im),bins=64,range=(0,256),density=True)[0]
    profile = x.mean(0)
    dx = np.diff(x,axis=1)
    spectrum = np.abs(np.fft.rfft2(dx))[:24,:42].ravel()
    # Overlapping strips remove the first and last rows and test local stroke templates.
    w = np.lib.stride_tricks.sliding_window_view(x[24:-24],(12,104))[::4,::12].reshape(-1,12,104)
    patches = w.reshape(-1,12,26,4).mean(3).reshape(len(w),-1)
    patches -= patches.mean(1,keepdims=True)
    patches /= np.linalg.norm(patches,axis=1,keepdims=True).clip(1e-7)
    return layout,histogram,x.ravel(),profile,spectrum,patches.astype('float32')


def fit(cost):
    return (linear_sum_assignment(cost)[1]+1).tolist()


def main(folder):
    f = [features(folder/f'{a}{j}.webp') for a in 'AB' for j in range(1,9)]
    baseline = {}
    for name,field in zip(('layout','histogram','thumbnail','columns','frequency','patches'), zip(*f)):
        x = np.asarray(field)
        if name=='patches':
            c = []
            for p,q in itertools.product(x[:8],x[8:]):
                best = (p @ q.T).max(1)
                c.append(-np.sort(best)[-12:].mean())
            cost = np.array(c).reshape(8,8)
        elif name=='layout':
            x = (x-x.mean(0))/x.std(0)
            cost = cdist(x[:8],x[8:])
        else:
            cost = cdist(x[:8],x[8:],'correlation')
        baseline[name] = fit(cost)
    gold = json.loads((Path(__file__).resolve().parent/'lookup.json').read_text())['matches']
    links = [row[1] for row in gold]
    gt=json.loads((Path(__file__).resolve().parents[1]/'tests/gt.json').read_text())
    for name,q in baseline.items():
        print(name,q,'links',sum(a==b for a,b in zip(q,links)),'/ 8',
              'target pairs included irrespective of length',sum(q[a-1]==b for a,b in gt.values()))


if __name__=='__main__':
    main(Path(sys.argv[1]))
