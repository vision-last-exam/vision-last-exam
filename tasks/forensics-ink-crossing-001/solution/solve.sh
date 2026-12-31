#!/usr/bin/env bash
set -euo pipefail
"${VLE_PYTHON:-python3}" -I - "${VLE_WORKSPACE_DIR:-/workspace}" <<'PYTHON'
"""Estimate two off-junction axes, their spectral identities and surface order."""
import itertools
import json
from pathlib import Path
import sys

import cv2
import numpy as np


def read(path):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    assert image.dtype == np.uint16 and image.shape == (256,256)
    return image.astype(float)


def stack(folder):
    return np.stack([read(path)[::2, ::2] for path in sorted(folder.glob('band_*.png'))])


def axis(data, bands):
    # Locate each outer arm separately, then join profile centroids across the gap.
    ends = []
    strength = []
    for lo in (8, 100):
        summed = data[:, :, lo:lo+20].sum(2)
        exposure = summed.sum(0)+1
        profile = summed[bands].sum(0)/exposure
        uneven = np.std(data.sum(0)) > .65*np.mean(data.sum(0))
        if bands == [0]:
            profile -= .5*summed[6]/exposure
        profile = cv2.GaussianBlur(profile[:,None], (1,25), 4).ravel()
        pos = np.arange(128)
        baseline, peak = np.percentile(profile,[15,95])
        weights = np.maximum(profile-baseline-.4*(peak-baseline),0)
        if len(bands)>1 and uneven:
            # Reject a second stroke entering this edge strip from the side.
            ridge = cv2.GaussianBlur(summed[bands].sum(0)[:,None],(1,39),6).ravel()
            weights *= np.abs(pos-ridge.argmax()) < 24
        strength.append(peak-baseline)
        ends.append([lo+9.5, np.average(pos, weights=weights)])
    if bands==[0] and min(strength)<.55*max(strength):
        ends[np.argmin(strength)][1] = ends[np.argmax(strength)][1]
    return np.array(ends)


def cross(h, v):
    a,b = np.polyfit(*h.T,1)
    c,d = np.polyfit(*v.T,1)
    x = (b*c+d)/(1-a*c)
    return np.array([x,a*x+b])


def spectrum(data, pts, radius):
    y,x = np.indices(data.shape[1:])
    mask = np.zeros_like(x, bool)
    for u,v in pts:
        mask |= (x-u)**2+(y-v)**2 <= radius**2
    totals = data[:,mask].sum(1)
    return totals/totals.sum()


def estimate(data, refs, radius=13):
    data = data.copy()
    data[:,data.sum(0)>300] = 0
    similar = data[6].sum()/data.sum() > .03
    markers = [0,4,5,6]
    candidates = [t for t,r in refs.items() if (r[6]>.03)==similar]
    def arms(view):
        result = {}
        for tool in candidates:
            ref = refs[tool]
            bands = [4,5] if similar else [max(markers,key=lambda i: ref[i])]
            line = axis(view,bands)
            arm = spectrum(view,line,13)
            if similar:
                indices = [1,2,3,4,5,6]
            else:
                indices = markers
            a,b = arm[indices],ref[indices]
            cost = np.linalg.norm(np.sqrt(a/a.sum())-np.sqrt(b/b.sum()))**2
            result[tool] = cost,line,arm
        return result
    hs,vs = arms(data), arms(data.transpose(0,2,1))
    pairs = sorted((hs[i][0]+vs[j][0],i,j) for i,j in itertools.permutations(candidates,2))
    _,i,j = pairs[0]
    _,h,u = hs[i]
    _,v,w = vs[j]
    xy = cross(h,v)
    core = spectrum(data,[xy],radius)
    if similar:
        # Combine fractional abundance of weak fragment peaks with the high-TOF tail.
        def contrast(z):
            return (z[1]+z[3])*z[6]
        s,t,q = map(contrast,(u,w,core))
        retention = (q-t)/(s-t)
    else:
        a,b = [max(markers,key=lambda k:refs[name][k]) for name in (i,j)]
        r = core[a]/u[a]
        s = core[b]/w[b]
        retention = r/(r+s)
    answer = dict(junction_xy=(2*xy+.5).tolist(), instruments=[i,j], upper_instrument=i if retention>.5 else j)
    return answer, (pairs, h, v, u, w, core, retention)


def solve(assets):
    refs = {p.stem: read(p)[0,::32]/65535 for p in (assets/'references').glob('*.png')}
    return {p.name: estimate(stack(p),refs)[0] for p in sorted(assets.glob('case_*'))}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace')
    (root/'answer.json').write_text(json.dumps(solve(root/'assets'),indent=2)+'\n')
PYTHON
