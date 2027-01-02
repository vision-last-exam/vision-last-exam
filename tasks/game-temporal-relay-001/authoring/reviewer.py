"""One-way LK depth control from review 6572674580, on both old and new schedules."""
from pathlib import Path
import json, sys
import numpy as np, cv2 as cv

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import solve as old

cv.setNumThreads(2)


def control(images, refs, frames, K, D, w):
    poses = {}
    for a, rot, C, depth in refs:
        corners = cv.goodFeaturesToTrack(
            images[a], 800, 0.01, 8, mask=np.uint8(depth > 0)
        ).reshape(-1, 2)
        x, y = corners.round().astype(int).T
        q = cv.undistortPoints(corners[:, None], K, D).reshape(-1, 2)
        world = (
            np.column_stack([q, np.ones(len(x))]) * (depth[y, x] / 5000)[:, None]
        ) @ rot.T + C
        for step in [-1, 1]:
            p, X = corners, world
            for i in range(a + step, a + step * 60, step):
                if i < 0 or i >= len(images) or len(p) < 8:
                    break
                b, m, _ = cv.calcOpticalFlowPyrLK(
                    images[i - step], images[i], p, None, winSize=(w, w), maxLevel=3
                )
                ok = m.ravel().astype(bool)
                p, X = b[ok], X[ok]
                if i not in frames or len(p) < 8:
                    continue
                cv.setRNGSeed(391 + i)
                ok, rv, t, ii = cv.solvePnPRansac(X, p.astype(float), K, D)
                if ok and len(ii) > poses.get(i, (0, 0, 0))[2]:
                    R = cv.Rodrigues(rv)[0].T
                    poses[i] = (R, -R @ t.ravel(), len(ii))
    return poses


def inputs(work):
    log = json.loads((work / "log.json").read_text())
    cap = cv.VideoCapture(str(work / "scan.avi"))
    a = []
    while True:
        ok, z = cap.read()
        if not ok:
            break
        a.append(cv.cvtColor(z, cv.COLOR_BGR2GRAY))
    cap.release()
    assert len(a) == len(log["times_s"])
    refs = [
        (
            u["frame"],
            np.array(u["R"]),
            np.array(u["C"]),
            cv.imread(str(work / u["depth"]), cv.IMREAD_UNCHANGED),
        )
        for u in log["survey"]
    ]
    return log, a, refs


def run():
    prior = Path(sys.argv[1])
    original, im, refs = inputs(prior / "environment/assets")
    oldtruth = json.load(open(prior / "tests/gt.json"))
    oldlinks = json.load(open(prior / "authoring/measurements.json"))["contact"]
    from check import log as new, truth as newgt, events, frames, ts

    links = events(ts[frames])[0].tolist()
    frames = {v["frame"] for log in (new, original) for v in log["pulses"]}
    for w in [15, 21, 29]:
        poses = control(
            im, refs, frames, np.array(original["K"]), np.array(original["D"]), w
        )
        for key, z, reference, gt in [
            ("old", original, oldlinks, oldtruth),
            ("fresh", new, links, newgt),
        ]:
            n = sum(p["frame"] in poses for p in z["pulses"])
            if n < 104:
                print(key, w, "available", n)
                continue
            pred = old.links(z, poses)
            answer, ties = old.optimize(pred, 44)
            bad = [
                i + 1
                for i, (v, y) in enumerate(zip(reference, pred))
                if tuple(sorted(v)) != y
            ]
            print(
                key,
                w,
                "poses",
                n,
                "wrong",
                bad,
                "ties",
                ties,
                "reward",
                int(gt == answer and ties == 1),
                flush=True,
            )


if __name__ == "__main__":
    run()
