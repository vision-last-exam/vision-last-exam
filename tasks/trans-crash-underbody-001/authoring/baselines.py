#!/usr/bin/env python3
"""Shortcut checks: python3 baselines.py <assets> <gt.json>. Each feature pair gives one best assignment; prints correct pairs of 27."""
import glob, json, os, sys
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment
A, g = sys.argv[1], json.load(open(sys.argv[2]))['matches']
U, C = sorted(g), sorted(g.values()); T = [C.index(g[u]) for u in U]
im = {os.path.basename(f)[:-4]: cv2.imread(f, 0).astype(float) for f in glob.glob(A + '/*.jpg')}
sz = {os.path.basename(f)[:-4]: os.path.getsize(f) for f in glob.glob(A + '/*.jpg')}
z = lambda v: (np.argsort(np.argsort(v)) / 26.)
def go(name, a, b):
    M = np.abs(z(a)[:, None] - z(b)[None]); print(f'{name:60s}', *[int((linear_sum_assignment(X)[1] == T).sum()) for X in (M, np.abs(1 - z(a)[:, None] - z(b)[None]))])
print('feature (correct with same rank, with reversed rank); chance 1.0')
print(f'{"same number":60s}', sum(u[-2:] == g[u][-2:] for u in U))
go('file size', [sum(sz[f'{u}_{n}'] for n in ('front', 'middle', 'rear')) for u in U], [sz[c] for c in C])
go('mean brightness', [np.mean([im[f'{u}_{n}'].mean() for n in ('front', 'middle', 'rear')]) for u in U], [im[c].mean() for c in C])
go('bright area in front of bumper / ground in side view', [(im[u + '_front'][:, 700:950] > 200).mean() for u in U], [im[c][-90:, 300:1000].mean() for c in C])
go('bright area in front of bumper / wall in side view', [(im[u + '_front'][:, 700:950] > 200).mean() for u in U], [im[c][330:600, 1230:1390].mean() for c in C])
go('bumper strip brightness / car body brightness', [im[u + '_front'][250:550, 800:860].mean() for u in U], [im[c][330:450, 500:900].mean() for c in C])
