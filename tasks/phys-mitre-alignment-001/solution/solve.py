import numpy as np, cv2, json, sys
from pathlib import Path

cv2.setNumThreads(1)


def lines(k, s):
    P = np.array(s["T"])
    inv = np.linalg.inv(s["K"]).T
    cap = cv2.VideoCapture("public/" + k + ".mp4")
    seg = []
    for i in range(48):
        ok, a = cap.read()
        g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
        l = cv2.createLineSegmentDetector().detect(g)[0].reshape(-1, 4)
        seg.append((i, l[np.linalg.norm(l[:, :2] - l[:, 2:], axis=1) > 30] + 0.5))
    XY = []
    for j, l in seg:
        T = P[j]
        x = np.c_[l.reshape(-1, 2), np.ones(len(l) * 2)] @ inv @ T[:3, :3].T
        p = x[:, :2] * (-T[2, 3] / x[:, 2:]) + T[:2, 3]
        L = np.linalg.norm(l[:, :2] - l[:, 2:], axis=1)
        XY.append(np.c_[p.reshape(-1, 4), L, np.full(len(l), j)])
    return np.vstack(XY)


def fit(p, size, debug=False):
    a, b = p[:, :2], p[:, 2:4]
    dx = b - a
    mid = (a + b) * 0.5
    angle = np.arctan2(dx[:, 1], dx[:, 0])
    axis = (np.rint(angle / (np.pi / 2)).astype(int) + 1) % 2
    angle = (angle + np.pi / 4) % (np.pi / 2) - np.pi / 4
    length = np.linalg.norm(dx, axis=1)
    theta = angle + axis * np.pi / 2
    norm = np.c_[np.cos(theta), np.sin(theta)]
    d = (norm * mid).sum(1)
    w = np.array(size)[axis] * 0.5
    side = np.sign(d)
    keep = (
        (abs(angle) < 0.23)
        & (abs(abs(d) - w) < 0.045)
        & (np.linalg.norm(mid, axis=1) < 1.3)
        & (length > 0.04)
    )
    a, b, axis, angle, length, side, w, wt = [
        v[keep] for v in (a, b, axis, angle, length, side, w, p[:, 4])
    ]
    trial = np.linspace(-0.22, 0.22, 1001)
    dist = np.sum(
        (wt**1.4)[:, None] * np.exp(-0.5 * ((angle[:, None] - trial) / 0.009) ** 2),
        axis=0,
    )
    t = trial[dist.argmax()]
    offset = np.zeros(2)
    for R in [0.02, 0.012, 0.007, 0.005]:
        for it in range(5):
            n = np.c_[np.cos(t + axis * np.pi / 2), np.sin(t + axis * np.pi / 2)]
            e = np.stack([(n * v).sum(1) - w * side - offset[axis] for v in [a, b]], 1)
            da = np.stack([(n[:, 0] * v[:, 1] - n[:, 1] * v[:, 0]) for v in [a, b]], 1)
            l = (
                wt
                / (1 + np.mean(e**2, 1) / R**2) ** 1.5
                / (1 + ((angle - t) / 0.025) ** 2)
            )
            J = np.c_[da.ravel(), -np.repeat(np.eye(2)[axis], 2, axis=0)]
            T = J.T * np.repeat(l, 2)
            v = np.linalg.solve(T @ J, -T @ e.ravel())
            t += v[0]
            offset += v[1:]
        if debug:
            print(R, np.rad2deg(t), offset * 1000)
    return np.rad2deg(t), offset


if __name__ == "__main__":
    d = json.load(open("public/survey.json"))
    answer = {}
    details = {}
    for k, s in d.items():
        p = lines(k, s)
        angle, offset = fit(p, s["size"])
        answer[k] = float(angle)
        details[k] = p
        details[k + "_offset"] = offset
        print(k, angle, offset, flush=True)
    np.savez_compressed("features.npz", **details)
    Path("answer.json").write_text(json.dumps(answer, indent=2) + "\n")
