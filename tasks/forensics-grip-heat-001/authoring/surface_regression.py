"""Reproduce the reviewer projection from the released depth samples and regrade it."""
import argparse
import json
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "environment" / "assets"
# Use the solver's reconstruction, independent of the integer-grid verifier.
lift = runpy.run_path(str(ROOT / "solution" / "compute.py"))["lift"]
grade = runpy.run_path(str(ROOT / "tests" / "evaluate.py"))["grade"]


def read(path):
    return json.loads(path.read_text())


def measure(answer, clouds, dest):
    dest.write_text(json.dumps(answer), encoding="utf-8")
    reward, report = grade(dest, ASSETS)
    gold = read(ROOT / "tests" / "gt.json")
    err, rms = [], {}
    for key, (tree, _) in clouds.items():
        distances, _ = tree.query(answer[key])
        rms[key] = float(np.sqrt(np.mean(distances**2)))
        err.extend(np.linalg.norm(np.asarray(answer[key]) - gold[key], axis=1))
    old = (answer["set"] == gold["set"] and max(err) <= 20 and np.mean(np.square(err)) <= 144)
    assert int(old) == report["location_ok"]
    assert report["surface_ok"] == bool(min(rms.values()) >= 1)
    return {"old_reward": int(old), "reward": reward,
            "max_mm": round(report["max"], 6), "rms_mm": round(report["rms"], 6),
            "pair_max_mm": round(report["pair_max_mm"], 6),
            "min_grip_surface_rms_mm": round(min(rms.values()), 6)}


def run(oracle=None):
    inputs = {"isolated": HERE / "isolated.json", "visual": HERE / "visual.json",
              "recorded": ROOT / "tests" / "gt.json"}
    if oracle:
        inputs["oracle"] = oracle
    clouds = {}
    for folder in sorted(ASSETS.glob("object_*")):
        xyz, _ = lift(folder)
        clouds[folder.name] = cKDTree(xyz), xyz
    assert len(clouds) == 4
    result = {}
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "answer.json"
        for name, path in inputs.items():
            answer = read(path)
            snapped = {"set": answer["set"]}
            for key, (tree, points) in clouds.items():
                _, idx = tree.query(answer[key])
                snapped[key] = points[idx].tolist()
            def whole(tips):
                return {k: v if k == "set" else np.rint(v).tolist() for k, v in tips.items()}
            comparisons = {}
            for mode, trial in [("centers", answer), ("rounded_centers", whole(answer)),
                                ("surface", snapped), ("rounded_surface", whole(snapped))]:
                row = measure(trial, clouds, dest)
                assert row["reward"] == int(mode.endswith("centers")), (name, mode, row)
                comparisons[mode] = row
            # Project just one grip at a time. The unchanged other grips must
            # not be able to hide the replacement in a pooled average.
            for key in clouds:
                control = dict(answer)
                control[key] = snapped[key]
                assert measure(control, clouds, dest)["reward"] == 0
            if name == "isolated":
                row = comparisons["surface"]
                assert row["old_reward"] == 1
                assert round(row["max_mm"], 2) == 17.00 and round(row["rms_mm"], 2) == 8.43
            result[name] = comparisons
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--oracle", type=Path)
    print(json.dumps(run(parser.parse_args().oracle), indent=2))
