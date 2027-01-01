"""Retrospective check conditional on upright F. Select endpoints from X alone."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import itertools
import json
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'column-test'))
import clearance as old


def select(t):
    a = old.body(cv.imread(str(old.assets / 'X.png'), 0), t)
    x = np.flatnonzero(a.any(0))
    y = len(a) - 1 - a[::-1].argmax(0)
    center = (int(x[0]) + int(x[-1])) / 2
    # Find a supporting chord below X straddling the body midpoint.
    # Image y grows downward. Test all pairs with exact integer arithmetic.
    slopes = set()
    for i in x[x < center]:
        j = x[x > center]
        d = (x - i) * (y[j, None] - y[i]) - (j[:, None] - i) * (y[x] - y[i])
        for k in j[np.all(d >= 0, axis=1)]:
            slopes.add(abs((int(y[k]) - int(y[i])) / (int(k) - int(i))))
    if len(slopes) != 1:
        raise ValueError("No unique supporting slope on this image")
    slope, = slopes

    def span(s):
        # Outermost contact at each of two equal and opposite tilts.
        left, right = y[x] - s*x, y[x] + s*x
        return int(x[left >= left.max()-1e-9][0]), int(x[right >= right.max()-1e-9][-1])

    lo, hi = span(slope)
    # Report the steepest inward rise over the closing-kernel width.
    delta = y[lo:hi-6] - y[lo+7:hi+1]
    rises = [int(i+lo) for i in np.flatnonzero(delta == delta.max())]
    return dict(t=t, support=[lo, hi], angle=round(float(np.degrees(np.arctan(slope))), 3),
                rise_px=int(delta.max()), start_x=rises,
                tilts={i: span(np.tan(np.radians(i))) for i in range(1, 46)})


@lru_cache(None)
def scores(t, lo, hi):
    rows = []
    for scale, limit in itertools.product((.95, 1., 1.05), (0, 3)):
        fits = old.test(t, scale, limit, lo, hi)
        gaps = [fits[k]["gap"] for k in "LMR"]
        winner = ''.join(k for k, g in zip("LMR", gaps) if g <= min(gaps)+1e-8)
        rows.append(dict(t=t, span=[lo, hi], scale=scale, limit=limit, winner=winner,
                         gaps=[round(g, 4) for g in gaps]))
    return rows


def summarize(rows):
    return dict(sorted(Counter(r['winner'] for r in rows).items()))


def main():
    # All selections are finished before data() in the original test loads F.
    cuts = [select(t) for t in old.thresholds]

    def apply(get_span):
        return [r for c in cuts for r in scores(c['t'], *get_span(c))]

    fixed = {str(pair): summarize(apply(lambda c: pair)) for pair in [(40, 180), (30, 188)]}
    rows = apply(lambda c: c['support'])
    sweep = {}
    for i in range(1, 46):
        sweep[i] = summarize(apply(lambda c: c['tilts'][i]))
    for c in cuts:
        del c['tilts']
    return dict(fixed=fixed, selection=cuts, support=summarize(rows),
                integer_degree_sensitivity=sweep, support_fits=rows)


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
