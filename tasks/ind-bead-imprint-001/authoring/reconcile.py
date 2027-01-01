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


from scipy.spatial.transform import Rotation


def check():
    answers = {}
    for name, trial in src["takes"].items():
        folder = raw/trial["take"]
        for fn, fingerprint in trial["files"].items():
            assert sha(folder/fn)==fingerprint
        x = np.load(folder/"true_start_T_currs.npy",allow_pickle=False)
        assert np.allclose(x[0],np.eye(4)) and len(x)==trial["count"]
        if name == "calibration":
            continue
        angles = Rotation.from_matrix(x[:,:3,:3]).as_rotvec(degrees=True)
        masks = np.load(folder/"contact_masks.npy",allow_pickle=False).astype(bool)
        for i,r in enumerate(angles):
            delivered = cv.imread(str(assets/name/f"M{i:03d}.png"),0)
            assert np.array_equal(masks[i].squeeze(),delivered>0)
            if i:
                answers[f"{name}{i:03d}"] = r.round(9).tolist()
    assert answers.keys() == recorded.keys()
    assert max(np.max(np.abs(np.subtract(answers[k],recorded[k]))) for k in answers) < 1.e-8
    print("All six runs, 452 masks and 446 measured orientations agree.")


if __name__ == "__main__":
    check()
