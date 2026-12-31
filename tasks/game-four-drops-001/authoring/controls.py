"""Sensitivity to rail evidence and to replacing it with shortcuts."""
import sys
from pathlib import Path
from collections import Counter
from itertools import product
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solution'))
from solve import frames, locate, row_five, histories, TURNS, first_line, flash
import cv2 as cv
import numpy as np

images = frames(sys.argv[1])
meas = locate(images)
obs = {m: round(v) for m, v in meas.items()}
rows = row_five(images)
fits = list(histories(obs, rows))
print('row constraints', len(fits), set(ans for _, ans in fits))
without = list(histories(obs, None))
print('without row checks', len(without), Counter(ans for _, ans in without))
print('alternative', next((s, a) for s, a in without if a != fits[0][1]))
print('max residual', max(abs(obs[m]-v) for m,v in meas.items()))
print('pitch variation')
for pitch in range(49, 54):
    other = {m: round(v) for m, v in locate(images, pitch).items()}
    print(pitch, sum(obs[m] == other[m] for m in meas))
print('sampling changes')
for t, x, y in [(1498, 410, 337), (1814, 454, 327)]:
    offsets = []
    for dx, dy, r in product(range(-3,4), range(-2,3), [1,2,3]):
        sx, sy = x+dx, y+dy
        b, g, red = np.median(images[t][sy-r:sy+r+1,sx-r:sx+r+1],(0,1))
        offsets.append(red-b)
    print(t, len(offsets), min(offsets), max(offsets))

# Even granting the 26 timestamps and player colours, simply taking
# the centre of the largest same-colour blob is insufficient.
for mode in ('colour', 'hand'):
    cols = []
    for move,t in enumerate(TURNS,1):
        im = images[t]
        if mode == 'colour':
            try:
                x = flash(im, move%2 == 1)
            except ValueError:
                x = 331  # central column if no matching blob
        else:
            a = im[80:310]
            u,v,w = cv.split(cv.cvtColor(a,cv.COLOR_BGR2YCrCb))
            mask = (v >= 135) & (v < 174) & (w >= 75) & (w < 130)
            x = np.median(np.where(mask)[1])
        cols.append(int(np.clip(1+np.rint((x-178)/51),1,7)))
    print(mode,cols)
    print('direct checkpoint hits',sum(cols[m-1]==k for m,k in obs.items()))
    if any(cols.count(c)>6 for c in range(1,8)):
        print('overfull')
    else:
        print('line', first_line([(m%2,c) for m,c in enumerate(cols)]))

# Compare the visible right edge of the left fist with known flashes.
for move in (2, 4, 6, 8, 10, 12, 14, 16, 18, 20):
    im = images[TURNS[move-1]]
    _, cr, cb = cv.split(cv.cvtColor(im[120:320], cv.COLOR_BGR2YCrCb))
    skin = (cr >= 135) & (cr < 183) & (cb >= 65) & (cb < 130)
    _, _, stats, _ = cv.connectedComponentsWithStats(skin.astype('uint8'))
    x,y,w,h,n = stats[1+stats[1:,4].argmax()]
    ref = flash(im, False) if move <= 16 else None
    print(move, 'edge', x+w, 'minus flash', None if ref is None else round(x+w-ref,1))
