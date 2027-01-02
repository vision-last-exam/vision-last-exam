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


from scipy.spatial import cKDTree


def rank(keys, values):
    top = np.argsort(-values)
    return {"first":keys[top[0]], "runner_up":keys[top[1]],
            "true_rank":int(np.where(top==keys.index(gold["set"]))[0][0]+1),
            "top_gap":float(values[top[0]]-values[top[1]])}


def score(sigma, angles, n, fine, voxel):
    by_object = {}
    tips = {}
    heat_only = []
    for folder in sorted(assets.glob("object_*")):
        pts, heat = compute.lift(folder)
        hand = read(folder/"hands.json")
        keys = sorted(hand)
        tree = cKDTree(pts)
        idx = np.linspace(0,len(heat)-1,n).astype(int)
        results = [compute.fit6(pts[idx],heat[idx],np.array(hand[k]),tree,
                                sigma,angles,fine,voxel) for k in keys]
        by_object[folder.name] = np.array([s["score"] for s in results])
        heat_only.append([s["heat"] for s in results])
        # Give the registration step the real set for the location-only control.
        item = results[keys.index(gold["set"])]
        pose = np.array(hand[gold["set"]]) @ np.array(item["R"]) + item["wrist"]
        tips[folder.name] = np.linalg.norm(pose[4::4]-gold[folder.name],axis=1)
    combined = sum(by_object.values())
    dist = np.hstack(list(tips.values()))
    return {"objects": {k:rank(keys,w) for k,w in by_object.items()},
            "all":rank(keys,combined),
            "drop_one":{k:rank(keys,combined-w) for k,w in by_object.items()},
            "heat_only_sum":rank(keys,np.sum(heat_only,0)),
            "coarse_locations_given_set":{"max":float(dist.max()),
                                          "rms":float(np.sqrt(np.mean(dist**2)))}}


if __name__ == "__main__":
    print(json.dumps({"reference":score(11.,130,1800,10,7.),
                      "alternate":score(10.5,240,2400,12,6.8)},indent=2))
