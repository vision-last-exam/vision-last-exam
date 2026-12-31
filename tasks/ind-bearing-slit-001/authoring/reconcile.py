"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


from scipy.io import loadmat


def check():
    m = loadmat(raw/"variable.mat",squeeze_me=True)
    def edges(i):
        v = m["Track"+str(i)]
        indices = np.flatnonzero((v[1:]>2.6)&(v[:-1]<=2.6))+1
        return indices[np.r_[True,np.diff(indices)>12]]
    t = edges(5)
    # No data from the partial initial trigger are needed.
    frames = np.array(src["raw_indices"])
    sample = t[frames + src["trigger_offset"]]
    values = []
    for channel,marks in [(6,58),(1,32)]:
        points = edges(channel)
        assert sample[0] >= points[0] and sample[-1] <= points[-1]
        turns = np.interp(sample,points,np.arange(len(points)))/marks
        values.append(turns-turns[0])
    both = np.array(values).T
    assert np.allclose(both[1:],np.array([recorded[k] for k in sorted(recorded)]),
                       atol=5.1e-8,rtol=0)
    cap = cv.VideoCapture(str(raw/"rpm_variable.avi"))
    for files, ids in (("reference.png",src["calibration_indices"]),("scan.png",frames)):
        strip = cv.imread(str(assets/files),0)
        for n, frame in enumerate(ids):
            assert cap.set(cv.CAP_PROP_POS_FRAMES,int(frame))
            ok, scene = cap.read()
            assert ok and int(cap.get(cv.CAP_PROP_POS_FRAMES)) == frame+1
            assert np.array_equal(scene[src["row"],:,0],strip[n])
    cap.release()
    print("Two optical counts and all scan lines agree.")


if __name__ == "__main__":
    check()
