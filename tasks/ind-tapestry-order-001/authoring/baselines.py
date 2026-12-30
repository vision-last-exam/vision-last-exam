"""Endpoint continuity controls, with known X as the twelfth roll."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist

from info import media

cv.setNumThreads(1)
IDS = 'ABCDEFGHJKLMNPQRSTUVWX'
X = IDS.index('X')


def beam(cost, width=1024):
    states = [(0.0, (i,), 1 << i) for i in range(len(IDS)) if i != X]
    for pos in range(1, len(IDS)):
        candidates = {}
        allowed = [X] if pos == 11 else range(X)
        for total, route, seen in states:
            for j in allowed:
                if seen & (1 << j):
                    continue
                key = (seen | (1 << j), j)
                value = total + cost[route[-1], j]
                if key not in candidates or value < candidates[key][0]:
                    candidates[key] = (value, route + (j,), key[0])
        states = sorted(candidates.values())[:width]
    return ''.join(IDS[i] for i in states[0][1])


def central_frame(file, loc):
    movie = cv.VideoCapture(str(file), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    if loc < 0:
        movie.set(cv.CAP_PROP_POS_FRAMES, movie.get(cv.CAP_PROP_FRAME_COUNT) + loc)
    ok, im = movie.read()
    assert ok
    movie.release()
    return im


def features(im):
    small = cv.resize(im, (160, 90), interpolation=cv.INTER_AREA)
    gray = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
    lab = cv.cvtColor(small, cv.COLOR_BGR2Lab).astype(float)
    lab[:, :, 0] *= 0.2
    mid = cv.resize(im[300:840, 550:1770], (610, 270), interpolation=cv.INTER_AREA)
    m = cv.cvtColor(mid, cv.COLOR_BGR2GRAY)
    pts, desc = cv.SIFT_create(nfeatures=400).detectAndCompute(m, None)
    return gray.ravel(), lab.ravel(), mid, np.float32([k.pt for k in pts]), desc


def registration(a, b):
    _, _, im, p, x = a
    _, _, jm, q, y = b
    matches = cv.BFMatcher(cv.NORM_L2, crossCheck=True).match(x, y)
    if len(matches) < 4:
        return 0, 100
    pairs = zip(*[(m.queryIdx, m.trainIdx) for m in matches])
    i, j = [list(v) for v in pairs]
    mat, good = cv.estimateAffinePartial2D(p[i], q[j], ransacReprojThreshold=3.0)
    if mat is None:
        return 0, 100
    other = cv.warpAffine(im, mat, (jm.shape[1], jm.shape[0]))
    valid = other.any(axis=2)
    if valid.mean() < .5:
        return 0, 100
    aa = cv.cvtColor(other, cv.COLOR_BGR2Lab)
    bb = cv.cvtColor(jm, cv.COLOR_BGR2Lab)
    diff = cv.absdiff(cv.GaussianBlur(aa, (9, 9), 0), cv.GaussianBlur(bb, (9, 9), 0))
    return -int(good.sum()), float(diff[valid].mean())


def run(base):
    paths = [base/(k+'.mp4') for k in IDS]
    info = [media(p) for p in paths]
    packet = [d['packets'] for d in info]
    supplements = [p.with_suffix('.webp') for p in paths]
    sizes = [p.stat().st_size for p in supplements]
    prior = IDS[:11] + 'X' + IDS[11:-1]
    routes = {'prompt': prior}
    for name, scores in [('webp', sizes), ('total', [i['bytes']+s for i,s in zip(info,sizes)]), ('duration', list(map(len, packet))), ('bytes', [m['bytes'] for m in info]),
                         ('packet_mean', [np.mean(m) for m in packet])]:
        s = ''.join(IDS[i] for i in np.argsort(scores[:-1], kind='stable'))
        routes[name] = s[:11] + 'X' + s[11:]
        routes[name+'_down'] = routes[name][::-1].replace('X', '')
        s = routes[name+'_down']
        routes[name+'_down'] = s[:11] + 'X' + s[11:]
    routes['packet_link'] = beam(cdist([[a[-1]] for a in packet], [[a[0]] for a in packet]))
    left = [features(central_frame(p, -1)) for p in paths]
    right = [features(central_frame(p, 0)) for p in paths]
    for i, name in enumerate(['whole', 'chromatic']):
        routes[name] = beam(cdist([a[i] for a in left], [b[i] for b in right], 'cityblock'))
    costs = np.array([[registration(a, b) for b in right] for a in left])
    for i, name in enumerate(['inliers', 'alignment']):
        routes[name] = beam(costs[:, :, i])
    # Include the additional end-of-clip photograph, only on the field it shares.
    left = [cv.imread(str(p)) for p in supplements]
    right = [cv.resize(central_frame(p, 0)[300:840, 920:], (780, 421)) for p in paths]
    small = lambda frames: [cv.resize(im, (130, 70), interpolation=cv.INTER_AREA).ravel()
                            for im in frames]
    routes['endphoto'] = beam(cdist(small(left), small(right), 'cityblock'))
    return routes


def report(routes, ref):
    expected = set(zip(ref, ref[1:]))
    for name, result in routes.items():
        missing = [a for a, b in zip(result, ref) if a != b]
        correct = expected.intersection(zip(result, result[1:]))
        print(name, result, 21-len(missing), len(correct), ''.join(missing))


if __name__ == '__main__':
    routes = run(Path(sys.argv[1]))
    ref = json.loads(Path(sys.argv[2]).read_text())['order']
    report(routes, ''.join(ref[:11]) + 'X' + ''.join(ref[11:]))
