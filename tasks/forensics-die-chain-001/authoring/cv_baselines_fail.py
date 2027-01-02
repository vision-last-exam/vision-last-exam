"""Independent image-matching baselines. Read the answer key only after prediction."""

import cv2 as cv
import json
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "environment/assets"
cv.setNumThreads(1)


def describe(p):
    x = cv.imread(str(p), 0)
    mask = cv.erode((x > 0).astype("uint8"), np.ones((33, 33), "uint8"))
    desc = [
        extractor.detectAndCompute(x, mask)
        for extractor in (cv.SIFT_create(1600), cv.ORB_create(1800))
    ]
    y = cv.resize(x, (192, 192), interpolation=cv.INTER_AREA).astype("float32")
    grad = cv.magnitude(cv.Sobel(y, 5, 1, 0), cv.Sobel(y, 5, 0, 1))
    for u in (y, grad):
        polar = cv.warpPolar(u, (80, 360), (95.5, 95.5), 83, cv.INTER_LINEAR)
        polar -= polar.mean()
        desc.append(np.fft.rfft(polar / np.linalg.norm(polar), axis=0))
    return desc


def inliers(a, b, norm):
    pairs = cv.BFMatcher(norm).knnMatch(a[1], b[1], k=2)
    m = [u for u, v in pairs if u.distance < 0.8 * v.distance]
    if len(m) < 3:
        return 0
    p = np.float32([a[0][u.queryIdx].pt for u in m])
    q = np.float32([b[0][u.trainIdx].pt for u in m])
    mat, ok = cv.estimateAffinePartial2D(
        p, q, method=cv.RANSAC, ransacReprojThreshold=4
    )
    return int(ok.sum()) if mat is not None else 0


def compare(a, b):
    return [inliers(a[0], b[0], cv.NORM_L2), inliers(a[1], b[1], cv.NORM_HAMMING)] + [
        float(np.fft.irfft((a[k].conj() * b[k]).sum(axis=1), n=360).max())
        for k in (2, 3)
    ]


if __name__ == "__main__":
    results = {
        n: dict(prediction={}, ranking={})
        for n in ("SIFT_RANSAC", "ORB_RANSAC", "polar_NCC", "masked_Sobel_NCC")
    }
    for face, side in [("obverse", "obv"), ("reverse", "rev")]:
        query = describe(DATA / f"q_{side}.png")
        scores = {
            p.name[:3]: compare(query, describe(p))
            for p in sorted(DATA.glob(f"c*_{side}.png"))
        }
        for k, result in enumerate(results.values()):
            order = sorted(scores, key=lambda i: -scores[i][k])
            result["ranking"][face] = {i: scores[i][k] for i in order}
            result["prediction"][face + "_match"] = order[0]
    expected = json.loads((ROOT / "tests/expected.json").read_text())
    for name, result in results.items():
        result["reward"] = int(result["prediction"] == expected)
        result["true_ranks"] = [
            list(result["ranking"][k.split("_")[0]]).index(v) + 1
            for k, v in expected.items()
        ]
        print(name, result["prediction"], result["true_ranks"], result["reward"])
    Path(__file__).with_name("baseline_results.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
