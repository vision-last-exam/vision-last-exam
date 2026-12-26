"""Identify reversals from discontinuities that vanish if a segment is flipped."""

import sys, cv2, numpy as np, json
from scipy.spatial.distance import cdist
from pathlib import Path


def solve(file, w=96):
    v = cv2.VideoCapture(str(file))
    frames = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        frames.append(cv2.resize(f, (w, round(w * 0.78)), interpolation=cv2.INTER_AREA))
    v.release()
    x = np.stack(frames).reshape(len(frames), -1).astype(float)
    x -= x.mean(axis=1, keepdims=True)
    x /= x.std(axis=1, keepdims=True)
    d = cdist(x, x, "cityblock") / x.shape[1]
    # Compare two joining edges before/after reversing each possible segment.
    n = len(x)
    a, b = np.triu_indices(n - 2, k=1)
    a += 1
    b += 1
    o = d[a - 1, a] + d[b, b + 1]
    h = d[a - 1, b] + d[a, b + 1]
    candidates = np.argsort(o / h)[::-1]
    spans = []
    for i in candidates:
        if o[i] / h[i] < 1.25:
            break
        l, r = int(a[i]), int(b[i])
        if any(l <= v + 1 and r >= u - 1 for u, v in spans):
            continue
        spans.append((l, r))
        print((l + 1, r + 1), round(o[i] / h[i], 3))
    return {"bounds": [t + 1 for pair in sorted(spans) for t in pair]}


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(solve(sys.argv[1])) + "\n")
