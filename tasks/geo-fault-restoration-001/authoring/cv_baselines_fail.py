"""Three frozen shortcuts. Predictions use no labels. Run from anywhere with Python."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.signal import correlate

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'environment/assets'
sys.path.insert(0, str(ROOT / 'solution'))
sys.path.insert(0, str(ROOT / 'tests'))
from solve import T, U, N, xy
from evaluate import score


def d8(z):
    point = U.copy()
    offsets = np.array([(x, y) for y in range(-1, 2) for x in range(-1, 2) if x or y])
    for i in range(z.size):
        x, y = point
        if min(x, y, 2047-x, 2047-y) == 0:
            break
        xx, yy = (point+offsets).T
        grade = (z[y, x]-z[yy, xx]) / np.linalg.norm(offsets, axis=1)
        if grade.max() <= 0:
            break
        point += offsets[grade.argmax()]
        if (point-U) @ N >= 32:
            break
    return round((point-U) @ T), point.tolist(), i+1


def sample(image, s, h):
    x = U[0]+s*T[0]+h*N[0]
    y = U[1]+s*T[1]+h*N[1]
    return map_coordinates(image, [y, x], order=1, cval=np.nan)


def ncc(template, strip):
    # Sliding zero-mean normalized correlation, regardless of profile amplitude.
    a = template-template.mean()
    ones = np.ones_like(a)
    def dot(x, y):
        return correlate(x, y, mode='valid', method='direct').ravel()
    var = dot(strip**2, ones)-dot(strip, ones)**2/template.size
    return dot(strip, a)/np.sqrt(np.maximum(1.e-12, var)*np.sum(a*a))


def profile(z, s, radius=64):
    a = sample(z, np.arange(-radius, radius+1), 0)
    b = sample(z, np.arange(s.min()-radius, s.max()+radius+1), 32)
    return (ncc(a, b)+ncc(np.diff(a), np.diff(b)))/2


def templates(hill, s):
    scores = []
    for radius in (5, 10, 15):
        v = np.arange(-radius, radius+1)
        for image in hill:
            a = sample(image, v[None, :], v[:, None])
            b = sample(image, np.arange(s.min()-radius, s.max()+radius+1)[None, :],
                       32+v[:, None])
            scores.append(ncc(a, b))
    return np.mean(scores, axis=0)


def run():
    def read(name):
        return np.asarray(Image.open(ASSETS / (name+'.png')), dtype=float)
    z = read('dem')*.004
    hill = [read('hillshade_'+tag) for tag in 'ab']
    s = np.arange(-1000, 1001)
    route, point, count = d8(z)
    print('D8 terminal pixel and steps', point, count)
    guesses = {'D8': route, 'profile': int(s[profile(z, s).argmax()]),
               'hillshade': int(s[templates(hill, s).argmax()]), 'no pixels': 0}
    truth = json.loads((ROOT/'tests/expected.json').read_text())
    for key, j in guesses.items():
        p = xy(j, 32)
        value = max(score({'downstream_channel_xy': p, 'slip_sense': sense}, truth)
                    for sense in ('right_lateral', 'left_lateral'))
        error = np.linalg.norm(np.subtract(p, truth['downstream_channel_xy']))
        print(key, j, p, f'error={error:.2f} reward={value}')
    print('Profile radius sweep', [(w, int(s[profile(z, s, w).argmax()]))
                                    for w in (8, 16, 24, 32, 48, 64, 96, 128)])


if __name__ == '__main__':
    run()
