"""Thickness controls with the same fixed image observations."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from baselines import report

root = Path(sys.argv[1])
sys.path.insert(0, str(root/'solution'))
import weave


def candidate(data, idx, loop=True):
    changed = {k: [s, [[i, row[idx-1], row[idx-1]] for i, *row in a]]
               for k, (s, a) in data.items()}
    try:
        return ''.join(weave.reconstruct(changed, loop))
    except (ValueError, KeyError, AssertionError):
        return 'invalid'


def outcomes():
    ref = json.loads((root/'tests/gt.json').read_text())['order']
    ref = ''.join(ref[:11])+'X'+''.join(ref[11:])
    data = weave.observations(root/'environment/assets')
    for k, (role, rows) in data.items():
        print(k, role, len(rows), np.median(rows, axis=0)[1:].round(5))
    results = {'full': candidate(data, 1), 'height_only': candidate(data, 1, False),
               'width': candidate(data, 2, False)}
    for name, t in [('brightness', lambda x: cv.convertScaleAbs(x, beta=4)),
                    ('light_blur', lambda x: cv.GaussianBlur(x, (3, 3), 0.5)),
                    ('darker', lambda x: cv.convertScaleAbs(x, beta=-4))]:
        try:
            d = weave.observations(root/'environment/assets', t)
            results[name] = candidate(d, 1)
            results[name+'_no_bend'] = candidate(d, 1, False)
        except (KeyError, AssertionError):
            results[name] = 'invalid'
    report(results, ref)
    for loop in [False, True]:
        failures = []
        ran = 0
        for k, (role, rows) in data.items():
            if len(rows) < 2:
                continue
            for j, row in enumerate(rows):
                d = dict(data)
                d[k] = (role, rows[:j]+rows[j+1:])
                ran += 1
                r = candidate(d, 1, loop)
                if r != ref:
                    failures.append((k, row[0], r))
        print('bend', loop, 'leave one observation out', ran, 'failures', failures)


if __name__ == '__main__':
    outcomes()
