"""Usage: python3 authoring/recompute.py /path/to/original/power_drill.zip"""

from pathlib import Path
import json, hashlib, pickle, sys, zipfile, io
import numpy as np
from scipy.spatial.transform import Rotation


class Data(pickle.Unpickler):
    def find_class(self, mod, name):
        allowed = {
            ("numpy", "dtype"): np.dtype,
            ("numpy", "ndarray"): np.ndarray,
            ("numpy.core.multiarray", "_reconstruct"): np._core.multiarray._reconstruct,
        }
        return allowed[mod, name]


def check(src, folder):
    if (
        hashlib.sha256(src.read_bytes()).hexdigest()
        != "76577489015018fb5cc714d8d4c36ed46a9f227aa33fb943fab81e42f61cbb4b"
    ):
        raise ValueError("Unrecognized release")
    info = json.loads((folder / "authoring/draw.json").read_text())
    with zipfile.ZipFile(src) as z:
        raw = z.read("035_power_drill/dataset_0/synced_data.npy")
        a = Data(io.BytesIO(raw[128:])).load().item()
        import cv2 as cv

        movie = cv.VideoCapture(str(folder / "environment/assets/touch.mp4"))
        start = info["index"] + info["shift"] - 120
        scores = []
        for k in range(start, start + 241, 4):
            ok, bgr = movie.read()
            assert ok
            img = cv.imdecode(
                np.frombuffer(
                    z.read("035_power_drill/dataset_0/" + a["digit_frames"][k]),
                    np.uint8,
                ),
                1,
            )
            scores.append(cv.PSNR(img, bgr))
        assert not movie.grab()
        assert min(scores) > 30, min(scores)
        print("61 frames checked, minimum PSNR", min(scores))
    mats = a["poses"]
    u, v = mats["DIGIT"], mats["035_power_drill"]
    A = Rotation.from_quat(u[:, 3:])
    B = Rotation.from_quat(v[:, 3:]).inv()
    X = B.apply(1000 * (u[:, :3] - v[:, :3]) + A.apply([0, 0, -22]))
    R = (B * A).as_matrix()
    data = np.genfromtxt(
        folder / "environment/assets/poses.csv", delimiter=",", skip_header=1, dtype=str
    )
    for n, label in zip(info["eligible"], info["labels"]):
        idx = np.arange(n - 120, n + 121, 4)
        x = (X[idx] - X[idx[0]]) @ R[idx[0]]
        r = R[idx[0]].T @ R[idx]
        candidate = data[data[:, 0] == label, 2:].astype(float)
        assert np.max(abs(candidate - np.c_[x, r.reshape(-1, 9)])) < 0.0000001
    return {"log": info["labels"][info["eligible"].index(info["index"])]}


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]), Path(__file__).resolve().parents[1])))
