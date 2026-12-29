"""Can central-link metadata explain the missing signals across demonstrations?"""

import json
import sys
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
from evaluate import grade, parse


def main():
    table = json.loads((TASK / "environment/assets/takes.json").read_text())
    gold_text = (TASK / "tests/gt.json").read_text()
    gt = parse(gold_text)
    actual = json.loads(gold_text)
    keys = sorted(table)
    features = {}
    for k in keys:
        q = table[k]["query_frames"]
        P = np.array(table[k]["M"])[q]
        # Five virtual points fixed to the center frame, no moving end data.
        fixed = np.array(
            [
                [0, 0, 0, 1],
                [0, 100, 0, 1],
                [0, -100, 0, 1],
                [100, 0, 0, 1],
                [0, 0, 100, 1],
            ]
        )
        x = np.matmul(P, fixed.T).reshape(len(P), -1)
        features[k] = x
    results = {}

    def summarize(pred):
        r = grade(json.dumps(pred), gt)
        return {
            "reward": r["reward"],
            "signals_passing": sum(
                y["pass"] for w in r["metrics"].values() for y in w.values()
            ),
            "mae_deg": r["overall_mae_deg"],
            "max_deg": r["overall_max_deg"],
        }

    for n in (1, 5, 12):
        pred = {}
        for k in keys:
            train = np.vstack([features[l] for l in keys if l != k])
            labels = np.vstack([actual[l] for l in keys if l != k])
            neighbors = np.argsort(
                np.linalg.norm(features[k][:, None] - train[None, :], axis=2), axis=1
            )[:, :n]
            pred[k] = np.mean(labels[neighbors], axis=1).round(6).tolist()
        results[f"other_take_poses_k{n}"] = summarize(pred)
    # Deliberately privileged control. Even knowing the first and final
    # answers per reported channel does not make interpolation sufficient.
    pred = {}
    for k in keys:
        times = np.asarray(table[k]["rgb_ms"])[table[k]["query_frames"]]
        edges = np.array(actual[k])[[0, -1]]
        pred[k] = (
            np.column_stack([np.interp(times, times[[0, -1]], row) for row in edges.T])
            .round(6)
            .tolist()
        )
    results["given_true_endpoints_linear_interpolation"] = summarize(pred)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
