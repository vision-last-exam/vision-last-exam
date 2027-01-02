"""Reduced visual estimators on the submitted inputs. Mocap used only for reporting."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation, Slerp

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import solve as s
from check import events, ts, frames, truth, log, poses

work = root / "environment/assets"
actual = np.sort(events(ts[frames])[0], axis=1)
centres = np.array(log["centres_m"])
survey = np.array([o["frame"] for o in log["survey"]])
rot = np.array([o["R"] for o in log["survey"]])


def report(tag, f, R):
    ids = np.searchsorted(f, frames)
    P = {int(k): (r, centres[k]) for k, r in zip(f, R)}
    edges = s.links(log, P)
    correct = (np.array(edges) == actual).all(1)
    ans, ties = s.optimize(edges, len(log["caches"]))
    errors = np.degrees(
        Rotation.from_matrix(
            poses(ts[frames])[0].transpose(0, 2, 1) @ R[ids]
        ).magnitude()
    )
    print(
        tag,
        "links",
        correct.sum(),
        "of",
        len(frames),
        "count hits",
        sum(x == y for x, y in zip(ans["counts"], truth["counts"])) if ans else 0,
        "pair",
        ans["pair"] if ans else None,
        "ties",
        ties,
        "reward",
        int(ties == 1 and truth == ans),
        "deg median/max",
        np.percentile(errors, [50, 100]).round(3),
        flush=True,
    )


def benchmark():
    t = np.asarray(log["times_s"])
    report("fixed orientation", frames, np.repeat(rot[:1], len(frames), axis=0))
    report("nearest survey", frames, rot[np.abs(t[frames, None] - t[survey]).argmin(1)])
    report(
        "SLERP",
        frames,
        Slerp(t[survey], Rotation.from_matrix(rot))(
            np.clip(t[frames], t[survey[0]], t[survey[-1]])
        ).as_matrix(),
    )
    for w in (15, 21, 29):
        tracks = s.track(work, log, w)
        f, i, j, u = tracks
        ir = np.searchsorted(f, survey)
        init, _ = s.initialize(f, i, j, u, ir, centres[survey])
        report("essential chain " + str(w), f, s.correction(f, init, ir, rot))
        v = np.c_[u, np.ones(len(u))]
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        indices = [np.where(i == k)[0] for k in range(len(f))]
        R = [np.eye(3)]
        for a, b in zip(indices, indices[1:]):
            _, x, y = np.intersect1d(j[a], j[b], return_indices=True)
            U, _, V = np.linalg.svd(v[b[y]].T @ v[a[x]])
            R.append(R[-1] @ (U @ np.diag([1, 1, np.linalg.det(U @ V)]) @ V).T)
        report("bearing rotation " + str(w), f, s.correction(f, np.array(R), ir, rot))
        ans, ties, edges, p = s.recover(work, w, tracks)
        report("bundle " + str(w), f, np.array([p[k][0] for k in f]))


if __name__ == "__main__":
    benchmark()
