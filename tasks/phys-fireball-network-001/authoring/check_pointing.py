"""Re-fit station C using one blind trial's ray estimates, with two pointings."""

import runpy, json
from pathlib import Path
import numpy as np

t = Path(__file__).resolve().parents[1]
s = runpy.run_path(str(t / "solution/solve.py"))
f = t / "environment/assets"
cams = s["load"](f)
A, B, C = map(s["stars"], cams)
s["findpose"](cams)
d, i = s["cKDTree"](A).query(C @ cams[2]["rotation"].T)
sel = d < 0.0018
u = json.loads((t / "authoring/repeat_measurements.json").read_text())
w = {k: np.array(v) for k, v in u["measured"].items()}
target = np.array(json.loads((t / "tests/gt.json").read_text())["position"])
for label, b, c in [
    ("trial", u["R_B"], u["R_C"]),
    ("star-constrained", cams[1]["rotation"], cams[2]["rotation"]),
]:
    residual = np.degrees(
        np.arccos(np.clip((A[i[sel]] * (C[sel] @ np.array(c).T)).sum(1), -1, 1))
    )
    tracks = [
        (w["T"], w[k] @ np.array(r).T)
        for k, r in zip("ABC", (cams[0]["rotation"], b, c))
    ]
    x = s["position"](cams, tracks, 7, 11.01)
    print(
        label,
        "star offsets (deg)",
        residual,
        "recovered C",
        x,
        "error (km)",
        np.linalg.norm(x - target),
    )
