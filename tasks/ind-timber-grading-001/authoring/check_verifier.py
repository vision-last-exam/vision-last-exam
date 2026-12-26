"""Exercise the release verifier and its exact Euclidean and JSON boundaries."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import cv2 as cv
import numpy as np
from scipy.ndimage import distance_transform_edt

from audit import ROOT, score


def check(folder):
    assert score(folder, None)["reward"] == 0
    subprocess.run(["bash", "solution/solve.sh"], cwd=ROOT, check=True,
                   env=dict(os.environ, VLE_WORKSPACE_DIR=str(folder)))
    path = folder / "answer.json"
    oracle = json.loads(path.read_text())
    assert score(folder, oracle)["reward"] == 1
    assert score(folder, {k: v[::-1] for k, v in oracle.items()})["reward"] == 1
    boundary = copy.deepcopy(oracle)
    outside = copy.deepcopy(oracle)
    n = 0
    for key, objects in oracle.items():
        if not objects:
            clear = key
            continue
        mask = cv.imread(str(ROOT / f"tests/masks/{key}.png"), cv.IMREAD_GRAYSCALE)
        for i, obj in enumerate(objects):
            cx, cy = obj["point"]
            component = mask == mask[cy, cx]
            ys, xs = np.where(component)
            x0, y0 = max(0, xs.min()-20), max(0, ys.min()-20)
            roi = component[y0:ys.max()+21, x0:xs.max()+21]
            distance2 = np.rint(distance_transform_edt(~roi)**2)
            for dist, pred in ((256, boundary), (257, outside)):
                y, x = np.argwhere(distance2 == dist)[0]
                pred[key][i]["point"] = [int(x+x0), int(y+y0)]
            n += 1
    assert score(folder, boundary)["reward"] == 1
    assert score(folder, outside)["matched"] == 0
    key = next(k for k, v in oracle.items() if len(v) >= 2 and
               v[0]["defect_type"] == v[1]["defect_type"])
    first, second, *rest = oracle[key]
    for bad in ([first, *rest], [first, first, *rest], [first, {**first, "point":
                [first["point"][0]+1, first["point"][1]]}, *rest],
                [first, second, second, *rest], [outside[key][0], second, *rest]):
        assert score(folder, {**oracle, key: bad})["reward"] == 0
    for pt in (None, [True, False], [-1, 42], [2304, 12], [500, 1024], "42,12",
               [float(c) for c in first["point"]], [0, 0, 1]):
        assert score(folder, {**oracle, key: [{**first, "point": pt}, second, *rest]})["reward"] == 0
    intact = next(k for k, rows in oracle.items() if rows and rows[0]["defect_type"] == "intact_knot")
    for legacy in ("live_knot", "dead_knot"):
        wrong_grade = copy.deepcopy(oracle)
        wrong_grade[intact][0]["defect_type"] = legacy
        assert score(folder, wrong_grade)["reward"] == 0
    wrong = next(t for t in ("crack", "resin") if t != first["defect_type"])
    for invalid in ({**oracle, clear: [first]}, {**oracle, clear: None},
                    {**oracle, key: [{**first, "defect_type": wrong}, second, *rest]},
                    {**oracle, key: [{**first, "extra": 1}, second, *rest]},
                    {**oracle, "extra": []}, {k: v for k, v in oracle.items() if k != key}):
        assert score(folder, invalid)["reward"] == 0
    answer = json.dumps(oracle).encode()
    path.write_bytes(answer.ljust(65536))
    assert score(folder, None)["reward"] == 1
    for payload in (b"{", b"\xff", answer.ljust(65537),
                    ('{"' + clear + '":[],' + json.dumps(oracle)[1:]).encode()):
        path.write_bytes(payload)
        assert score(folder, None)["reward"] == 0
    print(f"All {n} masks accepted distance 16 and rejected sqrt(257).")
    print("Oracle 1, reverse order 1, missing 0, one miss 0, duplicate 0, wrong grade 0.")
    print("65536 bytes accepted. Oversized, incomplete and malformed answers rejected.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
