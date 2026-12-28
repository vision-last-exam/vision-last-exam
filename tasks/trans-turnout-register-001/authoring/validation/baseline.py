from pathlib import Path
import cv2
from scipy.cluster.hierarchy import linkage, cut_tree
from scipy.spatial.distance import squareform
import numpy as np
import json

HERE = Path(__file__).resolve().parent
records = json.loads((HERE / "records.json").read_text())
ids = sorted(records)
labels = np.array([records[i]["frame"] for i in ids])
cv2.setNumThreads(2)


def measure():
    files = [np.fromfile(HERE.parents[1] / "environment/assets" / i, dtype=np.uint8) for i in ids]
    gray = [cv2.imdecode(x, 0) for x in files]
    sift = cv2.SIFT_create(nfeatures=550, contrastThreshold=0.012)
    features = [sift.detectAndCompute(g, None) for g in gray]
    scores = np.zeros((3, len(ids), len(ids)))
    for i, (ki, di) in enumerate(features):
        for j, (kj, dj) in enumerate(features[:i]):
            matches = cv2.BFMatcher().knnMatch(di, dj, k=2)
            good = [m for m, n in matches if m.distance < 0.8 * n.distance]
            scores[0, i, j] = len(good)
            scores[1, i, j] = len(good) / (len(ki) * len(kj)) ** 0.5
            if len(good) < 4:
                continue
            a = np.float32([ki[m.queryIdx].pt for m in good])
            b = np.float32([kj[m.trainIdx].pt for m in good])
            _, mask = cv2.findHomography(a, b, cv2.RANSAC, 4.0, maxIters=500)
            if mask is not None:
                scores[2, i, j] = np.sum(mask)
    return scores + scores.transpose(0, 2, 1)


def assess(S):
    target = labels[:, None] == labels[None, :]
    for name, D in zip(("matches", "normalized", "inliers"), S):
        print(name, "top-one", np.sum(labels[D.argmax(1)] == labels), "/", len(ids))
        U = np.max(D) - D
        np.fill_diagonal(U, 0)
        for best in ("average", "single", "complete"):
            C = cut_tree(linkage(squareform(U), method=best), n_clusters=17).ravel()
            actual = C[:, None] == C[None, :]
            right = np.all(actual == target, axis=1)
            print(
                best,
                "exact groups",
                len(set(labels[right])),
                "/17",
                "pair errors",
                np.count_nonzero(actual != target) // 2,
            )


if __name__ == "__main__":
    assess(measure())
