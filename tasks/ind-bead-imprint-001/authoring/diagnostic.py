"""Reproduce the reviewer control on the distributed inputs.

Run with python authoring/diagnostic.py. Results are printed as JSON.
"""
from pathlib import Path
import json
import sys
import itertools

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

base = Path(__file__).resolve().parents[1]
assets = base / "environment" / "assets"
sys.path.insert(0, str(base / "solution"))
import compute


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


gold = read(base / "tests" / "gt.json")
cv.setNumThreads(1)


from scipy.spatial.transform import Rotation


def motions(label):
    images = [cv.imread(str(path), 0) for path in sorted((assets/label).glob("T*.png"))]
    masks = [cv.imread(str(path), 0) for path in sorted((assets/label).glob("M*.png"))]
    twist = [0.]
    trans = [np.zeros(2)]
    patches = []
    center = np.array([160,120])
    for i, mask in enumerate(masks):
        y, x = np.nonzero(mask)
        patches.append((x.mean(), y.mean(), len(y), x.std(), y.std()))
        if not i:
            continue
        p = cv.goodFeaturesToTrack(images[i-1],200,.003,4,mask=masks[i-1])
        q, ok, _ = cv.calcOpticalFlowPyrLK(images[i-1],images[i],p,None,winSize=(25,25),maxLevel=3)
        valid = ok.ravel() == 1
        aff, _ = cv.estimateAffinePartial2D(p[valid],q[valid],method=cv.LMEDS)
        twist.append(twist[-1] - np.degrees(np.arctan2(aff[1,0],aff[0,0])))
        rot = aff[:2,:2]
        trans.append(trans[-1] + rot.T @ (aff[:,2]+rot@center-center))
    desc = np.column_stack((twist,trans,patches))
    desc = desc[1:] - desc[0]
    truth = np.array([gold[key] for key in sorted(gold) if key[0] == label])
    plane = np.zeros_like(truth)
    plane[:,2] = desc[:,0]
    # Generous comparison using all reference labels, even those being predicted.
    fitted = desc @ np.linalg.lstsq(desc,truth,rcond=None)[0]
    errors = []
    a = Rotation.from_rotvec(truth,degrees=True)
    for h in (plane, fitted):
        b = Rotation.from_rotvec(h,degrees=True)
        errors.append(np.degrees((a.inv()*b).magnitude()))
    return errors


def report():
    err = np.hstack([motions(v) for v in "ABCDEF"])
    return {method: {"within_8": int((e<=8).sum()), "max":float(e.max()),
                     "rms":float(np.sqrt(np.mean(e**2)))}
            for method,e in zip(("in_plane_flow","oracle_regression_same_trial"),err)}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
