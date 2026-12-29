"""Regenerate diagnostic sensitivity values, using the same source cache as rebuild.py."""

import argparse
import json
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

D = Path(__file__).resolve().parent
root = D.parents[1]
sys.path[:0] = [str(root / "tests"), str(root / "authoring")]
import evaluate
import rebuild


def read(p):
    return json.loads(p.read_text())


def variant_inputs(source):
    shifts = {k: {} for k in [-10, -5, -1, 0, 1, 5, 10]}
    archived = {}
    js = rebuild.model_joints(rebuild.get(source, "foldingrule.tar.gz", False))
    for job in rebuild.PLAN["jobs"]:
        key = job["id"]
        path = rebuild.get(source, job["source"], False)
        with tempfile.TemporaryDirectory() as tmp:
            data, _, _ = rebuild.extract(path, Path(tmp), True)
        with tarfile.open(path, "r:gz") as z:
            ts = sorted(
                float(Path(m.name).stem.split("-")[1])
                for m in z
                if "/camera_rgb/" in m.name and m.name.endswith(".png")
            )
        t = np.array(ts)
        jt, jq = rebuild.angles_by_time(rebuild.transforms(data), js)
        windows = np.array(job["anchors"])[:, None] + np.arange(-2, 3)
        for dt, table in shifts.items():
            table[key] = (
                rebuild.interp(jt, jq, t + dt * 0.001)[windows]
                .mean(1)
                .round(6)
                .tolist()
            )
        original_times, recorded = rebuild.recorded(data)
        archived[key] = (
            rebuild.interp(original_times, recorded, t)[windows]
            .mean(1)
            .round(6)
            .tolist()
        )
    return shifts, archived


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cache", type=Path)
    args = ap.parse_args()
    a = read(D / "answer.json")
    r = read(D / "trial.json")["score"]
    takes = read(root / "environment/assets/takes.json")
    gt = read(root / "tests/gt.json")

    def brief(candidate, target):
        score = evaluate.grade(
            json.dumps(candidate), evaluate.parse(json.dumps(target))
        )
        assert score["valid_format"]
        sig = [(k, c, z) for k, v in score["metrics"].items() for c, z in v.items()]
        return {
            "reward": score["reward"],
            "overall_mae_deg": score["overall_mae_deg"],
            "max_error_deg": score["overall_max_deg"],
            "worst_signal_mean_deg": max(z["mae_deg"] for k, c, z in sig),
            "failed": {k + "-" + c: z["mae_deg"] for k, c, z in sig if not z["pass"]},
        }

    out = {
        "official_submission": brief(a, gt),
        "time_offsets_ms": {},
        "diagnostics": {},
        "by_channel": {},
        "mae_limit_sensitivity": {},
    }
    for k in gt:
        dx = np.array(a[k]) - np.array(gt[k])
        out["by_channel"][k] = [
            {
                "name": name,
                "negative": int((col < 0).sum()),
                "positive": int((col > 0).sum()),
                "n": len(col),
                "signed_mean": float(col.mean()),
                "leave_one_out_mae_range": [
                    float(x)
                    for x in [
                        np.min((np.sum(abs(col)) - abs(col)) / (len(col) - 1)),
                        np.max((np.sum(abs(col)) - abs(col)) / (len(col) - 1)),
                    ]
                ],
            }
            for col, name in zip(dx.T, ["clear", "black"])
        ]
    for limit in [2.5, 3.0, 3.25, 3.5, 3.6, 3.75, 4.0, 4.25]:
        out["mae_limit_sensitivity"][str(limit)] = sum(
            z["max_deg"] <= 10 and z["mae_deg"] <= limit
            for v in r["metrics"].values()
            for z in v.values()
        )
    for var in ("coarse_deg", "physical_deg", "alt_camera_deg"):
        estim = {}
        for k in a:
            idx = np.array(takes[k]["query_frames"])[:, None] + np.arange(-2, 3)
            ts = np.array(takes[k]["rgb_ms"])
            channels = []
            for ch in ["clear", "black"]:
                v = np.genfromtxt(
                    D / f"diagnostics_{k}_{ch}.csv", names=True, delimiter=","
                )[var]
                v = gaussian_filter1d(np.interp(ts, ts + 6.1, v), 0.52)
                channels.append(v[idx].mean(1))
            estim[k] = np.array(channels).T.round(6).tolist()
        out["diagnostics"][var] = brief(estim, gt)
    changes, tab = variant_inputs(args.cache)
    assert changes[0] == gt
    out["time_offsets_ms"] = {str(key): brief(a, y) for key, y in changes.items()}
    out["uncorrected_table_comparison"] = brief(a, tab)
    print(json.dumps(out, indent=2))
