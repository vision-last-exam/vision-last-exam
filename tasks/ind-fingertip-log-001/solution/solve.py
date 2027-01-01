from pathlib import Path
import numpy as np
import cv2 as cv
import sys, csv, json


def signals(folder):
    cap = cv.VideoCapture(str(folder / "touch.mp4"))
    pictures = []
    while cap.grab():
        pictures.append(
            cv.resize(cap.retrieve()[1], (120, 160), interpolation=cv.INTER_AREA)
        )
    rows = {}
    with (folder / "poses.csv").open() as f:
        for l, t, *v in list(csv.reader(f))[1:]:
            data = rows.setdefault(l, np.empty((61, 12)))
            data[int(t)] = np.float64(v)
    x = np.stack([rows[k] for k in sorted(rows)])
    return np.array(pictures), x[:, :, :3], x[:, :, 3:].reshape(-1, 61, 3, 3)


def ridges(clip):
    out = []
    for i, frame in enumerate(clip):
        b, g, r = cv.split(frame.astype("float32"))
        p = b - r
        B = cv.GaussianBlur(p, (5, 5), 1.1)
        K = B - cv.GaussianBlur(p, (0, 0), 9)
        x = np.arange(14, 80)
        y = K[25:125, 14:80].argmax(0) + 25
        val = K[y, x]
        idx = val > 13
        if idx.sum() < 6:
            continue
        for j0 in range(2):
            if idx.sum() < 6:
                break
            m = np.polyfit(x[idx] - 44, y[idx], 1, w=val[idx])
            idx = (val > 12) & (abs(y - np.polyval(m, x - 44)) < 5)
        if idx.sum() > 13:
            out.append([i, m[1], m[0], idx.sum(), val[idx].mean()])
    return np.array(out)


def fit(a, p, r, w=16, h=19, first=27, last=42, threshold=26, index=0):
    # In the middle of the stroke a narrow blue lip sweeps through the imprint.
    # Estimate its image coordinates independently in each visible picture.
    y = ridges(a)
    y = y[(y[:, 0] >= first) & (y[:, 0] <= last) & (y[:, 4] > threshold)]
    i = y[:, 0].astype(int) + index
    # The image column x=44 is near the middle of the shared visible segment.
    points = np.c_[
        np.full(len(i), -15.5 * w / 120), (79.5 - y[:, 1]) * h / 160, np.zeros(len(i))
    ]
    traces = p[:, i] + np.einsum("ktij,tj->kti", r[:, i], points)
    basis = r[:, i].mean(1)
    local = np.einsum("kji,ktj->kti", basis, traces - traces.mean(1)[:, None])
    # A point can move along a fixed groove. Only normal displacement and
    # motion out of the local tangent surface count against that hypothesis.
    slope = np.mean(y[:, 2]) * h / 160 / (w / 120)
    across = local[:, :, 1] + local[:, :, 0] * slope
    return np.sqrt(
        np.mean(across**2 / (1 + slope * slope) + local[:, :, 2] ** 2, axis=1)
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    costs = fit(*signals(folder))
    (folder / "answer.json").write_text(
        json.dumps({"log": chr(65 + int(np.argmin(costs)))}) + "\n"
    )
