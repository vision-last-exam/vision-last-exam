"""Diagnostic figure for reviewers. The left panel is one published radiograph."""
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def plot():
    h, w = 495, 1092
    panel = np.full((h, w, 3), (31, 27, 25), np.uint8)

    def text(x, y, label, color=(236, 235, 228), scale=.51, weight=1):
        cv.putText(panel, label, (x, y), cv.FONT_HERSHEY_SIMPLEX,
                   scale, color, weight, cv.LINE_AA)

    a = cv.imread(str(ROOT / "environment/assets/xray_000.png"), -1)
    x = a.astype(float)/40000-.1
    view = np.uint8(np.clip(x / np.percentile(x, 99.8), 0, 1)*245)
    panel[52:432, 8:486] = cv.cvtColor(view, cv.COLOR_GRAY2BGR)
    text(32, 33, "One view   /   0 degrees", scale=.64)
    text(520, 33, "Clearance in the published air mask", scale=.64)
    with np.load(ROOT / "tests/clearance.npz") as data:
        rad = np.sqrt(data["d2"].astype(float))
        origin = data["origin_xyz"]
    pitch = .228093852
    paths = [json.loads((ROOT / "tests/gt.json").read_text())["probe"],
             json.loads((HERE / "oracle.json").read_text())["probe"],
             json.loads((HERE / "visual.json").read_text())["probe"],
             json.loads((HERE / "previous_visual.json").read_text())["probe"]]
    colours = [(194, 212, 53), (63, 206, 253), (128, 117, 246), (236, 169, 159)]
    y = lambda value: int(round(308-72*value))
    for level, desc in [(3., "3 mm"), (2., "2 mm"), (1., "1 mm"),
                        (.40, "0.40"), (0., "0")]:
        color = (105, 93, 81) if desc != "0.40" else (180, 179, 170)
        cv.line(panel, (590, y(level)), (1050, y(level)), color, 1)
        text(524, y(level)+4, desc, scale=.46)
    for j, (q, color, name) in enumerate(zip(paths, colours, ["Label optimum", "Images only", "Astra High", "Earlier High"])):
        # Draw all paths in the same direction as the closest reference endpoints.
        if np.linalg.norm(np.subtract(q[::-1], paths[0])) < np.linalg.norm(np.subtract(q, paths[0])):
            q = q[::-1]
        pts = np.linspace(*q, 513)
        field = ndi.map_coordinates(rad, (pts-origin).T[::-1], order=1)*pitch
        axis = np.array([[590+460*i/512, y(z)] for i, z in enumerate(field)], dtype="i")
        cv.polylines(panel, [axis], False, color, 2, cv.LINE_AA)
        m = 3669.786/(3669.786 + pts[:, 1]-238.5)
        xy = np.c_[246+(pts[:, 0]-238.5)*m, 241.5+(pts[:, 2]-189.5)*m]
        cv.polylines(panel, [np.rint(xy).astype("i")], False, color, 2, cv.LINE_AA)
        length = np.linalg.norm(pts[0]-pts[-1])*pitch
        text(523, 363+30*j, name, color)
        text(696, 363+30*j, f"{length:.2f} mm long     min {field.min():.3f} mm", color)
    text(579, 330, "A", scale=.45)
    text(1039, 330, "B", scale=.45)
    text(758, 330, "513 samples", scale=.45)
    return panel


if __name__ == "__main__":
    cv.imwrite(str(HERE / "evidence.png"), plot())
