"""Run after rebuild.sh in scratch with the NumPy, SciPy and OpenCV packages."""
import itertools
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

cv2.setNumThreads(1)
root = Path(__file__).resolve().parents[1]
labels = json.loads((root / "environment/assets/rims.json").read_text())
truth = json.loads((root / "tests/gt.json").read_text())["order"]


def rank(i, j):
    # Sort by depth band, then left-to-right at the initial viewpoint.
    return sorted(sorted(labels, key=lambda k: labels[k][1])[i:j], key=lambda k: labels[k][0])


def stereo():
    # Approximate rim centers picked on the right sensor at raw frame 70,
    # in the same far-to-near band order as the left sensor.
    xr = np.array([310, 217,267,338, 176,235,310,370, 192,261,336,405,
                   213,290,375,450, 244,325,420,500, 281,373,478, 435]) + 400
    edges = [0,1,4,8,12,16,20,23,24]
    xy = np.array([labels[k] for i,j in zip(edges,edges[1:]) for k in rank(i,j)]) + [260,0]
    cal = json.loads(Path("camera.json").read_text())
    a,b = cal["cameras"].values()

    def und(p, camera):
        return cv2.fisheye.undistortPoints(
            np.asarray(p, dtype=float).reshape(-1,1,2),
            np.array(camera["K"]), np.array(camera["D"])).reshape(-1,2)

    # Approximation for a sanity check only. Use near-parallel rays with
    # the principal-point offset, ignoring <0.1 degree sensor rotation.
    left = und(xy,a)
    right = und(np.c_[xr,xy[:,1]+5],b)
    rays = np.c_[left,np.ones(len(left))]
    z = cal["stereo"]["baseline_mm"] / (left[:,0]-right[:,0])
    initial = np.linalg.lstsq(rays,1/z,rcond=None)[0]
    d = least_squares(lambda x: 1/(rays@x)-z, initial, loss="soft_l1", f_scale=20).x
    plane = rays/(rays@d)[:,None]
    neighbors = np.sort(np.linalg.norm(plane[:,None]-plane[None,:],axis=2),axis=1)[:,1]
    print("Stereo check, mm. Median absolute depth residual, nearest pitch range",
          np.median(abs(plane[:,2]-z)), neighbors.min(), neighbors.max())


def check(which):
    public = which == "packing"
    movie = cv2.VideoCapture(which+".mp4", cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS,1])
    offset = 265 if public else 425
    rows = [(140,(248,276),(504,291)), (181,(253,237),(486,265)),
            (233,(238,214),(461,234)), (284,(221,198),(435,222))]
    idx = 44 if public else -1
    hand = [[],[]]
    for i,(n,a,b) in enumerate(rows):
        while idx < n:
            ok, frame = movie.read()
            assert ok
            idx += 1
        pts = np.rint(np.linspace(a,b,4)).astype(int)+[offset,150]

        def blues(dx,dy,w,h):
            return np.array([np.median(frame[y-h:y+h+1,x-w:x+w+1,0])
                             for x,y in pts+[dx,dy]])

        v = blues(0,0,9,6)
        order = np.argsort(v)
        letters = rank(16-i*4,20-i*4)
        for pair in [order[:2], order[2:]]:
            for dest,k in zip(hand,sorted(pair)):
                dest.append(letters[k])
        margins = []
        for p in itertools.product(range(-10,11,5),range(-10,11,5),[5,9,13],[4,6,8]):
            z = blues(*p)
            margins.append(z[order[2:]].min()-z[order[:2]].max())
        print(which,n,v.tolist(),sum(m>0 for m in margins),"/",len(margins),min(margins))
    movie.release()
    # The tips, last dip and junction are visual checks explained in evidence.md.
    assert "".join(hand[1]) == truth[2:10]
    assert "".join(hand[0]) == truth[13:21]


def baselines():
    r,l = truth[:11], truth[11:]

    def result(name,s):
        print(name, sum(a==b for a,b in zip(s,truth)), "/", len(truth), s==truth)

    result("alphabetical", "".join(sorted(labels)))
    result("alphabetical correct subset", "".join(sorted(truth)))
    result("chronological", "".join(a+b for a,b in zip(l,r)))
    result("reversed towers", l+r)
    result("near-to-far", "".join(sorted(truth,key=lambda c:-labels[c][1])))
    for first in itertools.combinations(range(4),2):
        a,b = l[:2], r[:2]
        for i in [16,12,8,4]:
            row = rank(i,i+4)
            u,v = [row[k] for k in first]
            rest = [x for x in row if x not in [u,v]]
            a += u+rest[0]
            b += v+rest[1]
        result(f"repeat {first}",b+r[-1]+a+l[-1])
    a,b = l[0],r[0]
    rem = sorted(set(truth)-{a,b})
    while rem:
        opts = [(i,j) for i in rem for j in rem if labels[i][0]<labels[j][0]]
        i,j = min(opts,key=lambda ij: math.dist(labels[a[-1]],labels[ij[0]])+
                                    math.dist(labels[b[-1]],labels[ij[1]]))
        a += i
        b += j
        rem.remove(i)
        rem.remove(j)
    result("nearest seeded",b+a)


if __name__ == "__main__":
    stereo()
    check("packing")
    check("right")
    baselines()
