"""Run the unchanged optical solver on additional, separately selected recordings.

Holdouts are never added to the scoring set and never used by the solver.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import rebuild as b
from PIL import Image

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path[:0] = [str(TASK / "solution"), str(TASK / "tests")]
import recover
from evaluate import grade, parse


def evaluate(path, key, rig, joints, folder):
    data, images, depth = b.extract(path, folder / "frames")
    b.rgb_encode(folder / "frames", folder / f"{key}.mp4")
    times = np.array([images[j] for j in sorted(images)])
    dts = np.asarray(sorted(depth))
    dt = dts[np.argmin(abs(times[:, None] - dts), 1)]
    Image.fromarray(np.vstack([depth[q] for q in dt])).save(
        folder / f"{key}_depth.png", compress_level=9
    )
    tr = b.transforms(data)
    cam, K = b.calibration(data, tr)
    if not np.allclose(K, rig["K"]):
        return {"compatible": False, "reason": "intrinsic change"}
    mt, points = b.markers(data)
    good = np.isfinite(np.concatenate(points, axis=1)).all(axis=(1, 2))
    frames = np.arange(
        b.PLAN["first_frame"], len(times) - b.PLAN["tail"], b.PLAN["stride"]
    )
    ids = [
        int(i) for i in frames if np.all(good[abs(mt - times[i]) <= b.PLAN["guard_s"]])
    ]
    if not ids:
        return {"compatible": False, "reason": "no complete marker window"}
    record = {"M": b.middle_poses(tr, cam, dt).tolist(), "query_frames": ids}
    # Commit to the pixel estimate before calculating any holdout labels.
    signal = recover.density(rig, recover.get_inputs(folder, key, record))
    estimate = recover.decode(signal, ids).round(6)
    ts, angles = b.angles_by_time(tr, joints)
    w = np.array(ids)[:, None] + np.arange(-2, 3)
    target = b.interp(ts, angles, times)[w].mean(1).round(6)
    if not np.isfinite(target).all() or np.max(abs(target)) > 150:
        return {
            "compatible": False,
            "reason": "external target outside the declared interval",
        }
    summary = grade(
        json.dumps({key: estimate.tolist()}), parse(json.dumps({key: target.tolist()}))
    )
    return {
        "compatible": True,
        "queries": len(ids),
        "grid_size": len(frames),
        "camera_max_frame_gap_ms": round(1000 * float(np.diff(times).max()), 3),
        "max_rgb_depth_delta_ms": round(1000 * float(abs(times - dt).max()), 3),
        **summary,
    }


def run(cache):
    plan = json.loads((HERE / "transfer-plan.json").read_text())
    assert b.digest(TASK / "solution/recover.py") == plan["solver"]
    screening = json.loads((HERE / "transfer-screen.json").read_text())
    eligible = [
        i
        for i in plan["file_ids"]
        if str(i) in screening and screening[str(i)]["valid_motion_and_coverage"]
    ][:2]
    assert len(eligible) == 2
    rig = json.loads((TASK / "environment/assets/rig.json").read_text())
    joints = b.model_joints(b.get(cache, "foldingrule.tar.gz", False))
    out = {}
    for i in eligible:
        path = cache / f"foldingrule{i:02d}_o.tar.gz"
        key = f"H{i:02d}"
        with tempfile.TemporaryDirectory() as temp:
            ref = evaluate(path, key, rig, joints, Path(temp))
        ref["source_sha256"] = b.digest(path)
        out[key] = ref
        print(
            key,
            ref.get("reward"),
            ref.get("overall_mae_deg"),
            file=sys.stderr,
            flush=True,
        )
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cache", type=Path)
    run(ap.parse_args().cache)
