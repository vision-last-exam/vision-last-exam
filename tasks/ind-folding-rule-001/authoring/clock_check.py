"""Audit the reference clocks and the effect of the marker-coverage gate.

Use the same cache directory as rebuild.py. The published recording IDs and
absolute clocks are never installed in the agent environment.
"""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import rebuild as r

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
import recover


def audit(cache):
    assets = TASK / "environment/assets"
    rig = json.loads((assets / "rig.json").read_text())
    records = json.loads((assets / "takes.json").read_text())
    gt = json.loads((TASK / "tests/gt.json").read_text())
    joints = r.model_joints(r.get(cache, "foldingrule.tar.gz", False))
    report = {}
    for item in r.PLAN["jobs"]:
        key = item["id"]
        entry = records[key]
        ts = np.array(entry["rgb_ms"]) * 0.001
        # Use filename stamps rather than the regularized MP4 playback time.
        with tempfile.TemporaryDirectory() as scratch:
            p = r.get(cache, item["source"], False)
            data, _, _ = r.extract(p, Path(scratch), True)
            with r.tarfile.open(p, "r:gz") as z:
                first = next(m.name for m in z if "/camera_rgb/000000-" in m.name)
            ts = ts + float(Path(first).stem.split("-")[1])
        tr = r.transforms(data)
        joint_t, clock_angles = r.angles_by_time(tr, joints)
        pub_t, pub_angles = r.recorded(data)
        anchors = np.arange(
            r.PLAN["first_frame"], len(ts) - r.PLAN["tail"], r.PLAN["stride"]
        )
        idx = np.isin(anchors, entry["query_frames"])
        groups = anchors[:, None] + np.arange(-2, 3)

        def average(t, joint_t=joint_t, clock_angles=clock_angles, groups=groups):
            return r.interp(joint_t, clock_angles, t)[groups].mean(1)

        timed = average(ts)
        assert abs(timed[idx] - np.asarray(gt[key])).max() < 0.00006
        inp = recover.get_inputs(assets, key, entry)
        pred = recover.decode(recover.density(rig, inp), anchors)
        error = np.abs(pred - timed)
        high = (error > r.PLAN["max_deg"]).any(axis=1)
        raw = r.interp(joint_t, clock_angles, pub_t)
        diff = np.abs(pub_angles - raw)
        audit = {
            "nominal_grid_count": len(anchors),
            "scored_grid_count": int(idx.sum()),
            "over_limit_without_gate": anchors[high].tolist(),
            "over_limit_with_gate": anchors[idx & high].tolist(),
            "max_abs_clock_vs_public_table_deg": diff.max(axis=0).round(6).tolist(),
            "max_error_full_grid_deg": float(error.max()),
            "max_error_scored_grid_deg": float(error[idx].max()),
            "time_sensitivity_deg": {},
        }
        for dt in [-0.001, 0.001, -0.005, 0.005, -0.010, 0.010]:
            delta = np.abs(average(ts + dt) - timed)[idx]
            audit["time_sensitivity_deg"][str(round(dt * 1000))] = {
                "maximum": float(delta.max()),
                "mean": float(delta.mean()),
            }
        if np.max(diff) > 0.01:
            # This register reports the original table's deviation. No shift
            # estimate enters the construction of the score or the solver.
            ref = np.zeros(len(pub_t), bool)
            ref[(pub_t - pub_t[0] >= 1.72) & (pub_t - pub_t[0] <= 5.78)] = True
            inds = np.flatnonzero(ref & (np.arange(len(pub_t)) < len(pub_t) - 3))
            audit["diagnostic_interval_seconds"] = [1.72, 5.78]
            audit["diagnostic_interval_rows"] = len(inds)
            audit["black_max_abs_vs_timed_at_offset_samples"] = {
                str(k): float(abs(pub_angles[inds, 1] - raw[inds + k, 1]).max())
                for k in range(4)
            }
            audit["black_missing_pose_stamps_relative_s"] = [
                round(float(t - pub_t[0]), 6)
                for t in pub_t[1:]
                if t not in set(tr[r.BODIES[2]][:, 0])
            ]
        report[key] = audit
        print(key, "finished", file=sys.stderr, flush=True)
    return report


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
