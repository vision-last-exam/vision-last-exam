#!/usr/bin/env python3
"""Rebuild environment/assets and tests/gt.json from the public NHTSA films.
    python3 build.py <download_dir> <out_dir>      (numpy, opencv-python, av)
Set rule: every KARCO 35 mph frontal NCAP test from 9990 to 10391 whose record has a "Pit Front", a "Pit Rear" and a
"Right Overall" high-speed film. 10189 and 10342 lack one of them; 27 tests remain. Numbering: two random permutations.
Films hold frames -50..+300 ms, one per ms; index 50 is bumper contact. Used: index 50 of all three, index 130 of Pit Rear."""
import json, os, sys, time, urllib.request
import av, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from masks import U, S, WD
src = json.load(open(os.path.join(HERE, 'sources.json'))); DL, OUT = sys.argv[1:3]
A = os.path.join(OUT, 'assets'); os.makedirs(A, exist_ok=True); os.makedirs(DL, exist_ok=True); Q = [cv2.IMWRITE_JPEG_QUALITY, 90]

def film(url):
    p = os.path.join(DL, url.rsplit('/', 1)[1])
    if not os.path.exists(p):
        b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python-urllib'}), timeout=300).read()
        open(p, 'wb').write(b); time.sleep(1)
    return p

def frames(url, idx):
    return {i: f.to_ndarray(format='rgb24') for i, f in enumerate(av.open(film(url)).decode(video=0)) if i in idx}

def crop(a):  # cut off the flat grey panel with camera number, frame number and time
    g = np.abs(a.astype(int) - 129).max(2) < 16; H, W = g.shape
    if g[:int(H*.03), :int(W*.2)].mean() > .9 and g[int(H*.97):, :int(W*.2)].mean() > .9 and g[:int(H*.03), int(W*.6):].mean() < .8:
        x = int(W*.15)
        while np.r_[g[:int(H*.03), x], g[int(H*.97):, x], g[int(H*.68):int(H*.72), x]].mean() > .6: x += 1
        return a[2:H-2, x+4:W-2]
    c = np.r_[0:int(W*.05), int(W*.95):W]; y0, y1 = 0, H
    while g[y0, c].mean() > .6: y0 += 1
    while g[y1-1, c].mean() > .6: y1 -= 1
    return a[y0+3:y1-3, 2:W-2]

def high(m): return cv2.resize(m, (round(m.shape[1]*800/m.shape[0]), 800), interpolation=cv2.INTER_AREA)
def box(m, x, y): cv2.rectangle(m, (x-38, y-112), (x+38, y+112), 128, -1)

gt = {}
for t in src['tests']:
    u, c, turn = t['under'], t['car'], t['test'] in src['pit_films_turned_180']
    grey = lambda a: cv2.cvtColor(crop(a), cv2.COLOR_RGB2GRAY)
    rear = frames(t['pit_rear'], (50, 130)); key = 'u' + u[-2:]
    a, b, d = [cv2.rotate(m, cv2.ROTATE_180) if turn else m for m in (grey(frames(t['pit_front'], (50,))[50]), grey(rear[50]), grey(rear[130]))]
    a = high(a[95:915])
    for x, y in U.get(key, {}).get('front', []): box(a, x, y)
    cv2.imwrite(f'{A}/{u}_front.jpg', a, Q)
    for j, (n, m) in enumerate((('middle', b), ('rear', d))):  # cut to the pit opening; rails differ by camera format
        H, W = m.shape; wide = W > 1.5*H
        y0, y1 = (0., 1.) if wide else ((.05, .945) if H > 1100 else ((.14, .885) if t['test'] == 10391 else (.04, .955)))
        m = high(m[int(y0*H):int(y1*H)])
        for x, y in (WD[key][j] if wide else U.get(key, {}).get(n, [])): box(m, x, y)
        if (key, n) == ('u16', 'rear'): cv2.rectangle(m, (132, 104), (210, 150), 128, -1)  # maker's name moulded into the tank
        cv2.imwrite(f'{A}/{u}_{n}.jpg', m, Q)
    m = cv2.cvtColor(crop(frames(t['side'], (50,))[50]), cv2.COLOR_RGB2BGR); s = m.shape[1]/660
    for x0, y0, x1, y1 in S[int(c[-2:])]: cv2.rectangle(m, (int((x0-3)*s), int((y0-3)*s)), (int((x1+3)*s), int((y1+3)*s)), (128,)*3, -1)
    cv2.imwrite(f'{A}/{c}.jpg', cv2.resize(m, (1400, round(m.shape[0]*1400/m.shape[1])), interpolation=cv2.INTER_AREA), Q)
    gt[u] = c; print(t['test'], u, c, flush=True)
json.dump({'matches': dict(sorted(gt.items()))}, open(os.path.join(OUT, 'gt.json'), 'w'), indent=1)
